from dataclasses import dataclass, field

from core.hex import HexCoord
from core.enums import (
    SettlementSpecialization,
    ResourceType,
    GoodsType,
    EconomicBuildingType,
    TradeNodeType,
    TradeEdgeType,
)


@dataclass
class EconomicBuilding:
    id: int
    settlement_id: int
    type: EconomicBuildingType
    level: int = 1
    quality_bonus: float = 0.0


@dataclass
class ResourceSource:
    id: int
    coord: HexCoord
    type: ResourceType
    richness: float
    danger: float = 0.0
    owner_settlement_id: int | None = None


@dataclass
class SettlementEconomy:
    settlement_id: int
    specialization: SettlementSpecialization

    buildings: list[EconomicBuilding] = field(default_factory=list)

    supply: dict[GoodsType, float] = field(default_factory=dict)
    demand: dict[GoodsType, float] = field(default_factory=dict)

    availability: dict[GoodsType, float] = field(default_factory=dict)
    base_prices: dict[GoodsType, float] = field(default_factory=dict)


@dataclass
class TradeNode:
    id: int
    type: TradeNodeType
    coord: HexCoord

    settlement_id: int | None = None
    resource_source_id: int | None = None


@dataclass
class TradeEdge:
    from_node_id: int
    to_node_id: int
    type: TradeEdgeType

    cost: float
    danger: float
    path: list[HexCoord]


@dataclass
class TradeRoute:
    from_settlement_id: int
    to_settlement_id: int

    goods: GoodsType
    trade_value: float
    route_cost: float
    danger: float
    path: list[HexCoord]