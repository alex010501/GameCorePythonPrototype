import math

from perlin_noise import PerlinNoise

from core.hex import HexCoord
from core.map import HexMap


def clamp(value: float, min_value: float = 0.0, max_value: float = 1.0) -> float:
    return max(min_value, min(max_value, value))


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0

    values = sorted(values)
    p = clamp(p, 0.0, 1.0)

    idx = (len(values) - 1) * p
    lo = math.floor(idx)
    hi = math.ceil(idx)

    if lo == hi:
        return values[int(idx)]

    weight = idx - lo
    return values[lo] * (1.0 - weight) + values[hi] * weight


def noise01(noise: PerlinNoise, x: float, y: float) -> float:
    value = noise([x, y])
    return clamp((value + 1.0) / 2.0)


def cube_to_pixel(coord: HexCoord) -> tuple[float, float]:
    q = coord.q
    r = coord.r

    x = math.sqrt(3.0) * (q + r / 2.0)
    y = 1.5 * r

    return x, y


class HexProjection:
    def __init__(self, hex_map: HexMap):
        self.xy_cache: dict[HexCoord, tuple[float, float]] = {}
        self.max_abs_x = 1.0
        self.max_abs_y = 1.0

        self.prepare(hex_map)

    def prepare(self, hex_map: HexMap) -> None:
        self.xy_cache.clear()

        for coord in hex_map.cells:
            self.xy_cache[coord] = cube_to_pixel(coord)

        if not self.xy_cache:
            self.max_abs_x = 1.0
            self.max_abs_y = 1.0
            return

        self.max_abs_x = max(abs(x) for x, _ in self.xy_cache.values())
        self.max_abs_y = max(abs(y) for _, y in self.xy_cache.values())

        if self.max_abs_x == 0:
            self.max_abs_x = 1.0

        if self.max_abs_y == 0:
            self.max_abs_y = 1.0

    def normalized(self, coord: HexCoord) -> tuple[float, float]:
        x, y = self.xy_cache[coord]
        return x / self.max_abs_x, y / self.max_abs_y