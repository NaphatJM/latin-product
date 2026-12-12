import json
import logging
import struct
from pathlib import Path

import pytest

from projects.glb import validate_fixture_glb
from utils.logging import RedactSharePaths


def test_share_path_filter_removes_path_and_grant_before_formatting():
    event = logging.LogRecord(
        'django.request', logging.WARNING, '', 1, 'Not found: %s', ('/api/v1/shares/demo-value/assets/example/?grant=demo-grant',), None
    )
    assert RedactSharePaths().filter(event)
    assert event.getMessage() == 'Not found: /api/v1/shares/[redacted]'


def test_glb_validator_rejects_unsupported_fields_before_accepting_model():
    fixture = Path(__file__).resolve().parents[1] / 'projects' / 'fixtures' / 'mock_rectangle_v1' / 'shell.glb'
    data = fixture.read_bytes()
    validate_fixture_glb(data)
    json_size = struct.unpack_from('<I', data, 12)[0]
    document = json.loads(data[20 : 20 + json_size])
    document['meshes'][0]['primitives'][0]['indices'] = 0
    encoded = json.dumps(document).encode()
    encoded += b' ' * (-len(encoded) % 4)
    binary_chunk = data[20 + json_size :]
    payload = struct.pack('<4sIII4s', b'glTF', 2, 20 + len(encoded) + len(binary_chunk), len(encoded), b'JSON') + encoded + binary_chunk
    with pytest.raises(ValueError, match='Invalid embedded GLB'):
        validate_fixture_glb(payload)
