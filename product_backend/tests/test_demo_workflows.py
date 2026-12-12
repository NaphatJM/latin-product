from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from threading import Barrier
from uuid import uuid4

import pytest
from django.contrib.auth import get_user_model
from django.db import close_old_connections
from django.db import connection
from django.test import Client
from django.test import override_settings

from projects.glb import GLB_MEDIA_TYPE
from projects.models import Asset
from projects.models import Cart
from projects.models import MockCheckout
from projects.models import ProductVariant
from projects.models import Project
from projects.models import SceneRevision
from projects.models import Template
from projects.services import create_manual_scene


@pytest.fixture
def participant():
    return get_user_model().objects.create_user(username='participant')


@pytest.fixture
def catalog():
    asset = Asset.objects.create(storage_key='catalog/workflow', media_type=GLB_MEDIA_TYPE, bytes=1, sha256='1' * 64, metadata={})
    common = {'category': 'table', 'width_m': 1, 'depth_m': 1, 'height_m': 1, 'approved_model': asset, 'demo_currency': 'THB'}
    one = ProductVariant.objects.create(name='Table', styles=['modern'], demo_price=Decimal('100'), **common)
    two = ProductVariant.objects.create(name='Desk', styles=['classic'], demo_price=Decimal('200'), **common)
    one.sources.create(seller='Online example', product_url='https://example.com/table')
    two.sources.create(seller='Local example', shop_contact='Showroom')
    return one, two


def add_item(client, variant, quantity):
    response = client.put(f'/api/v1/cart/items/{variant.pk}/', {'quantity': quantity}, content_type='application/json')
    assert response.status_code == 200
    return response.json()


def checkout(client, version, key='confirm'):
    return client.post('/api/v1/cart/checkout/', {'version': version}, content_type='application/json', headers={'Idempotency-Key': key})


@pytest.mark.django_db
def test_catalog_filters_guests_and_lists_approved_sellers(client, participant, catalog):
    assert client.get('/api/v1/catalog/products/').status_code == 401
    client.force_login(participant)
    first = client.get('/api/v1/catalog/products/', {'limit': 1}).json()
    second = client.get('/api/v1/catalog/products/', {'cursor': first['next_cursor']}).json()
    assert {row['id'] for row in first['items'] + second['items']} == {str(item.pk) for item in catalog}
    assert (
        client.get('/api/v1/catalog/products/', {'category': 'table', 'style': 'classic'}).json()['items'][0]['sources'][0]['shop_contact']
        == 'Showroom'
    )


@pytest.mark.django_db
def test_share_pin_private_copy_and_revocation(client, participant, catalog, monkeypatch):
    project = Project.objects.create(owner=participant, name='Private room')
    first = create_manual_scene(project, participant, {'shape': 'rectangle', 'width': 4, 'length': 5, 'height': 3})
    scene_id = first['scene_id']
    url = f'/api/v1/scenes/{scene_id}/'
    client.force_login(participant)
    variant = catalog[0]
    item = {
        'id': str(uuid4()),
        'name': 'Table',
        'product_variant_id': str(variant.pk),
        'asset_id': str(variant.approved_model_id),
        'transform': {'position': [1, 0, 2], 'rotation': [0, 0, 0], 'scale': [1, 1, 1]},
    }
    response = client.patch(url, {'base_revision': 1, 'objects': [item]}, content_type='application/json')
    assert response.status_code == 200
    shared = client.post(
        f'{url}shares/',
        {'revision': 2, 'kind': 'template', 'title': 'Modern', 'style': 'modern', 'room_type': 'living'},
        content_type='application/json',
    )
    assert shared.status_code == 201
    share_url = f'/api/v1/shares/{shared.json()["token"]}/'
    assert client.patch(url, {'base_revision': 2, 'objects': []}, content_type='application/json').status_code == 200
    variant.sources.update(product_url='https://example.com/new-table')
    monkeypatch.setattr('projects.share_views.signed_asset', lambda asset: {'url': f'https://example.com/{asset.pk}', 'expires_at': 'test'})
    guest = Client()
    public = guest.get(share_url).json()
    assert 'scene_id' not in public['manifest']
    assert public['manifest']['revision'] == 2
    assert public['products'][0]['quantity'] == 1
    assert public['products'][0]['sources'][0]['product_url'] == 'https://example.com/table'
    assert public['products'][0]['current_sources'][0]['product_url'] == 'https://example.com/new-table'
    assert guest.post(f'{share_url}copy/').status_code == 401
    other = get_user_model().objects.create_user(username='guest-who-signed-in')
    guest.force_login(other)
    copy = guest.generic('POST', f'{share_url}copy/').json()
    assert copy['current_scene_id'] != scene_id
    assert Project.objects.get(pk=copy['id']).owner_id == other.pk
    assert guest.get(url).status_code == 404
    assert guest.delete(share_url).status_code == 404
    assert client.delete(share_url).status_code == 204
    assert guest.get(share_url).status_code == 404
    assert guest.generic('POST', f'{share_url}copy/').status_code == 404
    assert Project.objects.filter(pk=copy['id'], owner=other).exists()

    revision = SceneRevision.objects.get(scene_id=scene_id, revision=2)
    starter = Template.objects.create(revision=revision, title='Team fixture', style='modern', room_type='living')
    assert guest.get('/api/v1/templates/', {'style': 'modern'}).json()['items'][0]['id'] == str(starter.pk)
    assert guest.generic('POST', f'/api/v1/templates/{starter.pk}/copy/').status_code == 201


