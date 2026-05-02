import random

from core.world import World
from core.population import PopulationGroup
from core.enums import RaceType, Gender, Estate, EraType, MagicElement
from core.generator_settings import WorldGenSettings

from core.simulation.population_settings import (
    PopulationSettings,
    RACE_LIFESPANS,
    RACE_MAGIC_ELEMENT,
)


class PopulationGenerator:
    def __init__(
        self,
        world: World,
        world_settings: WorldGenSettings,
        population_settings: PopulationSettings,
        seed: int,
    ):
        self.world = world
        self.world_settings = world_settings
        self.population_settings = population_settings
        self.random = random.Random(seed)

        self.next_group_id = 1

    def generate_initial_population(self) -> None:
        self.world.population_groups.clear()
        self.next_group_id = 1

        dominant_race = RaceType(self.world_settings.race_priority[0])
        era = self.world_settings.era

        for settlement in self.world.settlements:
            self.generate_population_for_settlement(
                settlement=settlement,
                dominant_race=dominant_race,
                era=era,
            )

        print(f"Generated population groups: {len(self.world.population_groups)}")
        print(f"Generated total population: {self.get_total_population()}")

    def generate_population_for_settlement(
        self,
        settlement,
        dominant_race: RaceType,
        era: EraType,
    ) -> None:
        total_population = settlement.population

        slave_share = 0.0

        if settlement.race == dominant_race:
            slave_share = self.population_settings.slave_share_by_era.get(era, 0.0)

        slave_count = int(total_population * slave_share)
        free_count = total_population - slave_count

        self.generate_free_population(settlement, free_count)
        self.generate_slave_population(settlement, slave_count)

    def generate_free_population(self, settlement, count: int) -> None:
        if count <= 0:
            return

        distribution = self.population_settings.estate_distribution_by_settlement_type.get(
            settlement.type
        )

        if distribution is None:
            return

        for estate, share in distribution.items():
            estate_count = int(count * share)

            if estate_count <= 0:
                continue

            self.create_groups_by_gender_and_age(
                settlement_id=settlement.id,
                race=settlement.race,
                estate=estate,
                count=estate_count,
            )

    def generate_slave_population(self, settlement, count: int) -> None:
        if count <= 0:
            return

        possible_slave_races = [
            race for race in RaceType
            if race != settlement.race
        ]

        remaining = count

        while remaining > 0:
            group_count = min(remaining, self.random.randint(20, 120))
            remaining -= group_count

            race = self.random.choice(possible_slave_races)

            self.create_groups_by_gender_and_age(
                settlement_id=settlement.id,
                race=race,
                estate=Estate.SLAVE,
                count=group_count,
            )

    def create_groups_by_gender_and_age(
        self,
        settlement_id: int,
        race: RaceType,
        estate: Estate,
        count: int,
    ) -> None:
        if count <= 0:
            return

        male_count = count // 2
        female_count = count - male_count

        self.create_age_groups(
            settlement_id=settlement_id,
            race=race,
            gender=Gender.MALE,
            estate=estate,
            count=male_count,
        )

        self.create_age_groups(
            settlement_id=settlement_id,
            race=race,
            gender=Gender.FEMALE,
            estate=estate,
            count=female_count,
        )

    def create_age_groups(
        self,
        settlement_id: int,
        race: RaceType,
        gender: Gender,
        estate: Estate,
        count: int,
    ) -> None:
        if count <= 0:
            return

        lifespan = RACE_LIFESPANS[race]

        # Упрощённая возрастная структура:
        # много взрослых среднего возраста, меньше стариков.
        age_bands = [
            (10, int(lifespan * 0.25), 0.36),
            (int(lifespan * 0.25), int(lifespan * 0.50), 0.34),
            (int(lifespan * 0.50), int(lifespan * 0.75), 0.22),
            (int(lifespan * 0.75), lifespan, 0.08),
        ]

        allocated = 0

        for i, (age_min, age_max, share) in enumerate(age_bands):
            if i == len(age_bands) - 1:
                group_count = count - allocated
            else:
                group_count = int(count * share)
                allocated += group_count

            if group_count <= 0:
                continue

            age = self.random.randint(max(10, age_min), max(10, age_max))

            self.world.population_groups.append(
                self.create_group(
                    settlement_id=settlement_id,
                    race=race,
                    gender=gender,
                    age=age,
                    estate=estate,
                    count=group_count,
                )
            )

    def create_group(
        self,
        settlement_id: int,
        race: RaceType,
        gender: Gender,
        age: int,
        estate: Estate,
        count: int,
        father_group_id: int | None = None,
        mother_group_id: int | None = None,
    ) -> PopulationGroup:
        lifespan = RACE_LIFESPANS[race]

        can_use_magic = self.random.random() < self.population_settings.magic_chance_by_race[race]
        magic_element = RACE_MAGIC_ELEMENT[race] if can_use_magic else MagicElement.NONE

        group = PopulationGroup(
            id=self.next_group_id,
            settlement_id=settlement_id,
            race=race,
            gender=gender,
            age=age,
            lifespan=lifespan,
            estate=estate,
            count=count,
            magic_element=magic_element,
            can_use_magic=can_use_magic,
            father_group_id=father_group_id,
            mother_group_id=mother_group_id,
        )

        self.next_group_id += 1

        return group

    def get_total_population(self) -> int:
        return sum(group.count for group in self.world.population_groups)