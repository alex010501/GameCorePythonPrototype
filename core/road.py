from dataclasses import dataclass

from core.hex import HexCoord


@dataclass
class RoadPath:
    from_settlement_id: int
    to_settlement_id: int
    level: int
    path: list[HexCoord]