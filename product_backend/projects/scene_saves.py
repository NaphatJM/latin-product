import math
from typing import Any
from uuid import UUID

from django.conf import settings
from django.db import transaction
from rest_framework import serializers

from .glb import GLB_MEDIA_TYPE
from .limits import check_save_budget
from .limits import lock_account
from .models import ProductVariant
from .models import Project
from .models import Scene
from .models import SceneObjectBinding
from .models import SceneRevision
from .models import SceneRevisionAsset
from .models import SceneRevisionVariant


class RevisionConflictError(ValueError):
    def __init__(self, current_revision: int):
        self.current_revision = current_revision


class InvalidSceneObjectError(ValueError):
    pass


class VectorField(serializers.Field):
    def to_internal_value(self, data: Any) -> list[float]:
        if not isinstance(data, list) or len(data) != 3:
            raise serializers.ValidationError('Expected three finite numbers.')
        values = []
        for value in data:
            if type(value) not in (int, float) or not -3.402823466e38 <= value <= 3.402823466e38 or not math.isfinite(value):
                raise serializers.ValidationError('Expected three finite numbers representable by the editor.')
            values.append(float(value))
        return values


class StrictSerializer(serializers.Serializer):
    def to_internal_value(self, data: Any) -> dict[str, Any]:
        if not isinstance(data, dict) or set(data) - set(self.fields):
            raise serializers.ValidationError('Unexpected input fields.')
        return super().to_internal_value(data)


class TransformInput(StrictSerializer):
    position = VectorField()
    rotation = VectorField()
    scale = VectorField()

    def validate_scale(self, value: list[float]) -> list[float]:
        if value != [1.0, 1.0, 1.0]:
            raise serializers.ValidationError('Catalog items use their recorded size.')
        return value


class ObjectInput(StrictSerializer):
    id = serializers.UUIDField()
    name = serializers.CharField(max_length=255)
    category = serializers.CharField(max_length=64, required=False)
    product_variant_id = serializers.UUIDField()
    asset_id = serializers.UUIDField()
    transform = TransformInput()


class RevisionInput(StrictSerializer):
    base_revision = serializers.IntegerField(min_value=1)
    objects = ObjectInput(many=True)

    def to_internal_value(self, data: Any) -> dict[str, Any]:
        if isinstance(data, dict) and isinstance(data.get('objects'), list) and len(data['objects']) > settings.MAX_SCENE_OBJECTS:
            raise serializers.ValidationError('Scene object limit exceeded.')
        return super().to_internal_value(data)

    def validate_objects(self, objects: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if len({item['id'] for item in objects}) != len(objects):
            raise serializers.ValidationError('Object IDs must be unique.')
        return objects


def placeable_variants():
    return ProductVariant.objects.filter(
        approved_model__isnull=False, approved_model__project__isnull=True, approved_model__media_type=GLB_MEDIA_TYPE, sources__isnull=False
    ).distinct()


def create_revision(scene: Scene, manifest: dict[str, Any], actor_id: int | None) -> SceneRevision:
    revision = SceneRevision.objects.create(
        scene=scene, revision=manifest['revision'], schema_version=manifest['schema_version'], manifest=manifest, created_by_id=actor_id
    )
    asset_ids = {item['asset_id'] for item in manifest['objects']}
    if shell := manifest['room'].get('background_asset_id'):
        asset_ids.add(shell)
    SceneRevisionAsset.objects.bulk_create([SceneRevisionAsset(revision=revision, asset_id=asset_id) for asset_id in asset_ids])
    variant_ids = {item['product_variant_id'] for item in manifest['objects']}
    SceneRevisionVariant.objects.bulk_create([SceneRevisionVariant(revision=revision, variant_id=variant_id) for variant_id in variant_ids])
    SceneObjectBinding.objects.bulk_create(
        [
            SceneObjectBinding(
                scene=scene, object_id=item['id'], variant_id=item['product_variant_id'], asset_id=item['asset_id'], category=item['category']
            )
            for item in manifest['objects']
        ],
        ignore_conflicts=True,
    )
    return revision


@transaction.atomic
def save_revision(scene_id: UUID, owner_id: int, base_revision: int, objects: list[dict[str, Any]]) -> dict[str, Any]:
    lock_account(owner_id)
    project = Project.objects.select_for_update(of=('self',)).get(scenes__pk=scene_id, owner_id=owner_id, owner__is_active=True)
    scene = Scene.objects.select_for_update().get(pk=scene_id, project=project)
    if scene.current_revision != base_revision:
        raise RevisionConflictError(scene.current_revision)
    previous = scene.revisions.get(revision=base_revision).manifest
    saved_bindings = {binding.object_id: binding for binding in scene.object_bindings.filter(object_id__in=[item['id'] for item in objects])}
    variants = placeable_variants().in_bulk({item['product_variant_id'] for item in objects if item['id'] not in saved_bindings})
    canonical = []
    for item in objects:
        item_id, variant_id, asset_id = str(item['id']), str(item['product_variant_id']), str(item['asset_id'])
        saved = saved_bindings.get(item['id'])
        if saved is not None:
            if saved.variant_id != item['product_variant_id'] or saved.asset_id != item['asset_id']:
                raise InvalidSceneObjectError
            category = saved.category
        else:
            variant = variants.get(item['product_variant_id'])
            if variant is None or variant.approved_model_id != item['asset_id']:
                raise InvalidSceneObjectError
            category = variant.category
        canonical.append({**item, 'id': item_id, 'product_variant_id': variant_id, 'asset_id': asset_id, 'category': category})
    if previous['objects'] == canonical:
        return previous
    check_save_budget(owner_id, scene.current_revision)
    manifest = {**previous, 'revision': base_revision + 1, 'objects': canonical}
    create_revision(scene, manifest, owner_id)
    scene.current_revision = manifest['revision']
    scene.save(update_fields=['current_revision'])
    project.save(update_fields=['updated_at'])
    return manifest
