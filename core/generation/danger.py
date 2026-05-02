import random

from core.world import World
from core.hex import HexCoord
from core.enums import TerrainType, BiomeType, DangerSourceType
from core.generator_settings import WorldGenSettings
from core.danger import DangerSource


class DangerGenerator:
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

        self.center = HexCoord(0, 0, 0)
        self.next_id = 1

    def generate(self) -> None:
        self.world.danger_sources.clear()
        self.world.danger_by_coord.clear()
        self.next_id = 1

        self.place_danger_sources()
        self.calculate_danger_layer()

        print(f"Generated danger sources: {len(self.world.danger_sources)}")

    def place_danger_sources(self) -> None:
        self.place_sources(
            source_type=DangerSourceType.MONSTER_LAIR,
            count=self.settings.monster_lair_count,
            strength_range=(0.55, 1.0),
            radius_range=(3, 6),
        )

        self.place_sources(
            source_type=DangerSourceType.WILD_BEASTS,
            count=self.settings.beast_pack_count,
            strength_range=(0.25, 0.65),
            radius_range=(2, 5),
        )

        self.place_sources(
            source_type=DangerSourceType.BANDITS,
            count=self.settings.bandit_camp_count,
            strength_range=(0.35, 0.75),
            radius_range=(2, 4),
        )

    def place_sources(
        self,
        source_type: DangerSourceType,
        count: int,
        strength_range: tuple[float, float],
        radius_range: tuple[int, int],
    ) -> None:
        candidates = [
            cell
            for cell in self.map.cells.values()
            if self.is_valid_danger_source_cell(cell)
        ]

        scored = []

        for cell in candidates:
            score = self.get_danger_source_score(cell, source_type)
            score += self.random.uniform(0.0, 0.12)
            scored.append((score, cell))

        scored.sort(key=lambda item: item[0], reverse=True)

        placed = 0

        for _, cell in scored:
            if placed >= count:
                break

            if self.is_too_close_to_existing_source(cell.coord):
                continue

            strength = self.random.uniform(*strength_range)
            radius = self.random.randint(*radius_range)

            self.world.danger_sources.append(
                DangerSource(
                    id=self.next_id,
                    coord=cell.coord,
                    type=source_type,
                    strength=strength,
                    radius=radius,
                    monster_power=strength if source_type == DangerSourceType.MONSTER_LAIR else 0.0,
                    beast_power=strength if source_type == DangerSourceType.WILD_BEASTS else 0.0,
                )
            )

            self.next_id += 1
            placed += 1

    def is_valid_danger_source_cell(self, cell) -> bool:
        if cell.terrain in (TerrainType.OCEAN, TerrainType.SHALLOW_WATER):
            return False

        if cell.has_settlement():
            return False

        return True

    def is_too_close_to_existing_source(self, coord: HexCoord) -> bool:
        for source in self.world.danger_sources:
            if coord.distance_to(source.coord) < 3:
                return True

        return False

    def get_danger_source_score(
        self,
        cell,
        source_type: DangerSourceType,
    ) -> float:
        nearest_settlement_distance = self.get_nearest_settlement_distance(cell.coord)

        distance_score = min(
            1.0,
            nearest_settlement_distance / max(1, self.map.radius),
        )

        natural = self.get_natural_danger(cell)

        score = (
            self.settings.danger_distance_from_city_weight * distance_score
            + self.settings.natural_danger_weight * natural
        )

        if source_type == DangerSourceType.MONSTER_LAIR:
            if cell.terrain == TerrainType.MOUNTAINS:
                score += 0.25
            if cell.biome in (BiomeType.HIGHLAND, BiomeType.ALPINE):
                score += 0.20

        elif source_type == DangerSourceType.WILD_BEASTS:
            if cell.biome in (
                BiomeType.TEMPERATE_FOREST,
                BiomeType.BOREAL_FOREST,
                BiomeType.TROPICAL_FOREST,
                BiomeType.WETLAND,
            ):
                score += 0.25

        elif source_type == DangerSourceType.BANDITS:
            if cell.road_level > 0:
                score += 0.20

        return score

    def get_nearest_settlement_distance(self, coord: HexCoord) -> int:
        if not self.world.settlements:
            return self.map.radius

        return min(
            coord.distance_to(settlement.coord)
            for settlement in self.world.settlements
        )

    def get_natural_danger(self, cell) -> float:
        danger = 0.05

        if cell.terrain == TerrainType.MOUNTAINS:
            danger += 0.35
        elif cell.terrain == TerrainType.HILLS:
            danger += 0.15

        if cell.biome == BiomeType.ALPINE:
            danger += 0.35
        elif cell.biome == BiomeType.HIGHLAND:
            danger += 0.20
        elif cell.biome == BiomeType.WETLAND:
            danger += 0.28
        elif cell.biome == BiomeType.TROPICAL_FOREST:
            danger += 0.22
        elif cell.biome == BiomeType.DESERT:
            danger += 0.18
        elif cell.biome == BiomeType.TUNDRA:
            danger += 0.18

        if cell.has_river:
            danger += 0.04

        return max(0.0, min(1.0, danger))

    def calculate_danger_layer(self) -> None:
        for cell in self.map.cells.values():
            key = (cell.coord.q, cell.coord.r, cell.coord.s)

            natural_danger = self.get_natural_danger(cell)

            source_danger = 0.0

            for source in self.world.danger_sources:
                distance = cell.coord.distance_to(source.coord)

                if distance > source.radius:
                    continue

                influence = 1.0 - distance / source.radius
                source_danger += source.strength * influence

            nearest_settlement_distance = self.get_nearest_settlement_distance(cell.coord)
            distance_factor = min(
                1.0,
                nearest_settlement_distance / max(1, self.map.radius),
            )

            danger = (
                natural_danger
                + self.settings.danger_source_strength_weight * source_danger
                + 0.20 * distance_factor
            )

            self.world.danger_by_coord[key] = max(0.0, min(1.0, danger))