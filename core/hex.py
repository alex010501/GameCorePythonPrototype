from dataclasses import dataclass
from typing import List


@dataclass(frozen=True)
class HexCoord:
    q: int
    r: int
    s: int

    def __post_init__(self):
        if self.q + self.r + self.s != 0:
            raise ValueError("Invalid cube coordinate: q + r + s must be 0")

    def __add__(self, other: "HexCoord") -> "HexCoord":
        return HexCoord(
            self.q + other.q,
            self.r + other.r,
            self.s + other.s,
        )

    def distance_to(self, other: "HexCoord") -> int:
        return max(
            abs(self.q - other.q),
            abs(self.r - other.r),
            abs(self.s - other.s),
        )

    def neighbors(self) -> List["HexCoord"]:
        return [self + direction for direction in HEX_DIRECTIONS]


HEX_DIRECTIONS = [
    HexCoord(1, -1, 0),
    HexCoord(1, 0, -1),
    HexCoord(0, 1, -1),
    HexCoord(-1, 1, 0),
    HexCoord(-1, 0, 1),
    HexCoord(0, -1, 1),
]