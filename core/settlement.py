from dataclasses import dataclass

from core.hex import HexCoord
from core.enums import SettlementType, RaceType


@dataclass
class Settlement:
    id: int
    name: str
    type: SettlementType
    race: RaceType
    coord: HexCoord

    population: int

    food_score: float = 0.0
    industry_score: float = 0.0
    trade_score: float = 0.0
    strategic_score: float = 0.0

    is_capital: bool = False