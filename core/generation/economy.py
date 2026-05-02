import heapq
import itertools
import random
from collections import defaultdict

from core.world import World
from core.hex import HexCoord
from core.enums import (
    RaceType,
    TerrainType,
    BiomeType,
    SettlementType,
    SettlementSpecialization,
    ResourceType,
    GoodsType,
    EconomicBuildingType,
    TradeNodeType,
    TradeEdgeType,
)
from core.generator_settings import WorldGenSettings
from core.economy import (
    EconomicBuilding,
    ResourceSource,
    SettlementEconomy,
    TradeNode,
    TradeEdge,
    TradeRoute,
)


class EconomyGenerator:
    def __init__(
        self,
        world: World,
        settings: WorldGenSettings,
        seed: int,
    ):
        self.world = world
        self.map = world.hex_map
        self.settings = settings
        self.random = random.Random(seed)

        self.next_building_id = 1
        self.next_resource_id = 1
        self.next_trade_node_id = 1

    def generate(self) -> None:
        self.world.resource_sources.clear()
        self.world.settlement_economies.clear()
        self.world.trade_nodes.clear()
        self.world.trade_edges.clear()
        self.world.trade_routes.clear()

        self.assign_settlement_specializations()
        self.create_economic_buildings()
        self.create_resource_sources()
        self.build_trade_graph()
        self.find_profitable_trade_routes()
        self.calculate_goods_availability()
        self.calculate_base_prices()

        print(f"Generated resource sources: {len(self.world.resource_sources)}")
        print(f"Generated trade nodes: {len(self.world.trade_nodes)}")
        print(f"Generated trade edges: {len(self.world.trade_edges)}")
        print(f"Generated trade routes: {len(self.world.trade_routes)}")

    # =========================
    # 1. Специализации поселений
    # =========================

    def assign_settlement_specializations(self) -> None:
        for settlement in self.world.settlements:
            cell = self.map.get_cell(settlement.coord)
            specialization = self.choose_specialization(settlement, cell)

            self.world.settlement_economies[settlement.id] = SettlementEconomy(
                settlement_id=settlement.id,
                specialization=specialization,
            )

    def choose_specialization(self, settlement, cell) -> SettlementSpecialization:
        race = settlement.race

        if race == RaceType.DWARF:
            if cell.terrain in (TerrainType.MOUNTAINS, TerrainType.HILLS):
                return SettlementSpecialization.MINING
            return SettlementSpecialization.INDUSTRY

        if race == RaceType.FORG:
            if cell.has_river or self.is_near_coast(cell):
                return SettlementSpecialization.ALCHEMY
            return SettlementSpecialization.FISHING

        if race == RaceType.ELF:
            if cell.biome in (
                BiomeType.TEMPERATE_FOREST,
                BiomeType.BOREAL_FOREST,
                BiomeType.TROPICAL_FOREST,
            ):
                return SettlementSpecialization.CRAFT
            return SettlementSpecialization.RELIGIOUS

        if race == RaceType.HUMAN:
            if settlement.type in (
                SettlementType.CITY,
                SettlementType.METROPOLIS,
                SettlementType.CAPITAL,
            ):
                return SettlementSpecialization.TRADE
            return SettlementSpecialization.AGRICULTURE

        return SettlementSpecialization.AGRICULTURE

    # =========================
    # 2. Здания
    # =========================

    def create_economic_buildings(self) -> None:
        for settlement in self.world.settlements:
            economy = self.world.settlement_economies[settlement.id]

            buildings = self.get_buildings_for_settlement(settlement, economy.specialization)

            for building_type, level in buildings:
                economy.buildings.append(
                    EconomicBuilding(
                        id=self.next_building_id,
                        settlement_id=settlement.id,
                        type=building_type,
                        level=level,
                        quality_bonus=self.get_building_quality_bonus(settlement, building_type),
                    )
                )

                self.next_building_id += 1

    def get_buildings_for_settlement(
        self,
        settlement,
        specialization: SettlementSpecialization,
    ) -> list[tuple[EconomicBuildingType, int]]:
        buildings: list[tuple[EconomicBuildingType, int]] = []

        base_level = {
            SettlementType.VILLAGE: 1,
            SettlementType.TOWN: 2,
            SettlementType.CITY: 3,
            SettlementType.METROPOLIS: 4,
            SettlementType.CAPITAL: 4,
        }.get(settlement.type, 1)

        buildings.append((EconomicBuildingType.WAREHOUSE, max(1, base_level - 1)))

        if settlement.race == RaceType.HUMAN:
            buildings.append((EconomicBuildingType.MARKET, base_level))
            buildings.append((EconomicBuildingType.WORKSHOP, max(1, base_level - 1)))

        elif settlement.race == RaceType.ELF:
            buildings.append((EconomicBuildingType.WORKSHOP, base_level))
            if settlement.type != SettlementType.VILLAGE:
                buildings.append((EconomicBuildingType.TEMPLE, max(1, base_level - 1)))

        elif settlement.race == RaceType.FORG:
            buildings.append((EconomicBuildingType.ALCHEMY_HUT, base_level))
            if self.is_settlement_near_water(settlement):
                buildings.append((EconomicBuildingType.PORT, max(1, base_level - 1)))

        elif settlement.race == RaceType.DWARF:
            buildings.append((EconomicBuildingType.FORGE, base_level))
            buildings.append((EconomicBuildingType.WORKSHOP, max(1, base_level - 1)))

        if specialization == SettlementSpecialization.MINING:
            buildings.append((EconomicBuildingType.MINE, base_level))

        if specialization == SettlementSpecialization.MILITARY:
            buildings.append((EconomicBuildingType.BARRACKS, base_level))

        if specialization == SettlementSpecialization.TRADE:
            buildings.append((EconomicBuildingType.MARKET, base_level))

        return buildings

    def get_building_quality_bonus(
        self,
        settlement,
        building_type: EconomicBuildingType,
    ) -> float:
        if settlement.race == RaceType.ELF:
            return 0.25

        if settlement.race == RaceType.DWARF and building_type in (
            EconomicBuildingType.FORGE,
            EconomicBuildingType.WORKSHOP,
            EconomicBuildingType.MINE,
        ):
            return 0.30

        if settlement.race == RaceType.FORG and building_type == EconomicBuildingType.ALCHEMY_HUT:
            return 0.25

        if settlement.race == RaceType.HUMAN and building_type == EconomicBuildingType.MARKET:
            return 0.20

        return 0.0

    # =========================
    # 3. Ресурсы
    # =========================

    def create_resource_sources(self) -> None:
        for cell in self.map.cells.values():
            if not self.is_valid_resource_cell(cell):
                continue

            resource_type = self.pick_resource_type(cell)

            if resource_type is None:
                continue

            chance = self.get_resource_spawn_chance(cell, resource_type)

            if self.random.random() > chance:
                continue

            key = (cell.coord.q, cell.coord.r, cell.coord.s)

            self.world.resource_sources.append(
                ResourceSource(
                    id=self.next_resource_id,
                    coord=cell.coord,
                    type=resource_type,
                    richness=self.random.uniform(0.35, 1.0),
                    danger=self.world.danger_by_coord.get(key, 0.0),
                    owner_settlement_id=self.find_nearest_settlement_id(cell.coord),
                )
            )

            self.next_resource_id += 1

    def is_valid_resource_cell(self, cell) -> bool:
        if cell.terrain in (TerrainType.OCEAN, TerrainType.SHALLOW_WATER):
            return False

        if cell.has_settlement():
            return False

        return True

    def pick_resource_type(self, cell) -> ResourceType | None:
        options = []

        if cell.biome == BiomeType.TEMPERATE_GRASSLAND:
            options += [ResourceType.GRAIN, ResourceType.HERBS]

        if cell.biome in (
            BiomeType.TEMPERATE_FOREST,
            BiomeType.BOREAL_FOREST,
            BiomeType.TROPICAL_FOREST,
        ):
            options += [ResourceType.WOOD, ResourceType.HERBS]

        if cell.biome == BiomeType.WETLAND:
            options += [ResourceType.HERBS, ResourceType.POISON_PLANTS, ResourceType.FISH]

        if cell.terrain == TerrainType.HILLS:
            options += [ResourceType.STONE, ResourceType.COPPER, ResourceType.IRON]

        if cell.terrain == TerrainType.MOUNTAINS:
            options += [ResourceType.STONE, ResourceType.IRON, ResourceType.COAL, ResourceType.CRYSTAL]

        if cell.has_river:
            options += [ResourceType.FISH, ResourceType.HERBS]

        if not options:
            return None

        return self.random.choice(options)

    def get_resource_spawn_chance(
        self,
        cell,
        resource_type: ResourceType,
    ) -> float:
        chance = 0.08

        if resource_type in (ResourceType.IRON, ResourceType.COAL, ResourceType.CRYSTAL):
            chance += 0.12

        if resource_type in (ResourceType.HERBS, ResourceType.POISON_PLANTS):
            chance += 0.10

        if resource_type == ResourceType.FISH and cell.has_river:
            chance += 0.18

        if cell.terrain == TerrainType.MOUNTAINS:
            chance += 0.08

        return max(0.0, min(0.45, chance))

    # =========================
    # 4. Торговый граф
    # =========================

    def build_trade_graph(self) -> None:
        self.create_trade_nodes()
        self.create_trade_edges()

    def create_trade_nodes(self) -> None:
        for settlement in self.world.settlements:
            self.world.trade_nodes.append(
                TradeNode(
                    id=self.next_trade_node_id,
                    type=TradeNodeType.SETTLEMENT,
                    coord=settlement.coord,
                    settlement_id=settlement.id,
                )
            )
            self.next_trade_node_id += 1

        for source in self.world.resource_sources:
            self.world.trade_nodes.append(
                TradeNode(
                    id=self.next_trade_node_id,
                    type=TradeNodeType.RESOURCE,
                    coord=source.coord,
                    resource_source_id=source.id,
                )
            )
            self.next_trade_node_id += 1

    def create_trade_edges(self) -> None:
        settlement_nodes = [
            node for node in self.world.trade_nodes
            if node.type == TradeNodeType.SETTLEMENT
        ]

        resource_nodes = [
            node for node in self.world.trade_nodes
            if node.type == TradeNodeType.RESOURCE
        ]

        # Ресурсы соединяем только с ближайшим поселением-владельцем.
        for resource_node in resource_nodes:
            source = self.get_resource_source(resource_node.resource_source_id)

            if source is None or source.owner_settlement_id is None:
                continue

            settlement_node = self.get_settlement_trade_node(source.owner_settlement_id)

            if settlement_node is None:
                continue

            path, cost, danger = self.find_trade_path(
                resource_node.coord,
                settlement_node.coord,
            )

            if path is not None:
                self.world.trade_edges.append(
                    TradeEdge(
                        from_node_id=resource_node.id,
                        to_node_id=settlement_node.id,
                        type=TradeEdgeType.TRAIL,
                        cost=cost,
                        danger=danger,
                        path=path,
                    )
                )

        # Поселения соединяем не все со всеми, а только через поиск выгодных маршрутов ниже.
        # Здесь можно оставить пусто или создать короткие локальные связи.
        for node in settlement_nodes:
            nearest = self.get_nearest_trade_nodes(node, settlement_nodes, count=4)

            for other in nearest:
                if node.id >= other.id:
                    continue

                path, cost, danger = self.find_trade_path(node.coord, other.coord)

                if path is None:
                    continue

                if cost > self.map.radius * 5.5:
                    continue

                self.world.trade_edges.append(
                    TradeEdge(
                        from_node_id=node.id,
                        to_node_id=other.id,
                        type=TradeEdgeType.ROAD,
                        cost=cost,
                        danger=danger,
                        path=path,
                    )
                )

    # =========================
    # 5. Выгодные маршруты
    # =========================

    def find_profitable_trade_routes(self) -> None:
        settlements = self.world.settlements

        for settlement in settlements:
            candidates = [
                other for other in settlements
                if other.id != settlement.id
            ]

            scored = []

            for other in candidates:
                best_goods, supply, demand = self.find_best_goods_pair(settlement.id, other.id)

                if best_goods is None:
                    continue

                path, route_cost, danger = self.find_trade_path(
                    settlement.coord,
                    other.coord,
                )

                if path is None:
                    continue

                relation = self.get_relation(settlement, other)

                trade_value = (
                    supply * demand * relation
                    - route_cost * 0.06
                    - danger * self.settings.danger_trade_penalty_weight
                )

                if trade_value >= self.settings.trade_route_min_value:
                    scored.append((trade_value, other, best_goods, path, route_cost, danger))

            scored.sort(key=lambda item: item[0], reverse=True)

            max_count = self.random.randint(
                self.settings.trade_partner_min_count,
                self.settings.trade_partner_max_count,
            )

            for trade_value, other, goods, path, route_cost, danger in scored[:max_count]:
                if self.route_exists(settlement.id, other.id, goods):
                    continue

                self.world.trade_routes.append(
                    TradeRoute(
                        from_settlement_id=settlement.id,
                        to_settlement_id=other.id,
                        goods=goods,
                        trade_value=trade_value,
                        route_cost=route_cost,
                        danger=danger,
                        path=path,
                    )
                )

    def find_best_goods_pair(
        self,
        from_settlement_id: int,
        to_settlement_id: int,
    ) -> tuple[GoodsType | None, float, float]:
        from_economy = self.world.settlement_economies[from_settlement_id]
        to_economy = self.world.settlement_economies[to_settlement_id]

        best_goods = None
        best_score = 0.0
        best_supply = 0.0
        best_demand = 0.0

        self.calculate_local_supply_demand(from_economy)
        self.calculate_local_supply_demand(to_economy)

        for goods in GoodsType:
            supply = from_economy.supply.get(goods, 0.0)
            demand = to_economy.demand.get(goods, 0.0)

            score = supply * demand

            if score > best_score:
                best_score = score
                best_goods = goods
                best_supply = supply
                best_demand = demand

        return best_goods, best_supply, best_demand

    def calculate_local_supply_demand(self, economy: SettlementEconomy) -> None:
        if economy.supply and economy.demand:
            return

        settlement = self.get_settlement(economy.settlement_id)

        if settlement is None:
            return

        for goods in GoodsType:
            economy.supply.setdefault(goods, 0.08)
            economy.demand.setdefault(goods, 0.20)

        # Базовый спрос по расам
        if settlement.race == RaceType.HUMAN:
            economy.demand[GoodsType.METAL] += 0.35
            economy.demand[GoodsType.FOOD] += 0.30
            economy.demand[GoodsType.TOOLS] += 0.35
            economy.supply[GoodsType.TOOLS] += 0.20

        elif settlement.race == RaceType.ELF:
            economy.supply[GoodsType.LUXURY] += 0.35
            economy.supply[GoodsType.MAGIC_ARTIFACTS] += 0.25
            economy.supply[GoodsType.WEAPONS] += 0.20
            economy.demand[GoodsType.METAL] += 0.15

        elif settlement.race == RaceType.FORG:
            economy.supply[GoodsType.POTIONS] += 0.40
            economy.supply[GoodsType.POISONS] += 0.35
            economy.supply[GoodsType.MEDICINE] += 0.30
            economy.demand[GoodsType.TOOLS] += 0.20

        elif settlement.race == RaceType.DWARF:
            economy.supply[GoodsType.METAL] += 0.45
            economy.supply[GoodsType.WEAPONS] += 0.40
            economy.supply[GoodsType.ARMOR] += 0.40
            economy.supply[GoodsType.MECHANISMS] += 0.28
            economy.demand[GoodsType.FOOD] += 0.30

        # Специализация
        specialization = economy.specialization

        if specialization == SettlementSpecialization.AGRICULTURE:
            economy.supply[GoodsType.FOOD] += 0.55

        elif specialization == SettlementSpecialization.MINING:
            economy.supply[GoodsType.METAL] += 0.45
            economy.supply[GoodsType.TOOLS] += 0.12

        elif specialization == SettlementSpecialization.ALCHEMY:
            economy.supply[GoodsType.POTIONS] += 0.35
            economy.supply[GoodsType.POISONS] += 0.30
            economy.supply[GoodsType.MEDICINE] += 0.25

        elif specialization == SettlementSpecialization.TRADE:
            economy.supply[GoodsType.LUXURY] += 0.20
            economy.demand[GoodsType.FOOD] += 0.20
            economy.demand[GoodsType.METAL] += 0.20

    # =========================
    # 6. Доступность и цены
    # =========================

    def calculate_goods_availability(self) -> None:
        for economy in self.world.settlement_economies.values():
            self.calculate_local_supply_demand(economy)

            for goods in GoodsType:
                local_supply = economy.supply.get(goods, 0.0)
                import_supply = self.get_import_supply(economy.settlement_id, goods)

                economy.availability[goods] = max(0.0, min(1.0, local_supply + import_supply))

    def get_import_supply(
        self,
        settlement_id: int,
        goods: GoodsType,
    ) -> float:
        total = 0.0

        for route in self.world.trade_routes:
            if route.to_settlement_id != settlement_id:
                continue

            if route.goods != goods:
                continue

            total += max(0.0, route.trade_value) * 0.18

        return min(0.75, total)

    def calculate_base_prices(self) -> None:
        base_prices = {
            GoodsType.FOOD: self.settings.base_price_food,
            GoodsType.WOOD_GOODS: self.settings.base_price_wood_goods,
            GoodsType.METAL: self.settings.base_price_metal,
            GoodsType.TOOLS: self.settings.base_price_tools,
            GoodsType.WEAPONS: self.settings.base_price_weapons,
            GoodsType.ARMOR: self.settings.base_price_armor,
            GoodsType.POTIONS: self.settings.base_price_potions,
            GoodsType.POISONS: self.settings.base_price_poisons,
            GoodsType.MEDICINE: self.settings.base_price_medicine,
            GoodsType.LUXURY: self.settings.base_price_luxury,
            GoodsType.MECHANISMS: self.settings.base_price_mechanisms,
            GoodsType.MAGIC_ARTIFACTS: self.settings.base_price_magic_artifacts,
        }

        for settlement in self.world.settlements:
            economy = self.world.settlement_economies[settlement.id]

            markup = self.get_race_markup(settlement.race)

            for goods in GoodsType:
                base = base_prices[goods]
                availability = economy.availability.get(goods, 0.0)
                demand = economy.demand.get(goods, 0.0)

                scarcity_multiplier = 1.0 + max(0.0, demand - availability)
                economy.base_prices[goods] = base * markup * scarcity_multiplier

    def get_race_markup(self, race: RaceType) -> float:
        if race == RaceType.HUMAN:
            return 1.00

        if race == RaceType.ELF:
            return 1.45

        if race == RaceType.FORG:
            return 0.82

        if race == RaceType.DWARF:
            return 1.35

        return 1.0

    # =========================
    # Pathfinding / route cost
    # =========================

    def find_trade_path(
        self,
        start: HexCoord,
        goal: HexCoord,
    ) -> tuple[list[HexCoord] | None, float, float]:
        open_heap = []
        counter = itertools.count()

        heapq.heappush(open_heap, (0.0, next(counter), start))

        came_from: dict[HexCoord, HexCoord] = {}
        g_score: dict[HexCoord, float] = {start: 0.0}

        danger_score: dict[HexCoord, float] = {start: 0.0}

        while open_heap:
            _, _, current = heapq.heappop(open_heap)

            if current == goal:
                path = self.reconstruct_path(came_from, current)
                return path, g_score[current], danger_score[current]

            for neighbor_cell in self.map.get_neighbors(current):
                if neighbor_cell.terrain == TerrainType.OCEAN:
                    continue

                neighbor = neighbor_cell.coord
                cost = self.get_trade_move_cost(current, neighbor)
                danger = self.get_cell_danger(neighbor)

                tentative_g = g_score[current] + cost

                if tentative_g >= g_score.get(neighbor, float("inf")):
                    continue

                came_from[neighbor] = current
                g_score[neighbor] = tentative_g
                danger_score[neighbor] = danger_score[current] + danger

                f_score = tentative_g + neighbor.distance_to(goal)

                heapq.heappush(open_heap, (f_score, next(counter), neighbor))

        return None, 0.0, 0.0

    def get_trade_move_cost(
        self,
        current: HexCoord,
        neighbor: HexCoord,
    ) -> float:
        current_cell = self.map.get_cell(current)
        neighbor_cell = self.map.get_cell(neighbor)

        if neighbor_cell is None:
            return 999.0

        terrain_cost = neighbor_cell.movement_cost * self.settings.terrain_trade_cost_weight

        height_penalty = 0.0
        if current_cell is not None:
            height_delta = abs(neighbor_cell.elevation - current_cell.elevation)
            height_penalty = height_delta * self.settings.height_trade_penalty_weight

        danger = self.get_cell_danger(neighbor)
        danger_penalty = danger * self.settings.danger_trade_penalty_weight

        road_bonus = 0.0
        if neighbor_cell.road_level > 0:
            road_bonus = self.settings.road_trade_bonus * neighbor_cell.road_level

        river_bonus = 0.0
        if current_cell is not None:
            if current_cell.has_river and neighbor_cell.has_river:
                river_bonus = 0.12

        cost = terrain_cost + height_penalty + danger_penalty - road_bonus - river_bonus

        return max(0.15, cost)

    def get_cell_danger(self, coord: HexCoord) -> float:
        key = (coord.q, coord.r, coord.s)
        return self.world.danger_by_coord.get(key, 0.0)

    def reconstruct_path(
        self,
        came_from: dict[HexCoord, HexCoord],
        current: HexCoord,
    ) -> list[HexCoord]:
        path = [current]

        while current in came_from:
            current = came_from[current]
            path.append(current)

        path.reverse()
        return path

    # =========================
    # Helpers
    # =========================

    def get_nearest_trade_nodes(
        self,
        node,
        candidates,
        count: int,
    ):
        filtered = [
            candidate
            for candidate in candidates
            if candidate.id != node.id
        ]

        filtered.sort(
            key=lambda other: node.coord.distance_to(other.coord)
        )

        return filtered[:count]

    def get_relation(self, a, b) -> float:
        if a.race == b.race:
            return 1.15

        # Пока нет политики, поэтому межрасовые отношения базовые.
        return 0.85

    def route_exists(
        self,
        a_id: int,
        b_id: int,
        goods: GoodsType,
    ) -> bool:
        for route in self.world.trade_routes:
            same_direction = (
                route.from_settlement_id == a_id
                and route.to_settlement_id == b_id
            )

            reverse_direction = (
                route.from_settlement_id == b_id
                and route.to_settlement_id == a_id
            )

            if (same_direction or reverse_direction) and route.goods == goods:
                return True

        return False

    def find_nearest_settlement_id(self, coord: HexCoord) -> int | None:
        if not self.world.settlements:
            return None

        settlement = min(
            self.world.settlements,
            key=lambda s: s.coord.distance_to(coord),
        )

        return settlement.id

    def get_settlement(self, settlement_id: int):
        for settlement in self.world.settlements:
            if settlement.id == settlement_id:
                return settlement

        return None

    def get_resource_source(self, resource_id: int | None):
        if resource_id is None:
            return None

        for source in self.world.resource_sources:
            if source.id == resource_id:
                return source

        return None

    def get_settlement_trade_node(self, settlement_id: int):
        for node in self.world.trade_nodes:
            if node.settlement_id == settlement_id:
                return node

        return None

    def is_near_coast(self, cell) -> bool:
        for neighbor in self.map.get_neighbors(cell.coord):
            if neighbor.terrain == TerrainType.SHALLOW_WATER:
                return True

        return False

    def is_settlement_near_water(self, settlement) -> bool:
        cell = self.map.get_cell(settlement.coord)

        if cell is None:
            return False

        if cell.has_river:
            return True

        return self.is_near_coast(cell)