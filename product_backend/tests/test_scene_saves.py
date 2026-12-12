from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

import pytest
from django.contrib.auth import get_user_model
from django.db import close_old_connections
from django.db import connection
from django.test import Client

from projects.glb import GLB_MEDIA_TYPE
from projects.models import Asset
from projects.models import ProductVariant
from projects.models import Project
from projects.models import Scene
from projects.services import create_manual_scene


@pytest.fixture
def room():
    owner = get_user_model().objects.create_user(username='planner')
    project = Project.objects.create(owner=owner, name='Room')
    manifest = create_manual_scene(project, owner, {'shape': 'rectangle', 'width': 4, 'length': 5, 'height': 3})
    return owner, manifest


@pytest.fixture
def placement():
    asset = Asset.objects.create(storage_key='catalog/test', media_type=GLB_MEDIA_TYPE, bytes=1, sha256='0' * 64, metadata={})
    variant = ProductVariant.objects.create(
        name='Chair', category='chair', styles=['modern'], width_m=0.5, depth_m=0.5, height_m=0.9, approved_model=asset
    )
    variant.sources.create(seller='Fixture Shop', shop_contact='Showroom')
    return {
        'id': str(uuid4()),
        'product_variant_id': str(variant.pk),
        'asset_id': str(asset.pk),
        'name': 'My Chair',
        'transform': {'position': [1, 0, 2], 'rotation': [0, 1.57, 0], 'scale': [1, 1, 1]},
    }


@pytest.mark.django_db
def test_owner_saves_and_reopens_pinned_model(client, room, placement, monkeypatch):
    owner, original = room
    client.force_login(owner)
    url = f'/api/v1/scenes/{original["scene_id"]}/'
    response = client.patch(url, {'base_revision': 1, 'objects': [placement]}, content_type='application/json')
    assert response.status_code == 200
    manifest = response.json()['manifest']
    assert manifest == {**original, 'revision': 2, 'objects': [{**placement, 'category': 'chair'}]}
    ProductVariant.objects.filter(pk=placement['product_variant_id']).update(approved_model=None)
    monkeypatch.setattr('projects.views.signed_asset', lambda asset: {'url': f'https://example.com/{asset.pk}', 'expires_at': 'test'})
    reopening = Client()
    reopening.force_login(owner)
    reopened = reopening.get(url).json()
    assert reopened['manifest'] == manifest
    assert list(reopened['asset_urls']) == [placement['asset_id']]
    asset_url = f'/api/v1/assets/{placement["asset_id"]}/download/'
    assert reopening.get(asset_url).status_code == 200
    reopening.force_login(get_user_model().objects.create_user(username='unrelated'))
    assert reopening.get(asset_url).status_code == 404
    assert reopening.get(url).status_code == 404


@pytest.mark.django_db
def test_invalid_and_stale_saves_do_not_advance(client, room, placement):
    owner, original = room
    client.force_login(owner)
    url = f'/api/v1/scenes/{original["scene_id"]}/'
    for invalid in (
        [placement, placement],
        [{**placement, 'transform': {**placement['transform'], 'scale': [2, 1, 1]}}],
        [{**placement, 'transform': {**placement['transform'], 'rotation': ['0', 0, 0]}}],
    ):
        assert client.patch(url, {'base_revision': 1, 'objects': invalid}, content_type='application/json').status_code == 400
    bad_asset = [{**placement, 'asset_id': str(uuid4())}]
    assert client.patch(url, {'base_revision': 1, 'objects': bad_asset}, content_type='application/json').status_code == 422
    noop = client.patch(url, {'base_revision': 1, 'objects': []}, content_type='application/json')
    assert noop.json()['manifest']['revision'] == 1
    assert client.patch(url, {'base_revision': 1, 'objects': [placement]}, content_type='application/json').status_code == 200
    conflict = client.patch(url, {'base_revision': 1, 'objects': []}, content_type='application/json')
    assert conflict.status_code == 409
    assert conflict.json()['error']['details']['current_revision'] == 2


@pytest.mark.django_db
def test_restore_binding_after_delete_and_catalog_change(client, room, placement):
    owner, original = room
    client.force_login(owner)
    url = f'/api/v1/scenes/{original["scene_id"]}/'
    assert client.patch(url, {'base_revision': 1, 'objects': [placement]}, content_type='application/json').status_code == 200
    assert client.patch(url, {'base_revision': 2, 'objects': []}, content_type='application/json').status_code == 200
    replacement = Asset.objects.create(storage_key='catalog/replacement', media_type=GLB_MEDIA_TYPE, bytes=2, sha256='1' * 64, metadata={})
    ProductVariant.objects.filter(pk=placement['product_variant_id']).update(approved_model=replacement)
    rebound = {**placement, 'asset_id': str(replacement.pk)}
    assert client.patch(url, {'base_revision': 3, 'objects': [rebound]}, content_type='application/json').status_code == 422
    restored = client.patch(url, {'base_revision': 3, 'objects': [placement]}, content_type='application/json')
    assert restored.json()['manifest']['objects'][0]['asset_id'] == placement['asset_id']


@pytest.mark.django_db(transaction=True)
def test_concurrent_saves_create_one_revision(room, placement):
    if connection.vendor != 'postgresql':
        pytest.skip('Requires PostgreSQL row locks')
    owner, original = room
    url = f'/api/v1/scenes/{original["scene_id"]}/'
    barrier = Barrier(2)

    def save():
        close_old_connections()
        try:
            client = Client()
            client.force_login(owner)
            barrier.wait(timeout=10)
            return client.patch(url, {'base_revision': 1, 'objects': [placement]}, content_type='application/json').status_code
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(save), pool.submit(save)]
        assert sorted(future.result(timeout=15) for future in futures) == [200, 409]
    scene = Scene.objects.get(pk=original['scene_id'])
    assert scene.current_revision == 2
    assert scene.revisions.get(revision=2).asset_references.count() == 1