@pytest.mark.django_db
@override_settings(MAX_PROJECTS_PER_ACCOUNT=1, MAX_SHARES_PER_ACCOUNT=1)
def test_project_and_share_budgets_apply_to_owner(client, participant):
    project = Project.objects.create(owner=participant, name='Room')
    manifest = create_manual_scene(project, participant, {'shape': 'rectangle', 'width': 4, 'length': 5, 'height': 3})
    client.force_login(participant)
    assert client.post('/api/v1/projects/', {'name': 'Second'}, content_type='application/json').status_code == 429
    route = f'/api/v1/scenes/{manifest["scene_id"]}/shares/'
    payload = {'revision': 1, 'kind': 'layout'}
    first = client.post(route, payload, content_type='application/json')
    assert first.status_code == 201
    share_url = f'/api/v1/shares/{first.json()["token"]}/'
    assert client.generic('POST', f'{share_url}copy/').status_code == 429
    assert client.post(route, payload, content_type='application/json').status_code == 429


@pytest.mark.django_db
def test_multi_seller_checkout_reprices_and_replays_after_cart_rotation(client, participant, catalog):
    assert client.get('/api/v1/cart/').status_code == 401
    client.force_login(participant)
    first = add_item(client, catalog[0], 2)
    reviewed = add_item(client, catalog[1], 1)
    assert reviewed['total'] == {'amount': '400.00', 'currency': 'THB'}
    assert checkout(client, first['version']).json()['error']['code'] == 'cart_changed'
    ProductVariant.objects.filter(pk=catalog[1].pk).update(demo_price=Decimal('250.00'))
    assert checkout(client, reviewed['version']).status_code == 409
    updated = client.get('/api/v1/cart/').json()
    confirmation = checkout(client, updated['version'])
    assert confirmation.status_code == 201
    assert confirmation.json()['status'] == 'simulated_paid'
    assert confirmation.json()['total']['amount'] == '450.00'
    assert [line['quantity'] for line in confirmation.json()['items']].count(2) == 1
    new_cart = client.get('/api/v1/cart/').json()
    assert new_cart['id'] != updated['id'] and new_cart['items'] == []
    replay = checkout(client, updated['version'])
    assert replay.status_code == 200 and replay.json() == confirmation.json()
    assert checkout(client, new_cart['version']).json()['error']['code'] == 'checkout_key_conflict'
    assert MockCheckout.objects.count() == 1


@pytest.mark.django_db(transaction=True)
def test_concurrent_checkout_confirms_once(client, participant, catalog):
    if connection.vendor != 'postgresql':
        pytest.skip('Requires PostgreSQL row locks')
    client.force_login(participant)
    version = add_item(client, catalog[0], 1)['version']
    barrier = Barrier(2)

    def confirm():
        close_old_connections()
        try:
            browser = Client()
            browser.force_login(participant)
            barrier.wait(timeout=10)
            response = checkout(browser, version)
            return response.status_code, response.json()['id']
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(confirm), pool.submit(confirm)]
        results = [future.result(timeout=15) for future in futures]
    assert sorted(status for status, _ in results) == [200, 201]
    assert len({checkout_id for _, checkout_id in results}) == 1
    assert Cart.objects.filter(owner=participant, closed_at__isnull=True).count() == 1
