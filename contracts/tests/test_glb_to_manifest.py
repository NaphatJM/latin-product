import math

import pytest

from contracts.glb_to_manifest import _euler_xyz


def test_glb_quaternion_to_manifest_xyz_radians():
    angle = math.pi / 3
    rotation = _euler_xyz([0, 0, math.sin(angle / 2), math.cos(angle / 2)])
    assert rotation == pytest.approx([0, 0, angle])


def test_invalid_glb_quaternion_is_rejected():
    with pytest.raises(ValueError, match='Zero GLB quaternion'):
        _euler_xyz([0, 0, 0, 0])
