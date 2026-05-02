from dataclasses import dataclass
from typing import Optional

from core.hex import HexCoord
from core.enums import TerrainType, BiomeType


@dataclass
class HexCell:
    coord: HexCoord

    terrain: TerrainType = TerrainType.PLAINS
    biome: BiomeType = BiomeType.TEMPERATE_GRASSLAND

    elevation: float = 0.0
    moisture: float = 0.0
    temperature: float = 0.0

    movement_cost: float = 1.0

    has_river: bool = False
    river_level: int = 0

    settlement_id: Optional[int] = None
    road_level: int = 0

    def is_passable(self) -> bool:
        return self.terrain != TerrainType.OCEAN

    def has_settlement(self) -> bool:
        return self.settlement_id is not None