import random

from core.world import World
from core.hex import HexCoord
from core.enums import TerrainType, BiomeType, SettlementType, RaceType
from core.generator_settings import WorldGenSettings
from core.settlement import Settlement

from core.generation.common import HexProjection, clamp


class SettlementGenerator:
    def __init__(
        self,
        world: World,
        settings: WorldGenSettings,
        projection: HexProjection,
        seed: int,
    ):
        self.world = world
        self.map = world.hex_map
        self.settings = settings
        self.projection = projection
        self.random = random.Random(seed)

        self.next_id = 1

    def generate(self) -> None:
        self.world.settlements.clear()
        self.next_id = 1

        for cell in self.map.cells.values():
            cell.settlement_id = None

        major_plan = self.build_major_settlement_plan()
        minor_plan = self.build_minor_settlement_plan()

        # Сначала крупные центры рас.
        self.place_planned_settlements(major_plan)

        # Потом мелкие поселения подтягиваются к крупным центрам своей расы.
        self.place_planned_settlements(minor_plan)

        self.write_settlement_ids_to_cells()

        print(f"Generated settlements: {len(self.world.settlements)}")
        self.print_race_summary()

    def build_major_settlement_plan(self) -> list[tuple[SettlementType, RaceType, int]]:
        plan: list[tuple[SettlementType, RaceType, int]] = []

        metropolis_races = [
            RaceType(race)
            for race in self.settings.metropolis_races
        ]

        metropolis_races = self.normalize_race_list(
            races=metropolis_races,
            target_count=self.settings.metropolis_count,
        )

        for race in metropolis_races:
            plan.append(
                (
                    SettlementType.METROPOLIS,
                    race,
                    self.settings.metropolis_min_spacing,
                )
            )

        city_races = [
            RaceType(race)
            for race in self.settings.city_races
        ]

        city_races = self.normalize_race_list(
            races=city_races,
            target_count=self.settings.city_count,
        )

        for race in city_races:
            plan.append(
                (
                    SettlementType.CITY,
                    race,
                    self.settings.city_min_spacing,
                )
            )

        town_races = self.expand_race_distribution(
            self.settings.town_race_distribution,
            self.settings.town_count,
        )

        for race in town_races:
            plan.append(
                (
                    SettlementType.TOWN,
                    race,
                    self.settings.town_min_spacing,
                )
            )

        return plan

    def build_minor_settlement_plan(self) -> list[tuple[SettlementType, RaceType, int]]:
        plan: list[tuple[SettlementType, RaceType, int]] = []

        village_races = self.expand_race_distribution(
            self.settings.village_race_distribution,
            self.settings.village_count,
        )

        for race in village_races:
            plan.append(
                (
                    SettlementType.VILLAGE,
                    race,
                    self.settings.settlement_min_spacing,
                )
            )

        return plan

    def expand_race_distribution(
        self,
        distribution: dict[str, int],
        target_count: int,
    ) -> list[RaceType]:
        races: list[RaceType] = []

        for race_name in self.settings.race_priority:
            count = distribution.get(race_name, 0)

            for _ in range(count):
                races.append(RaceType(race_name))

        return self.normalize_race_list(races, target_count)

    def normalize_race_list(
        self,
        races: list[RaceType],
        target_count: int,
    ) -> list[RaceType]:
        if target_count <= 0:
            return []

        if len(races) > target_count:
            return races[:target_count]

        if len(races) < target_count:
            priority = [
                RaceType(race_name)
                for race_name in self.settings.race_priority
            ]

            i = 0

            while len(races) < target_count:
                races.append(priority[i % len(priority)])
                i += 1

        return races

    def place_planned_settlements(
        self,
        plan: list[tuple[SettlementType, RaceType, int]],
    ) -> None:
        for settlement_type, race, min_spacing in plan:
            self.place_single_settlement(
                settlement_type=settlement_type,
                race=race,
                min_spacing=min_spacing,
            )

    def place_single_settlement(
        self,
        settlement_type: SettlementType,
        race: RaceType,
        min_spacing: int,
    ) -> None:
        candidates = [
            cell
            for cell in self.map.cells.values()
            if self.is_valid_settlement_cell(cell, settlement_type, race)
        ]

        scored = []

        for cell in candidates:
            if self.is_too_close_to_existing(cell.coord, min_spacing):
                continue

            score = self.get_settlement_score(
                cell=cell,
                settlement_type=settlement_type,
                race=race,
            )

            score += self.random.uniform(0.0, 0.08)
            scored.append((score, cell))

        if not scored:
            print(
                f"WARNING: no place for {race.value} "
                f"{settlement_type.value}"
            )
            return

        scored.sort(key=lambda x: x[0], reverse=True)

        _, best_cell = scored[0]

        settlement = self.create_settlement(
            settlement_type=settlement_type,
            race=race,
            coord=best_cell.coord,
        )

        self.world.settlements.append(settlement)

        # Сразу фиксируем занятость клетки.
        best_cell.settlement_id = settlement.id

    def is_valid_settlement_cell(
        self,
        cell,
        settlement_type: SettlementType,
        race: RaceType,
    ) -> bool:
        if cell.has_settlement():
            return False

        if cell.terrain in (TerrainType.OCEAN, TerrainType.SHALLOW_WATER):
            return False

        if cell.biome == BiomeType.ALPINE:
            return False

        if race == RaceType.DWARF:
            # Дварфы могут селиться в горах и высокогорьях.
            return True

        if settlement_type in (
            SettlementType.CITY,
            SettlementType.METROPOLIS,
            SettlementType.CAPITAL,
        ):
            if cell.terrain == TerrainType.MOUNTAINS:
                return False

        if race == RaceType.FORG:
            if cell.terrain == TerrainType.MOUNTAINS:
                return False

        if race == RaceType.HUMAN:
            if cell.biome in (BiomeType.TUNDRA, BiomeType.ALPINE):
                return False

        return True

    def is_too_close_to_existing(self, coord: HexCoord, min_spacing: int) -> bool:
        for settlement in self.world.settlements:
            if coord.distance_to(settlement.coord) < min_spacing:
                return True

        return False

    def get_settlement_score(
        self,
        cell,
        settlement_type: SettlementType,
        race: RaceType,
    ) -> float:
        food = self.get_food_score(cell)
        industry = self.get_industry_score(cell)
        trade = self.get_trade_score(cell)
        strategic = self.get_strategic_score(cell)

        if settlement_type == SettlementType.VILLAGE:
            base_score = (
                0.58 * food
                + 0.16 * industry
                + 0.16 * trade
                + 0.10 * strategic
            )
            race_weight = 0.34

        elif settlement_type == SettlementType.TOWN:
            base_score = (
                0.36 * food
                + 0.20 * industry
                + 0.30 * trade
                + 0.14 * strategic
            )
            race_weight = 0.42

        elif settlement_type == SettlementType.CITY:
            base_score = (
                0.25 * food
                + 0.22 * industry
                + 0.38 * trade
                + 0.15 * strategic
            )
            race_weight = 0.50

        else:
            base_score = (
                0.22 * food
                + 0.24 * industry
                + 0.40 * trade
                + 0.14 * strategic
            )
            race_weight = 0.54

        race_score = self.get_race_suitability_score(cell, race)
        territory_score = self.get_race_territory_score(cell, race)

        score = base_score + race_weight * race_score + territory_score

        if cell.terrain == TerrainType.MOUNTAINS and race != RaceType.DWARF:
            score -= self.settings.mountain_settlement_penalty

        if cell.has_river:
            score += self.settings.river_settlement_bonus

        if self.is_near_coast(cell):
            score += self.settings.coast_settlement_bonus

        return score

    def get_race_suitability_score(self, cell, race: RaceType) -> float:
        if race == RaceType.ELF:
            return self.get_elf_suitability(cell)

        if race == RaceType.DWARF:
            return self.get_dwarf_suitability(cell)

        if race == RaceType.FORG:
            return self.get_forg_suitability(cell)

        if race == RaceType.HUMAN:
            return self.get_human_suitability(cell)

        return 0.0

    def get_elf_suitability(self, cell) -> float:
        score = 0.0

        if cell.biome == BiomeType.TEMPERATE_FOREST:
            score += 0.85
        elif cell.biome == BiomeType.TROPICAL_FOREST:
            score += 0.72
        elif cell.biome == BiomeType.BOREAL_FOREST:
            score += 0.58
        elif cell.biome == BiomeType.TEMPERATE_GRASSLAND:
            score += 0.42

        if cell.terrain == TerrainType.HILLS:
            score += 0.18

        if cell.terrain == TerrainType.MOUNTAINS:
            score -= 0.25

        if cell.has_river:
            score += 0.14

        return clamp(score)

    def get_dwarf_suitability(self, cell) -> float:
        score = 0.0

        if cell.terrain == TerrainType.MOUNTAINS:
            score += 0.88
        elif cell.terrain == TerrainType.HILLS:
            score += 0.68

        if cell.biome == BiomeType.HIGHLAND:
            score += 0.45

        if cell.biome == BiomeType.BOREAL_FOREST:
            score += 0.16

        if cell.biome == BiomeType.WETLAND:
            score -= 0.35

        if self.is_near_coast(cell):
            score -= 0.12

        return clamp(score)

    def get_forg_suitability(self, cell) -> float:
        score = 0.0

        if cell.biome == BiomeType.WETLAND:
            score += 0.90

        if cell.has_river:
            score += 0.45

        if self.is_near_coast(cell):
            score += 0.55

        if cell.biome == BiomeType.TROPICAL_FOREST:
            score += 0.28

        if cell.biome == BiomeType.TEMPERATE_GRASSLAND:
            score += 0.18

        if cell.terrain == TerrainType.MOUNTAINS:
            score -= 0.65
        elif cell.terrain == TerrainType.HILLS:
            score -= 0.12

        return clamp(score)

    def get_human_suitability(self, cell) -> float:
        score = 0.0

        if cell.biome == BiomeType.TEMPERATE_GRASSLAND:
            score += 0.82
        elif cell.biome == BiomeType.SAVANNA:
            score += 0.58
        elif cell.biome == BiomeType.TEMPERATE_FOREST:
            score += 0.44
        elif cell.biome == BiomeType.STEPPE:
            score += 0.38

        if cell.has_river:
            score += 0.24

        if self.is_near_coast(cell):
            score += 0.22

        if cell.terrain == TerrainType.MOUNTAINS:
            score -= 0.55

        return clamp(score)

    def get_race_territory_score(self, cell, race: RaceType) -> float:
        major_same_race = [
            settlement
            for settlement in self.world.settlements
            if settlement.race == race
            and settlement.type in (
                SettlementType.TOWN,
                SettlementType.CITY,
                SettlementType.METROPOLIS,
                SettlementType.CAPITAL,
            )
        ]

        major_other_race = [
            settlement
            for settlement in self.world.settlements
            if settlement.race != race
            and settlement.type in (
                SettlementType.TOWN,
                SettlementType.CITY,
                SettlementType.METROPOLIS,
                SettlementType.CAPITAL,
            )
        ]

        score = 0.0

        if major_same_race:
            nearest_same = min(
                cell.coord.distance_to(settlement.coord)
                for settlement in major_same_race
            )

            same_bonus = max(0.0, 1.0 - nearest_same / self.map.radius)
            score += self.settings.same_race_hub_bonus * same_bonus

        if major_other_race:
            nearest_other = min(
                cell.coord.distance_to(settlement.coord)
                for settlement in major_other_race
            )

            other_pressure = max(0.0, 1.0 - nearest_other / self.map.radius)
            score -= self.settings.other_race_hub_penalty * other_pressure

        return score

    def get_food_score(self, cell) -> float:
        if cell.biome == BiomeType.TEMPERATE_GRASSLAND:
            return 0.95

        if cell.biome == BiomeType.TEMPERATE_FOREST:
            return 0.78

        if cell.biome == BiomeType.SAVANNA:
            return 0.68

        if cell.biome == BiomeType.TROPICAL_FOREST:
            return 0.58

        if cell.biome == BiomeType.WETLAND:
            return 0.55

        if cell.biome == BiomeType.STEPPE:
            return 0.52

        if cell.biome == BiomeType.BOREAL_FOREST:
            return 0.36

        if cell.biome == BiomeType.HIGHLAND:
            return 0.30

        if cell.biome == BiomeType.TUNDRA:
            return 0.16

        if cell.biome == BiomeType.DESERT:
            return 0.08

        return 0.35

    def get_industry_score(self, cell) -> float:
        score = 0.25

        if cell.terrain == TerrainType.HILLS:
            score += 0.35

        if cell.terrain == TerrainType.MOUNTAINS:
            score += 0.55

        if cell.biome == BiomeType.HIGHLAND:
            score += 0.30

        if cell.biome == BiomeType.BOREAL_FOREST:
            score += 0.15

        return clamp(score)

    def get_trade_score(self, cell) -> float:
        score = 0.25

        if cell.has_river:
            score += 0.30

        if self.is_near_coast(cell):
            score += 0.22

        dist_from_center = cell.coord.distance_to(HexCoord(0, 0, 0)) / self.map.radius
        score += 0.20 * (1.0 - dist_from_center)

        if cell.terrain == TerrainType.MOUNTAINS:
            score -= 0.25

        return clamp(score)

    def get_strategic_score(self, cell) -> float:
        score = 0.25

        if cell.terrain == TerrainType.HILLS:
            score += 0.20

        if cell.terrain == TerrainType.MOUNTAINS:
            score += 0.30

        mountain_neighbors = sum(
            1
            for neighbor in self.map.get_neighbors(cell.coord)
            if neighbor.terrain == TerrainType.MOUNTAINS
        )

        score += 0.06 * mountain_neighbors

        return clamp(score)

    def is_near_coast(self, cell) -> bool:
        for neighbor in self.map.get_neighbors(cell.coord):
            if neighbor.terrain == TerrainType.SHALLOW_WATER:
                return True

        return False

    def create_settlement(
        self,
        settlement_type: SettlementType,
        race: RaceType,
        coord: HexCoord,
    ) -> Settlement:
        is_capital = self.should_make_capital(settlement_type, race)
        final_type = SettlementType.CAPITAL if is_capital else settlement_type

        name = self.generate_name(final_type, race)

        if settlement_type == SettlementType.VILLAGE:
            population = self.random.randint(80, 600)

        elif settlement_type == SettlementType.TOWN:
            population = self.random.randint(1_200, 8_000)

        elif settlement_type == SettlementType.CITY:
            population = self.random.randint(15_000, 80_000)

        elif settlement_type == SettlementType.METROPOLIS:
            population = self.random.randint(120_000, 500_000)

        else:
            population = self.random.randint(80_000, 300_000)

        cell = self.map.get_cell(coord)

        settlement = Settlement(
            id=self.next_id,
            name=name,
            type=final_type,
            race=race,
            coord=coord,
            population=population,
            food_score=self.get_food_score(cell),
            industry_score=self.get_industry_score(cell),
            trade_score=self.get_trade_score(cell),
            strategic_score=self.get_strategic_score(cell),
            is_capital=is_capital,
        )

        self.next_id += 1

        return settlement

    def should_make_capital(
        self,
        settlement_type: SettlementType,
        race: RaceType,
    ) -> bool:
        if any(settlement.is_capital for settlement in self.world.settlements):
            return False

        if race.value != self.settings.capital_race:
            return False

        return settlement_type in (
            SettlementType.METROPOLIS,
            SettlementType.CITY,
        )

    def generate_name(
        self,
        settlement_type: SettlementType,
        race: RaceType,
    ) -> str:
        race_parts = {
            RaceType.ELF: {
                "prefixes": ["Eld", "Aer", "Lun", "Syl", "Ael", "Thal"],
                "roots": ["wind", "leaf", "moon", "song", "vale", "mist"],
            },
            RaceType.DWARF: {
                "prefixes": ["Dor", "Kar", "Brom", "Grun", "Thar", "Kaz"],
                "roots": ["rock", "forge", "hold", "deep", "anvil", "stone"],
            },
            RaceType.FORG: {
                "prefixes": ["Forg", "Vol", "Mur", "Ul", "Qua", "Bol"],
                "roots": ["reed", "marsh", "river", "pond", "mire", "fen"],
            },
            RaceType.HUMAN: {
                "prefixes": ["Ar", "Bel", "Mar", "Nor", "Var", "Zen"],
                "roots": ["ford", "gard", "market", "field", "gate", "crest"],
            },
        }

        suffixes = {
            SettlementType.VILLAGE: ["ton", "wick", "by", "ham"],
            SettlementType.TOWN: ["ford", "stead", "bridge", "market"],
            SettlementType.CITY: ["burg", "grad", "gate", "port"],
            SettlementType.METROPOLIS: ["crown", "spire", "throne", "capital"],
            SettlementType.CAPITAL: ["crown", "spire", "throne", "capital"],
        }

        parts = race_parts[race]

        return (
            self.random.choice(parts["prefixes"])
            + self.random.choice(parts["roots"])
            + self.random.choice(suffixes.get(settlement_type, ["hold"]))
        )

    def write_settlement_ids_to_cells(self) -> None:
        for cell in self.map.cells.values():
            cell.settlement_id = None

        for settlement in self.world.settlements:
            cell = self.map.get_cell(settlement.coord)

            if cell is not None:
                cell.settlement_id = settlement.id

    def print_race_summary(self) -> None:
        summary: dict[str, int] = {}

        for settlement in self.world.settlements:
            key = settlement.race.value

            if key not in summary:
                summary[key] = 0

            summary[key] += 1

        print(f"Settlement race summary: {summary}")