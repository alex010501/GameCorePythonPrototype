from dataclasses import dataclass, field

from core.map import HexMap
from core.settlement import Settlement
from core.road import RoadPath
from core.population import PopulationGroup
from core.danger import DangerSource
from core.economy import (
    ResourceSource,
    SettlementEconomy,
    TradeNode,
    TradeEdge,
    TradeRoute,
)


RiverPath = list[tuple[int, int, int]]


@dataclass
class World:
    hex_map: HexMap
    seed: int

    river_paths: list[RiverPath] = field(default_factory=list)

    settlements: list[Settlement] = field(default_factory=list)
    road_paths: list[RoadPath] = field(default_factory=list)

    population_groups: list[PopulationGroup] = field(default_factory=list)

    danger_sources: list[DangerSource] = field(default_factory=list)
    danger_by_coord: dict[tuple[int, int, int], float] = field(default_factory=dict)

    resource_sources: list[ResourceSource] = field(default_factory=list)
    settlement_economies: dict[int, SettlementEconomy] = field(default_factory=dict)

    trade_nodes: list[TradeNode] = field(default_factory=list)
    trade_edges: list[TradeEdge] = field(default_factory=list)
    trade_routes: list[TradeRoute] = field(default_factory=list)

    current_year: int = 0