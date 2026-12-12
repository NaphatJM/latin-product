import math
from abc import ABC
from abc import abstractmethod
from typing import Any


class RoomError(ValueError):
    pass


# Numerical safety bounds for persisted geometry, in metres; not a product room-size policy.
MIN_EDGE = 1e-6
MAX_COORDINATE = 1e4


def dimension(data: dict[str, Any], key: str) -> float:
    value = data.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise RoomError(f'{key} must be a positive finite number')
    try:
        number = float(value)
    except (OverflowError, ValueError) as exc:
        raise RoomError(f'{key} must be a positive finite number') from exc
    if not math.isfinite(number) or not MIN_EDGE <= number <= MAX_COORDINATE:
        raise RoomError(f'{key} must be a positive finite number')
    return number


class ManualRoomBuilder(ABC):
    @abstractmethod
    def build(self, data: dict[str, Any]) -> dict[str, Any]:
        pass


class RectangleBuilder(ManualRoomBuilder):
    def build(self, data: dict[str, Any]) -> dict[str, Any]:
        if set(data) - {'shape', 'width', 'length', 'height', 'openings'}:
            raise RoomError('unsupported room fields')
        width, length, height = (dimension(data, key) for key in ('width', 'length', 'height'))
        return {
            'shape': 'rectangle',
            'footprint': [[0, 0], [width, 0], [width, length], [0, length]],
            'height': height,
            'openings': data.get('openings', []),
        }


class LShapeBuilder(ManualRoomBuilder):
    def build(self, data: dict[str, Any]) -> dict[str, Any]:
        if set(data) - {'shape', 'width', 'length', 'height', 'cutout_width', 'cutout_length', 'openings'}:
            raise RoomError('unsupported room fields')
        width, length, height, cut_width, cut_length = (
            dimension(data, key) for key in ('width', 'length', 'height', 'cutout_width', 'cutout_length')
        )
        if cut_width >= width or cut_length >= length:
            raise RoomError('cutout must be smaller than the room')
        return {
            'shape': 'l_shape',
            'footprint': [
                [0, 0],
                [width, 0],
                [width, length - cut_length],
                [width - cut_width, length - cut_length],
                [width - cut_width, length],
                [0, length],
            ],
            'height': height,
            'openings': data.get('openings', []),
        }


BUILDERS: dict[str, ManualRoomBuilder] = {'rectangle': RectangleBuilder(), 'l_shape': LShapeBuilder()}


def validate_room(room: Any, shape: str) -> None:
    if not isinstance(room, dict) or room.get('shape') != shape:
        raise RoomError('invalid normalized room')
    dimension(room, 'height')
    footprint = room.get('footprint')
    if not isinstance(footprint, list) or not 3 <= len(footprint) <= 256:
        raise RoomError('invalid footprint')
    points: list[tuple[float, float]] = []
    for point in footprint:
        if not isinstance(point, (list, tuple)) or len(point) != 2:
            raise RoomError('invalid footprint point')
        if any(isinstance(value, bool) or not isinstance(value, (int, float)) for value in point):
            raise RoomError('invalid footprint point')
        try:
            x, z = float(point[0]), float(point[1])
        except (ValueError, OverflowError) as exc:
            raise RoomError('invalid footprint point') from exc
        if not all(math.isfinite(value) and abs(value) <= MAX_COORDINATE for value in (x, z)):
            raise RoomError('invalid footprint point')
        points.append((x, z))
    if len(set(points)) != len(points):
        raise RoomError('duplicate footprint point')
    count = len(points)
    for i, a in enumerate(points):
        b = points[(i + 1) % count]
        if math.hypot(b[0] - a[0], b[1] - a[1]) < MIN_EDGE:
            raise RoomError('degenerate footprint edge')
        for j in range(i + 1, count):
            if j == i + 1 or (i == 0 and j == count - 1):
                continue
            c, d = points[j], points[(j + 1) % count]
            if segments_intersect(a, b, c, d):
                raise RoomError('self-intersecting footprint')
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(points, points[1:] + points[:1], strict=True))
    if not math.isfinite(area) or area < MIN_EDGE * MIN_EDGE:
        raise RoomError('footprint must have positive winding and area')
    validate_openings(room.get('openings'), points, float(room['height']))


