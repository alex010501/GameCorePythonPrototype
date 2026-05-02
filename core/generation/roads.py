import heapq
import itertools
import random
from typing import Optional

from core.world import World
from core.hex import HexCoord
from core.enums import TerrainType, SettlementType
from core.generator_settings import WorldGenSettings
from core.road import RoadPath


class RoadGenerator:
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

    def generate(self) -> None:
        self.world.road_paths.clear()

        for cell in self.map.cells.values():
            cell.road_level = 0

        pairs = self.build_connection_pairs()

        used_pairs = set()

        for a, b, level in pairs:
            pair_key = tuple(sorted((a.id, b.id)))

            if pair_key in used_pairs:
                continue

            path = self.find_path(a.coord, b.coord)

            if path is None:
                continue

            used_pairs.add(pair_key)

            road_path = RoadPath(
                from_settlement_id=a.id,
                to_settlement_id=b.id,
                level=level,
                path=path,
            )

            self.world.road_paths.append(road_path)

            for coord in path:
                cell = self.map.get_cell(coord)

                if cell is not None:
                    cell.road_level = max(cell.road_level, level)

        print(f"Generated road paths: {len(self.world.road_paths)}")

    def build_connection_pairs(self):
        settlements = self.world.settlements

        pairs = []

        major = [
            settlement
            for settlement in settlements
            if settlement.type in (
                SettlementType.CAPITAL,
                SettlementType.METROPOLIS,
                SettlementType.CITY,
            )
        ]

        towns = [
            settlement
            for settlement in settlements
            if settlement.type == SettlementType.TOWN
        ]

        villages = [
            settlement
            for settlement in settlements
            if settlement.type == SettlementType.VILLAGE
        ]

        hubs = major + towns

        # 1. Крупные центры одной расы соединяются между собой.
        for settlement in major:
            same_race_major = [
                other
                for other in major
                if other.id != settlement.id
                and other.race == settlement.race
            ]

            nearest = self.get_nearest_settlements(
                settlement,
                same_race_major,
                self.settings.city_road_connection_count,
            )

            for other in nearest:
                pairs.append((settlement, other, 3))

        # 2. Межрасовые торговые связи между крупными центрами.
        for settlement in major:
            other_race_major = [
                other
                for other in major
                if other.id != settlement.id
                and other.race != settlement.race
            ]

            nearest = self.get_nearest_settlements(
                settlement,
                other_race_major,
                self.settings.cross_race_major_connections,
            )

            for other in nearest:
                pairs.append((settlement, other, 2))

        # 3. Town подключаются к хабам своей расы.
        for town in towns:
            same_race_hubs = [
                hub
                for hub in hubs
                if hub.id != town.id
                and hub.race == town.race
            ]

            nearest_same_race = self.get_nearest_settlements(
                town,
                same_race_hubs,
                self.settings.town_road_connection_count,
            )

            for other in nearest_same_race:
                pairs.append((town, other, 2))

            if len(nearest_same_race) == 0:
                nearest_any = self.get_nearest_settlements(
                    town,
                    [hub for hub in hubs if hub.id != town.id],
                    1,
                )

                for other in nearest_any:
                    pairs.append((town, other, 1))

        # 4. Деревни подключаются к ближайшему хабу своей расы.
        if self.settings.connect_villages_to_nearest:
            for village in villages:
                same_race_hubs = [
                    hub
                    for hub in hubs
                    if hub.race == village.race
                ]

                nearest_same_race = self.get_nearest_settlements(
                    village,
                    same_race_hubs,
                    self.settings.village_road_connection_count,
                )

                if nearest_same_race:
                    for other in nearest_same_race:
                        pairs.append((village, other, 1))
                else:
                    nearest_any = self.get_nearest_settlements(
                        village,
                        hubs,
                        self.settings.village_road_connection_count,
                    )

                    for other in nearest_any:
                        pairs.append((village, other, 1))

        return pairs

    def get_nearest_settlements(
        self,
        settlement,
        candidates,
        count: int,
    ):
        filtered = [
            candidate
            for candidate in candidates
            if candidate.id != settlement.id
        ]

        filtered.sort(
            key=lambda other: settlement.coord.distance_to(other.coord)
        )

        return filtered[:count]

    def find_path(
        self,
        start: HexCoord,
        goal: HexCoord,
    ) -> Optional[list[HexCoord]]:
        open_heap = []
        counter = itertools.count()

        heapq.heappush(
            open_heap,
            (0.0, next(counter), start),
        )

        came_from: dict[HexCoord, HexCoord] = {}
        g_score: dict[HexCoord, float] = {start: 0.0}

        max_cost = self.map.radius * self.settings.road_max_search_multiplier

        while open_heap:
            _, _, current = heapq.heappop(open_heap)

            if current == goal:
                return self.reconstruct_path(came_from, current)

            if g_score[current] > max_cost:
                continue

            for neighbor_cell in self.map.get_neighbors(current):
                if not self.is_road_passable(neighbor_cell):
                    continue

                neighbor = neighbor_cell.coord
                move_cost = self.get_road_move_cost(current, neighbor)

                tentative_g = g_score[current] + move_cost

                if tentative_g >= g_score.get(neighbor, float("inf")):
                    continue

                came_from[neighbor] = current
                g_score[neighbor] = tentative_g

                f_score = tentative_g + self.heuristic(neighbor, goal)

                heapq.heappush(
                    open_heap,
                    (f_score, next(counter), neighbor),
                )

        return None

    def heuristic(self, a: HexCoord, b: HexCoord) -> float:
        return a.distance_to(b)

    def is_road_passable(self, cell) -> bool:
        if cell.terrain == TerrainType.OCEAN:
            return False

        return True

    def get_road_move_cost(self, current: HexCoord, neighbor: HexCoord) -> float:
        current_cell = self.map.get_cell(current)
        neighbor_cell = self.map.get_cell(neighbor)

        if neighbor_cell is None:
            return 999.0

        cost = neighbor_cell.movement_cost

        if neighbor_cell.terrain == TerrainType.MOUNTAINS:
            cost *= self.settings.road_mountain_cost_multiplier

        if neighbor_cell.has_river:
            cost += self.settings.road_river_crossing_cost

        if current_cell is not None:
            if current_cell.has_river and neighbor_cell.has_river:
                cost *= self.settings.road_same_river_bonus

        # Дороги любят уже существующие дороги.
        if neighbor_cell.road_level > 0:
            cost *= 0.65

        key = (
            neighbor_cell.coord.q,
            neighbor_cell.coord.r,
            neighbor_cell.coord.s,
        )

        danger = self.world.danger_by_coord.get(key, 0.0)
        cost += danger * 4.0

        return cost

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