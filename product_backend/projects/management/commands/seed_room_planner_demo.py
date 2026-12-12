from decimal import Decimal
from pathlib import Path
from uuid import UUID

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.core.management.base import CommandError
from django.db import transaction

from projects.models import ProductVariant
from projects.models import Project
from projects.models import SceneRevision
from projects.models import Template
from projects.services import create_manual_scene


FIXTURES = Path(__file__).resolve().parents[2] / 'fixtures' / 'starter_catalog_v1'
TABLES = (
    (
        'LACK side table',
        '0.55',
        '0.45',
        '269.00',
        'IKEA Thailand',
        'https://www.ikea.com/th/en/p/lack-side-table-white-10449909/',
        '',
        'side-table-55.glb',
    ),
    ('Adora side table', '0.40', '0.555', '1590.00', 'Index Living Mall', '', '1379', 'side-table-40.glb'),
)


class Command(BaseCommand):
    help = 'Seed the room planner with two catalog products and optionally two team templates.'

    def add_arguments(self, parser):
        mode = parser.add_mutually_exclusive_group(required=True)
        mode.add_argument('--owner', help='Username of an active staff account that will own the new template projects.')
        mode.add_argument('--catalog-only', action='store_true', help='Seed the products without creating template projects.')

    @transaction.atomic
    def handle(self, *args, **options):
        if not options['catalog_only']:
            try:
                owner = get_user_model().objects.select_for_update().get(username=options['owner'], is_staff=True, is_active=True)
            except get_user_model().DoesNotExist as exc:
                raise CommandError('Choose an active staff account.') from exc

        for index, (name, footprint, height, price, seller, url, contact, mesh) in enumerate(TABLES, 1):
            variant, created = ProductVariant.objects.get_or_create(
                pk=UUID(f'462f16d4-1f60-48c0-99c0-3d5bdb89300{index}'),
                defaults={
                    'name': name,
                    'category': 'side-table',
                    'styles': ['minimal'],
                    'width_m': Decimal(footprint),
                    'depth_m': Decimal(footprint),
                    'height_m': Decimal(height),
                    'demo_price': Decimal(price),
                    'demo_currency': 'THB',
                },
            )
            if created:
                source = variant.sources.model(variant=variant, seller=seller, product_url=url, shop_contact=contact)
                source.full_clean()
                source.save()
                call_command(
                    'approve_catalog_model',
                    variant.pk,
                    FIXTURES / mesh,
                    license='Original procedural planner fixture for use in PRODUCT',
                    provenance='Starter Catalog v1 generic size proxy. No seller media or geometry is included.',
                    stdout=self.stdout,
                )

        if options['catalog_only']:
            self.stdout.write('Starter catalog is available.')
            return

        rooms = (
            ('Rectangle starter', {'shape': 'rectangle', 'width': 4, 'length': 5, 'height': 3}),
            ('L-shaped starter', {'shape': 'l_shape', 'width': 5, 'length': 6, 'height': 3, 'cutout_width': 2, 'cutout_length': 2}),
        )
        for index, (title, dimensions) in enumerate(rooms, 1):
            identifier = UUID(f'1b45fbca-043e-455a-8e27-7ef5b624420{index}')
            if Template.objects.filter(pk=identifier).exists():
                continue
            project = Project.objects.create(owner=owner, name=title)
            manifest = create_manual_scene(project, owner, dimensions)
            revision = SceneRevision.objects.get(scene_id=manifest['scene_id'], revision=1)
            Template.objects.create(pk=identifier, revision=revision, title=title, style='minimal', room_type='living')
        self.stdout.write('Starter catalog and templates are available.')