# Bounds use a one-nanometre tolerance for floating-point arithmetic, in metres.
OPENING_TOLERANCE = 1e-9


def validate_openings(openings: Any, points: list[tuple[float, float]], height: float) -> None:
    if not isinstance(openings, list):
        raise RoomError('invalid openings')
    rectangles: dict[int, list[tuple[float, float, float, float]]] = {}
    for opening in openings:
        if not isinstance(opening, dict) or set(opening) != {'wall', 'type', 'offset', 'width', 'height', 'sill'}:
            raise RoomError('invalid opening')
        wall = opening['wall']
        if isinstance(wall, bool) or not isinstance(wall, int) or not 0 <= wall < len(points):
            raise RoomError('invalid wall')
        if opening['type'] not in ('door', 'window'):
            raise RoomError('invalid opening type')
        values = []
        for key in ('offset', 'width', 'height', 'sill'):
            value = opening[key]
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise RoomError('invalid opening dimension')
            try:
                value = float(value)
            except (OverflowError, ValueError) as exc:
                raise RoomError('invalid opening dimension') from exc
            if not math.isfinite(value):
                raise RoomError('invalid opening dimension')
            values.append(value)
        offset, width, opening_height, sill = values
        a, b = points[wall], points[(wall + 1) % len(points)]
        length = math.hypot(b[0] - a[0], b[1] - a[1])
        if (
            offset < 0
            or sill < 0
            or width <= 0
            or opening_height <= 0
            or offset + width > length + OPENING_TOLERANCE
            or sill + opening_height > height + OPENING_TOLERANCE
            or (opening['type'] == 'door' and sill != 0)
        ):
            raise RoomError('opening outside wall')
        rect = (offset, offset + width, sill, sill + opening_height)
        for previous in rectangles.setdefault(wall, []):
            if (
                min(rect[1], previous[1]) - max(rect[0], previous[0]) > OPENING_TOLERANCE
                and min(rect[3], previous[3]) - max(rect[2], previous[2]) > OPENING_TOLERANCE
            ):
                raise RoomError('overlapping openings')
        rectangles[wall].append(rect)


def segments_intersect(a: tuple[float, float], b: tuple[float, float], c: tuple[float, float], d: tuple[float, float]) -> bool:
    def cross(p: tuple[float, float], q: tuple[float, float], r: tuple[float, float]) -> float:
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])

    def on_segment(p: tuple[float, float], q: tuple[float, float], r: tuple[float, float]) -> bool:
        return min(p[0], q[0]) <= r[0] <= max(p[0], q[0]) and min(p[1], q[1]) <= r[1] <= max(p[1], q[1])

    ab_c, ab_d, cd_a, cd_b = cross(a, b, c), cross(a, b, d), cross(c, d, a), cross(c, d, b)
    if ((ab_c > 0 and ab_d < 0) or (ab_c < 0 and ab_d > 0)) and ((cd_a > 0 and cd_b < 0) or (cd_a < 0 and cd_b > 0)):
        return True
    return (
        (ab_c == 0 and on_segment(a, b, c))
        or (ab_d == 0 and on_segment(a, b, d))
        or (cd_a == 0 and on_segment(c, d, a))
        or (cd_b == 0 and on_segment(c, d, b))
    )


def build_room(data: dict[str, Any]) -> dict[str, Any]:
    shape = data.get('shape')
    if not isinstance(shape, str) or shape not in BUILDERS:
        raise RoomError('unsupported shape')
    room = BUILDERS[shape].build(data)
    validate_room(room, shape)
    return room
