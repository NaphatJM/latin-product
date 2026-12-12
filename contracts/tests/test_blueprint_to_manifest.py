import json
from pathlib import Path

import pytest

from contracts.blueprint_to_manifest import build_manifest


FIXTURE_ROOT = Path(__file__).parents[2] / 'fixtures' / 'synthetic'


def load_blueprint():
    return json.loads((FIXTURE_ROOT / 'blueprint.json').read_text(encoding='utf-8'))


def test_build_manifest_preserves_exported_y_up_transform():
    manifest = build_manifest(
        load_blueprint(),
        scene_id='10000000-0000-4000-8000-000000000010',
        revision=1,
        room_asset_id='10000000-0000-4000-8000-000000000020',
        asset_uuid_by_asset_id={'chair_01': '10000000-0000-4000-8000-000000000021'},
        exported_roots=[
            {
                'object_id': '10000000-0000-4000-8000-000000000001',
                'asset_id': 'chair_01',
                'name': 'chair_01',
                'category': 'furniture',
                'transform': {
                    'position': [1, 2, 3],
                    'rotation': [0.1, 0.2, 0.3],
                    'scale': [1, 1, 1],
                },
            },
        ],
    )

    assert manifest['up_axis'] == 'Y'
    assert manifest['objects'][0]['id'] == '10000000-0000-4000-8000-000000000001'
    assert manifest['objects'][0]['asset_id'] == '10000000-0000-4000-8000-000000000021'
    assert manifest['objects'][0]['transform']['position'] == [1, 2, 3]


def test_build_manifest_rejects_mismatched_roots():
    with pytest.raises(ValueError, match='root sets differ'):
        build_manifest(
            load_blueprint(),
            scene_id='10000000-0000-4000-8000-000000000010',
            revision=1,
            room_asset_id='10000000-0000-4000-8000-000000000020',
            asset_uuid_by_asset_id={'chair_01': '10000000-0000-4000-8000-000000000021'},
            exported_roots=[],
        )


def test_build_manifest_rejects_missing_asset_uuid_mapping():
    with pytest.raises(ValueError, match='Missing asset UUID mapping'):
        build_manifest(
            load_blueprint(),
            scene_id='10000000-0000-4000-8000-000000000010',
            revision=1,
            room_asset_id='10000000-0000-4000-8000-000000000020',
            asset_uuid_by_asset_id={},
            exported_roots=[{
                'object_id': '10000000-0000-4000-8000-000000000001',
                'asset_id': 'chair_01',
                'transform': {'position': [0, 0, 0], 'rotation': [0, 0, 0], 'scale': [1, 1, 1]},
            }],
        )
