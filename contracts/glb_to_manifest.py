"""Read exported glTF root transforms and build the approved Web Manifest v1.

The Blender glTF exporter has already converted Z-up to Y-up. This module
does not perform another axis conversion. Asset UUIDs come from an explicit
run mapping; it never assumes a local modeling asset key is an API Asset ID.
"""

from __future__ import annotations

import argparse
import json
import math
import struct
from pathlib import Path

from contracts.blueprint_to_manifest import build_manifest


def _glb_json(path: Path) -> dict:
    data = path.read_bytes()
    if len(data) < 20:
        raise ValueError('Truncated GLB')
    magic, version, length = struct.unpack_from('<4sII', data)
    if magic != b'glTF' or version != 2 or length != len(data):
        raise ValueError('Invalid GLB header')
    json_length, kind = struct.unpack_from('<I4s', data, 12)
    if kind != b'JSON' or 20 + json_length > len(data):
        raise ValueError('Missing GLB JSON chunk')
    return json.loads(data[20:20 + json_length].decode('utf-8'))


def _euler_xyz(quaternion: list[float]) -> list[float]:
    if len(quaternion) != 4 or not all(math.isfinite(v) for v in quaternion):
        raise ValueError('Invalid GLB quaternion')
    x, y, z, w = quaternion
    norm = math.sqrt(x*x + y*y + z*z + w*w)
    if norm < 1e-12:
        raise ValueError('Zero GLB quaternion')
    x, y, z, w = (v / norm for v in (x, y, z, w))
    return [
        math.atan2(2*(w*x + y*z), 1 - 2*(x*x + y*y)),
        math.asin(max(-1.0, min(1.0, 2*(w*y - z*x)))),
        math.atan2(2*(w*z + x*y), 1 - 2*(y*y + z*z)),
    ]


def exported_roots(path: Path) -> list[dict]:
    from blender.scripts.validate_glb import inspect_glb

    inventory = inspect_glb(path)
    document = _glb_json(path)
    nodes = document['nodes']
    roots = []
    for asset in inventory['objects']:
        node = nodes[asset['node_index']]
        if 'matrix' in node:
            raise ValueError(f"Matrix root transform needs decomposition: {asset['asset_id']}")
        translation = node.get('translation', [0.0, 0.0, 0.0])
        rotation = node.get('rotation', [0.0, 0.0, 0.0, 1.0])
        scale = node.get('scale', [1.0, 1.0, 1.0])
        roots.append({
            'object_id': asset['object_id'],
            'asset_id': asset['asset_id'],
            'name': asset['node_name'],
            'category': asset['category'],
            'transform': {
                'position': translation,
                'rotation': _euler_xyz(rotation),
                'scale': scale,
            },
        })
    return roots


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('glb', type=Path)
    parser.add_argument('blueprint', type=Path)
    parser.add_argument('asset_references', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    blueprint = json.loads(args.blueprint.read_text(encoding='utf-8'))
    refs = json.loads(args.asset_references.read_text(encoding='utf-8'))
    manifest = build_manifest(
        blueprint,
        scene_id=refs['scene_id'],
        revision=1,
        room_asset_id=refs['room_asset_id'],
        exported_roots=exported_roots(args.glb),
        asset_uuid_by_asset_id=refs['asset_uuid_by_asset_id'],
    )
    args.output.write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    print(f"Manifest v1: {len(manifest['objects'])} roots -> {args.output}")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
