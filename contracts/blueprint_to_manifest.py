"""Convert exported GLB root metadata into the existing Web Manifest v1 shape.

The Blender glTF exporter owns the Blender Z-up to glTF Y-up conversion. This
adapter therefore accepts transforms already read from the exported GLB and
does not perform another coordinate conversion.
"""

from __future__ import annotations

import math
import uuid
from typing import Any, Mapping


def _uuid(value: Any, label: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f'{label} must be a UUID string')
    try:
        return str(uuid.UUID(value))
    except ValueError as exc:
        raise ValueError(f'{label} must be a UUID string') from exc


def _vector(value: Any, *, positive: bool = False) -> list[float]:
    if not isinstance(value, (list, tuple)) or len(value) != 3:
        raise ValueError('Transform vectors must contain exactly three numbers')
    result = [float(component) for component in value]
    if not all(math.isfinite(component) for component in result):
        raise ValueError('Transform vectors must contain finite numbers')
    if positive and any(component <= 0 for component in result):
        raise ValueError('Scale components must be positive')
    return result


def build_manifest(
    blueprint: dict[str, Any],
    *,
    scene_id: str,
    revision: int,
    room_asset_id: str,
    exported_roots: list[dict[str, Any]],
    asset_uuid_by_asset_id: Mapping[str, str],
) -> dict[str, Any]:
    """Build Manifest v1 from roots inspected in the exported Y-up GLB.

    Each exported root must include object_id, asset_id, name, category and a
    final Y-up transform with position, rotation and scale vectors.
    """

    if blueprint.get('schema_version') != 1:
        raise ValueError('Unsupported blueprint schema version')
    if blueprint.get('coordinate_system') != 'blender_z_up_relative':
        raise ValueError('Blueprint must use Blender Z-up coordinates')
    if revision < 1:
        raise ValueError('Scene identity and revision are required')
    scene_id = _uuid(scene_id, 'scene_id')
    room_asset_id = _uuid(room_asset_id, 'room_asset_id')

    blueprint_by_asset = {}
    for item in blueprint.get('objects', []):
        asset_id = item.get('asset_id')
        object_id = item.get('object_id')
        if not isinstance(asset_id, str) or not asset_id:
            raise ValueError('Blueprint objects require asset_id')
        if not isinstance(object_id, str) or not object_id:
            raise ValueError('Blueprint objects require persistent object_id')
        _uuid(object_id, 'object_id')
        if asset_id in blueprint_by_asset:
            raise ValueError('Duplicate blueprint asset_id')
        blueprint_by_asset[asset_id] = item

    objects = []
    seen_ids = set()
    seen_assets = set()
    for root in exported_roots:
        object_id = root.get('object_id')
        asset_id = root.get('asset_id')
        if not isinstance(object_id, str) or not isinstance(asset_id, str):
            raise ValueError('Exported roots require object_id and asset_id')
        if object_id in seen_ids or asset_id in seen_assets:
            raise ValueError('Duplicate exported root identity')
        object_id = _uuid(object_id, 'object_id')
        source = blueprint_by_asset.get(asset_id)
        if source is None or source.get('object_id') != object_id:
            raise ValueError('Exported root does not match the blueprint')
        if asset_id not in asset_uuid_by_asset_id:
            raise ValueError(f'Missing asset UUID mapping for {asset_id}')
        asset_uuid = _uuid(asset_uuid_by_asset_id[asset_id], 'asset UUID')
        transform = root.get('transform', {})
        objects.append(
            {
                'id': object_id,
                'name': str(root.get('name') or asset_id),
                'category': str(root.get('category') or source['category']),
                'asset_id': asset_uuid,
                'transform': {
                    'position': _vector(transform.get('position')),
                    'rotation': _vector(transform.get('rotation')),
                    'scale': _vector(transform.get('scale'), positive=True),
                },
            },
        )
        seen_ids.add(object_id)
        seen_assets.add(asset_id)

    if seen_assets != set(blueprint_by_asset):
        raise ValueError('Blueprint and exported GLB root sets differ')

    return {
        'schema_version': 1,
        'scene_id': scene_id,
        'revision': revision,
        'units': 'meter',
        'scale_calibrated': False,
        'up_axis': 'Y',
        'room': {'background_asset_id': room_asset_id},
        'objects': objects,
    }
