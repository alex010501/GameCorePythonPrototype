from dataclasses import dataclass

from core.hex import HexCoord
from core.enums import DangerSourceType


@dataclass
class DangerSource:
    id: int
    coord: HexCoord
    type: DangerSourceType

    strength: float
    radius: int

    monster_power: float = 0.0
    beast_power: float = 0.0