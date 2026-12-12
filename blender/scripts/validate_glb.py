
"""Lightweight GLB structure + editable-root checks. Not full glTF validation."""
import argparse
import json
import struct
import sys
import uuid
from pathlib import Path


def inspect_glb(path):
    data = path.read_bytes()
    if len(data) < 20:
        raise ValueError('Truncated GLB')
    magic, version, total = struct.unpack_from('<4sII', data)
    if magic != b'glTF' or version != 2 or total != len(data):
        raise ValueError('Invalid GLB header')
    offset = 12
    chunks = []
    while offset < len(data):
        if offset + 8 > len(data):
            raise ValueError('Truncated chunk header')
        n, kind = struct.unpack_from('<I4s', data, offset)
        offset += 8
        if n % 4 or offset + n > len(data):
            raise ValueError('Invalid chunk length')
        chunks.append((kind, data[offset:offset+n]))
        offset += n
    if not chunks or chunks[0][0] != b'JSON' or sum(k == b'JSON' for k, _ in chunks) != 1:
        raise ValueError('Invalid JSON chunk')
    doc = json.loads(chunks[0][1].decode('utf-8'))
    if doc.get('asset', {}).get('version') != '2.0':
        raise ValueError('Expected glTF 2.0')
    nodes = doc.get('nodes', [])
    meshes = doc.get('meshes', [])
    scenes = doc.get('scenes', [])
    if not scenes or not meshes:
        raise ValueError('No scenes or meshes')
    if len(scenes) != 1:
        raise ValueError(f'Expected exactly one active scene, found {len(scenes)}')
    scene_index = doc.get('scene', 0)
    if not isinstance(scene_index, int) or not 0 <= scene_index < len(scenes):
        raise ValueError('Invalid default scene')
    for item in doc.get('images', []) + doc.get('buffers', []):
        uri = item.get('uri')
        if uri and not uri.startswith('data:'):
            raise ValueError('External resource referenced by GLB')
    seen, active, ids, object_ids, assets = set(), set(), set(), set(), []
    def walk(idx, owner=None):
        if not isinstance(idx, int) or not 0 <= idx < len(nodes):
            raise ValueError('Invalid node index')
        if idx in active or idx in seen:
            raise ValueError('Cycle or duplicate node parent')
        seen.add(idx); active.add(idx)
        n = nodes[idx]
        extras = n.get('extras', {})
        if not isinstance(extras, dict): extras = {}
        asset_id = extras.get('asset_id')
        if asset_id is not None:
            if owner is not None or not isinstance(asset_id, str) or not asset_id or asset_id in ids:
                raise ValueError('Nested, empty or duplicate asset ID')
            if not isinstance(extras.get('category'), str) or not extras['category'] or 'editable' not in extras:
                raise ValueError('Missing root metadata')
            object_id = extras.get('object_id')
            if not isinstance(object_id, str):
                raise ValueError('Missing object ID')
            try:
                uuid.UUID(object_id)
            except ValueError as exc:
                raise ValueError('Invalid object ID') from exc
            if object_id in object_ids:
                raise ValueError('Duplicate object ID')
            ids.add(asset_id)
            object_ids.add(object_id)
            owner = {'object_id': object_id, 'asset_id': asset_id, 'category': extras['category'], 'editable': bool(extras['editable']), 'node_index': idx, 'node_name': n.get('name', ''), 'mesh_nodes': 0}
            assets.append(owner)
        if 'mesh' in n:
            if not isinstance(n['mesh'], int) or not 0 <= n['mesh'] < len(meshes):
                raise ValueError('Invalid mesh reference')
            if owner is None:
                raise ValueError('Mesh not attached to an asset root')
            owner['mesh_nodes'] += 1
        for child in n.get('children', []):
            walk(child, owner)
        active.remove(idx)
    for idx in scenes[scene_index].get('nodes', []):
        walk(idx)
    if not assets or any(not a['mesh_nodes'] for a in assets):
        raise ValueError('Missing asset roots or empty asset')
    return {'format_version': 1, 'model': path.name, 'coordinate_system': 'gltf_y_up', 'scale_accuracy': 'relative_only', 'objects': assets}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('glb', type=Path)
    args = ap.parse_args()
    path = args.glb.resolve()
    report = {'scope': 'GLB header, chunks, default-scene hierarchy, asset IDs, basic mesh references and external URIs', 'full_khronos_validation': 'not_run_by_this_script', 'visual_qa': 'not_run_by_this_script'}
    try:
        manifest = inspect_glb(path)
        (path.parent / 'glb_structure.json').write_text(json.dumps(manifest, indent=2)+'\n', encoding='utf-8')
        report.update(status='pass', asset_count=len(manifest['objects']))
    except Exception as exc:
        report.update(status='fail', error=str(exc))
        print(str(exc), file=sys.stderr)
    (path.parent / 'validation_report.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    return int(report['status'] != 'pass')

if __name__ == '__main__':
    raise SystemExit(main())

