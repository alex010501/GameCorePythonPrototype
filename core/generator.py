import random
from typing import Optional

from core.world import World
from core.generator_settings import WorldGenSettings

from core.generation.common import HexProjection
from core.generation.landscape import LandscapeGenerator
from core.generation.rivers import RiverGenerator
from core.generation.settlements import SettlementGenerator
from core.generation.roads import RoadGenerator
from core.simulation.population_settings import PopulationSettings
from core.simulation.population_generator import PopulationGenerator
from core.generation.danger import DangerGenerator
from core.generation.economy import EconomyGenerator


class WorldGenerator:
    def __init__(
        self,
        world: World,
        settings: Optional[WorldGenSettings] = None,
    ):
        self.world = world
        self.map = world.hex_map
        self.settings = settings or WorldGenSettings()

        self.random = random.Random(world.seed)

        self.elevation_seed = self.get_subseed(self.settings.elevation_seed)
        self.elevation_detail_seed = self.get_subseed(self.settings.elevation_detail_seed)
        self.ridge_seed = self.get_subseed(self.settings.ridge_seed)
        self.temperature_seed = self.get_subseed(self.settings.temperature_seed)
        self.moisture_seed = self.get_subseed(self.settings.moisture_seed)
        self.river_seed = self.get_subseed(self.settings.river_seed)

        self.settlement_seed = self.get_subseed(None)
        self.road_seed = self.get_subseed(None)

        self.population_seed = self.get_subseed(None)
        self.danger_seed = self.get_subseed(None)
        self.economy_seed = self.get_subseed(None)

    def get_subseed(self, seed: Optional[int]) -> int:
        if seed is not None:
            return seed

        return self.random.randint(0, 1_000_000_000)

    def generate(self) -> None:
        self.map.generate_empty()

        projection = HexProjection(self.map)

        landscape_generator = LandscapeGenerator(
            world=self.world,
            settings=self.settings,
            projection=projection,
            elevation_seed=self.elevation_seed,
            elevation_detail_seed=self.elevation_detail_seed,
            ridge_seed=self.ridge_seed,
            temperature_seed=self.temperature_seed,
            moisture_seed=self.moisture_seed,
        )

        river_generator = RiverGenerator(
            world=self.world,
            settings=self.settings,
            projection=projection,
            river_seed=self.river_seed,
        )

        settlement_generator = SettlementGenerator(
            world=self.world,
            settings=self.settings,
            projection=projection,
            seed=self.settlement_seed,
        )

        road_generator = RoadGenerator(
            world=self.world,
            settings=self.settings,
            seed=self.road_seed,
        )

        landscape_generator.generate_base_landscape()
        river_generator.generate()
        landscape_generator.finalize_landscape()

        settlement_generator.generate()
        population_generator = PopulationGenerator(
            world=self.world,
            world_settings=self.settings,
            population_settings=PopulationSettings(),
            seed=self.population_seed,
        )

        population_generator.generate_initial_population()

        danger_generator = DangerGenerator(
            world=self.world,
            settings=self.settings,
            seed=self.danger_seed,
        )
        danger_generator.generate()

        road_generator.generate()

        economy_generator = EconomyGenerator(
            world=self.world,
            settings=self.settings,
            seed=self.economy_seed,
        )

        economy_generator.generate()