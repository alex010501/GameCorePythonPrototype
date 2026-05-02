from core.world import World
from core.simulation.population_settings import PopulationSettings
from core.simulation.population_simulator import PopulationSimulator


class WorldSimulator:
    def __init__(
        self,
        world: World,
        seed: int,
        population_settings: PopulationSettings | None = None,
    ):
        self.world = world
        self.seed = seed

        self.population_settings = population_settings or PopulationSettings()

        self.population_simulator = PopulationSimulator(
            world=world,
            settings=self.population_settings,
            seed=seed + 1001,
        )

    def simulate_step(self) -> None:
        self.population_simulator.simulate_step()

    def simulate_steps(self, count: int) -> None:
        for _ in range(count):
            self.simulate_step()