import json
import math
import struct
from typing import Any


GLB_MEDIA_TYPE = 'model/gltf-binary'
MAX_GLB_BYTES = 16 * 1024 * 1024
MAX_PRIMITIVES = 64
MAX_RENDER_VERTICES = 300_000


def check_fields(value: Any, allowed: str) -> None:
    if not isinstance(value, dict) or not value.keys() <= set(allowed.split()):
        raise ValueError
    for field in ('name', 'generator', 'copyright'):
        if field in value and not isinstance(value[field], str):
            raise ValueError


def integer(value: Any, low: int, high: int) -> int:
    if type(value) is not int or not low <= value <= high:
        raise ValueError
    return value


def numbers(value: Any, count: int, low: float, high: float) -> None:
    if not isinstance(value, list) or len(value) != count or any(type(item) not in (float, int) or not low <= item <= high for item in value):
        raise ValueError


def material_values(material: dict) -> None:
    check_fields(material, 'name doubleSided pbrMetallicRoughness')
    if type(material.get('doubleSided', False)) is not bool:
        raise ValueError
    pbr = material.get('pbrMetallicRoughness', {})
    check_fields(pbr, 'baseColorFactor metallicFactor roughnessFactor')
    numbers(pbr.get('baseColorFactor', [1, 1, 1, 1]), 4, 0, 1)
    numbers([pbr.get('metallicFactor', 1), pbr.get('roughnessFactor', 1)], 2, 0, 1)


def attribute_bounds(model: dict, index: int, binary: memoryview, buffer_size: int) -> tuple[int, list[float], list[float]]:
    accessor = model['accessors'][index]
    check_fields(accessor, 'bufferView byteOffset componentType count type min max name')
    integer(accessor['componentType'], 5126, 5126)
    if accessor['type'] != 'VEC3':
        raise ValueError
    view_index = integer(accessor['bufferView'], 0, len(model['bufferViews']) - 1)
    view = model['bufferViews'][view_index]
    check_fields(view, 'buffer byteOffset byteLength byteStride target name')
    integer(view['buffer'], 0, 0)
    integer(view.get('target', 34962), 34962, 34962)
    start = integer(view.get('byteOffset', 0), 0, buffer_size)
    length = integer(view['byteLength'], 12, buffer_size - start)
    shift = integer(accessor.get('byteOffset', 0), 0, length - 12)
    count = integer(accessor['count'], 3, MAX_RENDER_VERTICES)
    stride = integer(view.get('byteStride', 12), 12, 252)
    if start % 4 or shift % 4 or stride % 4 or shift + (count - 1) * stride + 12 > length:
        raise ValueError
    bottom, top = [math.inf] * 3, [-math.inf] * 3
    for offset in range(start + shift, start + shift + count * stride, stride):
        for axis, coord in enumerate(struct.unpack_from('<3f', binary, offset)):
            if not math.isfinite(coord):
                raise ValueError
            bottom[axis] = min(bottom[axis], coord)
            top[axis] = max(top[axis], coord)
    for key, actual in (('min', bottom), ('max', top)):
        if key in accessor:
            numbers(accessor[key], 3, -3.403e38, 3.403e38)
            if not all(
                math.isclose(declared, coordinate, rel_tol=1e-6, abs_tol=1e-7) for declared, coordinate in zip(accessor[key], actual, strict=True)
            ):
                raise ValueError
    return count, bottom, top


def validate_fixture_glb(data: bytes, catalog_size: tuple[float, float, float] | None = None) -> None:
    """Validate the prepared unindexed triangle subset used by the room planner."""
    try:
        magic, version, length, json_length, json_type = struct.unpack_from('<4sIII4s', data)
        if (magic, version, length, json_type) != (b'glTF', 2, len(data), b'JSON') or len(data) > MAX_GLB_BYTES or json_length % 4:
            raise ValueError
        offset = 20 + json_length
        binary_length, binary_type = struct.unpack_from('<I4s', data, offset)
        binary = memoryview(data)[offset + 8 :]
        if binary_type != b'BIN\x00' or binary_length != len(binary) or binary_length % 4:
            raise ValueError
        model = json.loads(data[20:offset])
        check_fields(model, 'asset scene scenes nodes meshes buffers bufferViews accessors materials')
        check_fields(model['asset'], 'version generator copyright')
        integer(model.get('scene', 0), 0, 0)
        if model['asset']['version'] != '2.0':
            raise ValueError
        (buffer,) = model['buffers']
        check_fields(buffer, 'byteLength name')
        buffer_size = integer(buffer['byteLength'], max(1, binary_length - 3), binary_length)
        (scene,), (node,), (mesh,) = model['scenes'], model['nodes'], model['meshes']
        check_fields(scene, 'nodes name')
        check_fields(node, 'mesh name')
        check_fields(mesh, 'primitives name')
        integer(node['mesh'], 0, 0)
        if scene['nodes'] != [0] or type(scene['nodes'][0]) is not int:
            raise ValueError
        primitives, materials = mesh['primitives'], model.get('materials', [])
        if not isinstance(primitives, list) or not 1 <= len(primitives) <= MAX_PRIMITIVES:
            raise ValueError
        for items in (materials, model['accessors'], model['bufferViews']):
            if not isinstance(items, list) or len(items) > 2 * MAX_PRIMITIVES:
                raise ValueError
        for material in materials:
            material_values(material)
        cache: dict[int, tuple[int, list[float], list[float]]] = {}
        bottom, top = [math.inf] * 3, [-math.inf] * 3
        render_vertices = 0
        for primitive in primitives:
            check_fields(primitive, 'attributes material mode')
            integer(primitive.get('mode', 4), 4, 4)
            if 'material' in primitive:
                integer(primitive['material'], 0, len(materials) - 1)
            attributes = primitive['attributes']
            check_fields(attributes, 'POSITION NORMAL')
            for reference in attributes.values():
                index = integer(reference, 0, len(model['accessors']) - 1)
                if index not in cache:
                    cache[index] = attribute_bounds(model, index, binary, buffer_size)
            position = attributes['POSITION']
            if 'min' not in model['accessors'][position] or 'max' not in model['accessors'][position]:
                raise ValueError
            count, low, high = cache[position]
            render_vertices += count
            if count % 3 or render_vertices > MAX_RENDER_VERTICES or ('NORMAL' in attributes and cache[attributes['NORMAL']][0] != count):
                raise ValueError
            bottom = [min(a, b) for a, b in zip(bottom, low, strict=True)]
            top = [max(a, b) for a, b in zip(top, high, strict=True)]
        view_ids = {model['accessors'][index]['bufferView'] for index in cache}
        if len(cache) != len(model['accessors']) or len(view_ids) != len(model['bufferViews']):
            raise ValueError
        if catalog_size is not None and any(
            not math.isclose(high - low, size, rel_tol=1e-5, abs_tol=1e-5) for low, high, size in zip(bottom, top, catalog_size, strict=True)
        ):
            raise ValueError
    except (AttributeError, KeyError, IndexError, OverflowError, RecursionError, TypeError, ValueError, struct.error) as exc:
        raise ValueError('Invalid embedded GLB fixture.') from exc
