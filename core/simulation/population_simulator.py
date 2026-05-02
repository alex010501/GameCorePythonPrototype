import random
from collections import defaultdict

from core.world import World
from core.population import PopulationGroup
from core.enums import RaceType, Gender, Estate, MagicElement

from core.simulation.population_settings import (
    PopulationSettings,
    RACE_LIFESPANS,
    RACE_MAGIC_ELEMENT,
    ESTATE_ORDER,
)


class PopulationSimulator:
    def __init__(
        self,
        world: World,
        settings: PopulationSettings,
        seed: int,
    ):
        self.world = world
        self.settings = settings
        self.random = random.Random(seed)

        self.next_group_id = self.get_next_group_id()

        # Позже сюда подключится слой danger.
        self.settlement_danger: dict[int, float] = defaultdict(float)

        # Позже сюда подключится слой politics/war.
        self.settlement_war_pressure: dict[int, float] = defaultdict(float)

    def get_next_group_id(self) -> int:
        if not self.world.population_groups:
            return 1

        return max(group.id for group in self.world.population_groups) + 1

    def simulate_step(self) -> None:
        years = self.settings.simulation_step_years

        self.age_population(years)
        self.apply_deaths()
        self.apply_births()

        self.world.population_groups = [
            group for group in self.world.population_groups
            if group.count > 0
        ]

        self.world.current_year += years

    def age_population(self, years: int) -> None:
        for group in self.world.population_groups:
            group.age += years

    def apply_deaths(self) -> None:
        for group in self.world.population_groups:
            death_chance = self.get_death_chance(group)

            dead = int(group.count * death_chance)

            # Стохастическая поправка для малых групп.
            fractional = group.count * death_chance - dead

            if self.random.random() < fractional:
                dead += 1

            group.count = max(0, group.count - dead)

    def get_death_chance(self, group: PopulationGroup) -> float:
        age_ratio = group.age / group.lifespan

        # Случайная смертность.
        chance = self.settings.random_death_chance

        # Старость.
        if age_ratio > 0.55:
            old_age_factor = ((age_ratio - 0.55) / 0.45) ** 2
            chance += old_age_factor * self.settings.max_old_age_death_chance

        # Опасность около поселения.
        danger = self.settlement_danger[group.settlement_id]
        chance += danger * self.settings.danger_death_multiplier

        # Война / межрасовые столкновения.
        war_pressure = self.settlement_war_pressure[group.settlement_id]
        chance += war_pressure * self.settings.war_death_multiplier

        return max(0.0, min(0.95, chance))

    def apply_births(self) -> None:
        groups_by_settlement: dict[int, list[PopulationGroup]] = defaultdict(list)

        for group in self.world.population_groups:
            if group.count > 0:
                groups_by_settlement[group.settlement_id].append(group)

        new_groups: list[PopulationGroup] = []

        for settlement_id, groups in groups_by_settlement.items():
            male_groups = [
                group for group in groups
                if group.gender == Gender.MALE
                and group.is_reproductive_age()
                and group.estate != Estate.PRIEST
            ]

            female_groups = [
                group for group in groups
                if group.gender == Gender.FEMALE
                and group.is_reproductive_age()
            ]

            if not male_groups or not female_groups:
                continue

            for father_group in male_groups:
                fertility = self.get_race_birth_rate(father_group.race)
                expected_children = father_group.count * fertility

                child_count = int(expected_children)

                if self.random.random() < expected_children - child_count:
                    child_count += 1

                if child_count <= 0:
                    continue

                mother_group = self.choose_mother_group(
                    father_group=father_group,
                    female_groups=female_groups,
                )

                if mother_group is None:
                    continue

                child_group = self.create_child_group(
                    settlement_id=settlement_id,
                    father_group=father_group,
                    mother_group=mother_group,
                    count=child_count,
                )

                new_groups.append(child_group)

        self.world.population_groups.extend(new_groups)

    def get_race_birth_rate(self, race: RaceType) -> float:
        lifespan = RACE_LIFESPANS[race]

        # Чем меньше срок жизни, тем больше детей за 10 лет.
        # Human с lifespan 60 даёт базовую норму.
        return self.settings.base_birth_rate_per_10_years * (60.0 / lifespan)

    def choose_mother_group(
        self,
        father_group: PopulationGroup,
        female_groups: list[PopulationGroup],
    ) -> PopulationGroup | None:
        weighted_candidates = []

        father_estate_order = ESTATE_ORDER[father_group.estate]

        for mother_group in female_groups:
            mother_estate_order = ESTATE_ORDER[mother_group.estate]
            estate_distance = abs(father_estate_order - mother_estate_order)

            # Чем ближе сословие матери к отцу, тем выше шанс.
            estate_weight = 1.0 / ((1.0 + estate_distance) ** 2)

            # Больше группа — больше шанс выбора.
            weight = mother_group.count * estate_weight

            # Слабый бонус одной расе.
            if mother_group.race == father_group.race:
                weight *= 1.25

            weighted_candidates.append((weight, mother_group))

        total_weight = sum(weight for weight, _ in weighted_candidates)

        if total_weight <= 0:
            return None

        roll = self.random.uniform(0.0, total_weight)

        cumulative = 0.0

        for weight, group in weighted_candidates:
            cumulative += weight

            if roll <= cumulative:
                return group

        return weighted_candidates[-1][1]

    def create_child_group(
        self,
        settlement_id: int,
        father_group: PopulationGroup,
        mother_group: PopulationGroup,
        count: int,
    ) -> PopulationGroup:
        # Если расы родителей разные, пока берём расу матери.
        # Позже можно добавить гибридизацию / запрет межрасовых детей.
        child_race = mother_group.race

        gender = Gender.MALE if self.random.random() < 0.5 else Gender.FEMALE

        # По твоему правилу сословие ребёнка наследуется по матери.
        estate = mother_group.estate

        lifespan = RACE_LIFESPANS[child_race]

        can_use_magic = self.random.random() < self.settings.magic_chance_by_race[child_race]
        magic_element = RACE_MAGIC_ELEMENT[child_race] if can_use_magic else MagicElement.NONE

        group = PopulationGroup(
            id=self.next_group_id,
            settlement_id=settlement_id,
            race=child_race,
            gender=gender,
            age=self.settings.simulation_step_years,
            lifespan=lifespan,
            estate=estate,
            count=count,
            magic_element=magic_element,
            can_use_magic=can_use_magic,
            father_group_id=father_group.id,
            mother_group_id=mother_group.id,
        )

        self.next_group_id += 1

        return group