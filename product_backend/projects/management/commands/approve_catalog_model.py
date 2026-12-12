import hashlib
from pathlib import Path
from uuid import UUID

from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand
from django.core.management.base import CommandError
from django.db import transaction

from projects.glb import GLB_MEDIA_TYPE
from projects.glb import MAX_GLB_BYTES
from projects.glb import validate_fixture_glb
from projects.models import Asset
from projects.models import ProductVariant
from projects.upload_storage import StorageUnavailableError
from projects.upload_storage import storage


class Command(BaseCommand):
    help = 'Attach a rights-reviewed, prepared GLB to a catalog variant.'

    def add_arguments(self, parser):
        parser.add_argument('variant_id', type=UUID)
        parser.add_argument('file', type=Path)
        parser.add_argument('--license', required=True)
        parser.add_argument('--provenance', required=True)

    def handle(self, *args, **options):
        rights = {key: options[key].strip() for key in ('license', 'provenance')}
        if not all(rights.values()):
            raise CommandError('Record both usage rights and provenance.')
        try:
            with options['file'].open('rb') as fixture:
                data = fixture.read(MAX_GLB_BYTES + 1)
            digest = hashlib.sha256(data).hexdigest()
            with transaction.atomic():
                variant = ProductVariant.objects.select_for_update().get(pk=options['variant_id'])
                variant.full_clean()
                validate_fixture_glb(data, catalog_size=(float(variant.width_m), float(variant.height_m), float(variant.depth_m)))
                if not variant.sources.exists():
                    raise CommandError('Record a reviewed seller source first.')
                key = f'catalog/{variant.pk}/{digest}.glb'
                storage().freeze(key, data, GLB_MEDIA_TYPE)
                asset, _ = Asset.objects.get_or_create(
                    storage_key=key,
                    defaults={'media_type': GLB_MEDIA_TYPE, 'bytes': len(data), 'sha256': digest, 'metadata': rights},
                )
                if asset.project_id is not None or asset.media_type != GLB_MEDIA_TYPE or asset.sha256 != digest or asset.metadata != rights:
                    raise CommandError('The stored asset has a different approval record.')
                variant.approved_model = asset
                variant.save(update_fields=['approved_model'])
        except ProductVariant.DoesNotExist as exc:
            raise CommandError('Catalog variant not found.') from exc
        except (ValueError, ValidationError, OSError, StorageUnavailableError) as exc:
            raise CommandError('Could not approve the fixture. Check its metadata, embedded GLB and catalog dimensions.') from exc
        self.stdout.write(str(asset.pk))
