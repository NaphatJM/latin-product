from decimal import Decimal
from io import StringIO
from unittest.mock import Mock

import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.urls import reverse

from projects.models import ProductSource
from projects.models import ProductVariant
from projects.models import Template


@pytest.fixture
def variant():
    return ProductVariant(
        name='Test chair',
        category='chairs',
        styles=['modern'],
        width_m=Decimal('0.55'),
        depth_m=Decimal('0.65'),
        height_m=Decimal('0.90'),
        demo_price=Decimal('1500.00'),
        demo_currency='THB',
    )


@pytest.mark.django_db
def test_candidate_retains_online_source_and_contact_only_shop(variant):
    variant.full_clean()
    variant.save()
    sources = [
        ProductSource(variant=variant, seller='Online example', product_url='https://example.com/chair'),
        ProductSource(variant=variant, seller='Local example', shop_contact='Contact at the showroom'),
    ]
    for source in sources:
        source.full_clean()
        source.save()

    variant.refresh_from_db()
    assert variant.width_m == Decimal('0.55')
    assert variant.demo_price == Decimal('1500.00')
    assert variant.sources.count() == 2


@pytest.mark.django_db
def test_candidate_rejects_invalid_dimensions_styles_price_and_sources(variant):
    variant.styles = ['modern', 'modern']
    variant.height_m = Decimal('0')
    variant.demo_currency = ''
    with pytest.raises(ValidationError) as error:
        variant.full_clean()
    assert {'styles', 'height_m', '__all__'} <= error.value.error_dict.keys()

    for url in ('', 'ftp://example.com/chair'):
        source = ProductSource(variant=variant, seller='Example', product_url=url)
        with pytest.raises(ValidationError):
            source.full_clean(exclude=['variant'])


@pytest.mark.django_db
def test_catalog_admin_uses_existing_model_permissions(client):
    users = get_user_model().objects
    staff = users.create_user(username='staff-without-catalog-permission', is_staff=True)
    client.force_login(staff)
    url = reverse('admin:projects_productvariant_add')
    assert client.get(url).status_code == 403

    operator = users.create_superuser(username='catalog-operator', password=None)
    client.force_login(operator)
    response = client.post(
        url,
        {
            'name': 'Demo chair',
            'category': 'chairs',
            'styles': '["modern"]',
            'width_m': '0.5',
            'depth_m': '0.6',
            'height_m': '0.8',
            'sources-TOTAL_FORMS': '1',
            'sources-INITIAL_FORMS': '0',
            'sources-0-seller': 'Local example',
            'sources-0-shop_contact': 'Contact at the showroom',
        },
    )
    assert response.status_code == 302
    variant = ProductVariant.objects.get(name='Demo chair')
    assert variant.sources.get().shop_contact == 'Contact at the showroom'


@pytest.mark.django_db
def test_local_demo_seed_loads_embedded_models_and_can_repeat(monkeypatch):
    get_user_model().objects.create_user(username='demo-team', is_staff=True)
    adapter = Mock()
    monkeypatch.setattr('projects.management.commands.approve_catalog_model.storage', lambda: adapter)
    for _ in range(2):
        call_command('seed_room_planner_demo', owner='demo-team', stdout=StringIO())
    assert adapter.freeze.call_count == 2
    assert ProductVariant.objects.filter(approved_model__isnull=False).count() == 2
    assert Template.objects.filter(revision__scene__project__owner__username='demo-team').count() == 2


@pytest.mark.django_db
def test_catalog_only_seed_creates_no_template_projects(monkeypatch):
    adapter = Mock()
    monkeypatch.setattr('projects.management.commands.approve_catalog_model.storage', lambda: adapter)

    for _ in range(2):
        call_command('seed_room_planner_demo', '--catalog-only', stdout=StringIO())

    assert adapter.freeze.call_count == 2
    assert ProductVariant.objects.filter(approved_model__isnull=False).count() == 2
    assert not Template.objects.exists()
