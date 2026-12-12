import secrets
from collections import Counter
from typing import Any
from uuid import UUID

from django.db import transaction
from django.utils import timezone

from .catalog_views import variant_json
from .glb import GLB_MEDIA_TYPE
from .limits import check_project_budget
from .limits import check_share_budget
from .limits import lock_account
from .models import ProductVariant
from .models import Project
from .models import Scene
from .models import SceneRevision
from .models import SharePublication
from .models import Template
from .scene_saves import create_revision
from .scene_saves import placeable_variants


class SceneNotShareableError(ValueError):
    pass


def share_manifest(revision: SceneRevision) -> dict[str, Any]:
    raw = revision.manifest
    room = raw['room']
    fields = (
        ('source', 'shape', 'footprint', 'height', 'openings') if room['source'] == 'manual' else ('source', 'result_kind', 'background_asset_id')
    )
    room_projection = {key: room[key] for key in fields}
    objects = []
    for entry in raw['objects']:
        objects.append({key: entry[key] for key in ('id', 'name', 'category', 'product_variant_id', 'asset_id', 'transform')})
    assets = {str(link.asset_id): link.asset for link in revision.asset_references.select_related('asset')}
    expected = {entry['asset_id'] for entry in objects}
    shell = room_projection.get('background_asset_id')
    if shell:
        expected.add(shell)
    if (
        set(assets) != expected
        or any(asset.media_type != GLB_MEDIA_TYPE for asset in assets.values())
        or any(assets[entry['asset_id']].project_id is not None for entry in objects)
    ):
        raise SceneNotShareableError
    fields = ('schema_version', 'revision', 'units', 'up_axis', 'scale_calibrated')
    return {**{key: raw[key] for key in fields}, 'room': room_projection, 'objects': objects}


def snapshot_products(manifest: dict[str, Any]) -> list[dict[str, Any]]:
    counts = Counter(entry['product_variant_id'] for entry in manifest['objects'])
    variants = ProductVariant.objects.filter(pk__in=counts).prefetch_related('sources').order_by('id')
    return [
        {'variant_id': str(variant.pk), 'name': variant.name, 'quantity': counts[str(variant.pk)], 'sources': variant_json(variant)['sources']}
        for variant in variants
    ]


def current_products(snapshot: list[dict[str, Any]]) -> list[dict[str, Any]]:
    variants = placeable_variants().filter(pk__in=[row['variant_id'] for row in snapshot]).prefetch_related('sources')
    sources = {str(variant.pk): variant_json(variant)['sources'] for variant in variants}
    return [{**row, 'available': row['variant_id'] in sources, 'current_sources': sources.get(row['variant_id'], [])} for row in snapshot]


@transaction.atomic
def publish_share(scene_id: UUID, owner_id: int, data: dict[str, Any]) -> SharePublication:
    lock_account(owner_id)
    revision = SceneRevision.objects.get(scene_id=scene_id, scene__project__owner_id=owner_id, revision=data['revision'])
    check_share_budget(owner_id)
    manifest = share_manifest(revision)
    return SharePublication.objects.create(
        token=secrets.token_urlsafe(32),
        revision=revision,
        kind=data['kind'],
        title=data.get('title') or revision.scene.project.name,
        style=data.get('style', ''),
        room_type=data.get('room_type', ''),
        products=snapshot_products(manifest),
    )


def copy_revision(revision: SceneRevision, owner_id: int, name: str) -> Project:
    manifest = share_manifest(revision)
    project = Project.objects.create(name=name, owner_id=owner_id)
    scene = Scene.objects.create(project=project)
    create_revision(scene, {**manifest, 'scene_id': str(scene.pk), 'revision': 1}, owner_id)
    project.current_scene = scene
    project.save(update_fields=['current_scene', 'updated_at'])
    return project


@transaction.atomic
def copy_share(token: str, owner_id: int, name: str | None) -> Project:
    lock_account(owner_id)
    publication = SharePublication.objects.select_for_update().get(token=token, revoked_at__isnull=True)
    check_project_budget(owner_id)
    return copy_revision(publication.revision, owner_id, name or publication.title)


@transaction.atomic
def copy_template(template_id: UUID, owner_id: int, name: str | None) -> Project:
    lock_account(owner_id)
    template = Template.objects.select_for_update().get(pk=template_id)
    check_project_budget(owner_id)
    return copy_revision(template.revision, owner_id, name or template.title)


def revoke_share(token: str, owner_id: int) -> bool:
    return bool(SharePublication.objects.filter(token=token, revision__scene__project__owner_id=owner_id).update(revoked_at=timezone.now()))
