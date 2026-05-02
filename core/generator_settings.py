from dataclasses import dataclass, field
from typing import Optional

from core.enums import EraType


def normalize_era(era: EraType | str) -> EraType:
    if isinstance(era, EraType):
        return era

    return EraType(era)


@dataclass
class WorldGenSettings:
    # =========================
    # Эпоха генерации
    # =========================

    era: EraType = EraType.ANTIQUITY

    # =========================
    # Вода
    # =========================

    ocean_edge_width: int = 1
    shallow_edge_width: int = 1

    # =========================
    # Высоты
    # =========================

    center_mountain_bias: float = 0.22
    edge_lowland_bias: float = 0.16

    macro_noise_scale: float = 0.85
    macro_noise_weight: float = 0.42

    detail_noise_scale: float = 3.6
    detail_noise_weight: float = 0.14

    ridge_noise_scale: float = 2.8
    ridge_noise_weight: float = 0.15

    hill_percentile: float = 0.70
    mountain_percentile: float = 0.91

    mountain_chain_count: int = 3
    mountain_chain_width_min: float = 0.10
    mountain_chain_width_max: float = 0.22
    mountain_chain_strength_min: float = 0.18
    mountain_chain_strength_max: float = 0.36

    local_peak_count: int = 6
    local_peak_radius_min: float = 0.12
    local_peak_radius_max: float = 0.28
    local_peak_strength_min: float = 0.10
    local_peak_strength_max: float = 0.26

    valley_count: int = 8
    valley_radius_min: float = 0.14
    valley_radius_max: float = 0.34
    valley_strength_min: float = 0.08
    valley_strength_max: float = 0.22

    highland_percentile: float = 0.82
    alpine_percentile: float = 0.97

    # =========================
    # Температура
    # =========================

    global_temperature: float = 1.0
    temperature_noise_scale: float = 1.6
    temperature_noise_weight: float = 0.10
    mountain_temperature_penalty: float = 0.38

    # =========================
    # Влажность
    # =========================

    global_moisture: float = 0.56
    moisture_noise_scale: float = 2.0
    moisture_noise_weight: float = 0.32
    coast_moisture_bonus: float = 0.15
    river_moisture_bonus: float = 0.25

    # =========================
    # Реки
    # =========================

    river_count: int = 10
    river_min_length: int = 5

    river_source_percentile: float = 0.68
    river_source_min_elevation: float = 0.48
    river_source_min_spacing: int = 3
    river_attempt_multiplier: int = 20

    river_downhill_weight: float = 5.0
    river_uphill_penalty: float = 18.0
    river_max_uphill_step: float = 0.020

    river_target_weight: float = 1.25
    river_mouth_alignment_weight: float = 2.5
    river_mouth_randomness: float = 0.35

    river_allow_merging: bool = False
    river_existing_penalty: float = 100.0
    river_near_existing_penalty: float = 1.5

    river_randomness: float = 0.035
    river_turn_penalty: float = 0.035

    # =========================
    # Поселения
    # =========================

    village_count: int = 18
    town_count: int = 8
    city_count: int = 3
    metropolis_count: int = 1

    settlement_min_spacing: int = 2
    town_min_spacing: int = 4
    city_min_spacing: int = 6
    metropolis_min_spacing: int = 8

    river_settlement_bonus: float = 0.28
    coast_settlement_bonus: float = 0.12
    mountain_settlement_penalty: float = 0.55

    race_priority: tuple[str, ...] = (
        "elf",
        "dwarf",
        "forg",
        "human",
    )

    capital_race: str = "elf"

    metropolis_races: tuple[str, ...] = (
        "elf",
    )

    city_races: tuple[str, ...] = (
        "elf",
        "dwarf",
        "forg",
    )

    town_race_distribution: dict[str, int] = field(
        default_factory=lambda: {
            "elf": 2,
            "dwarf": 2,
            "forg": 2,
            "human": 2,
        }
    )

    village_race_distribution: dict[str, int] = field(
        default_factory=lambda: {
            "elf": 6,
            "dwarf": 5,
            "forg": 4,
            "human": 3,
        }
    )

    same_race_hub_bonus: float = 0.28
    other_race_hub_penalty: float = 0.10

    # =========================
    # Дороги
    # =========================

    connect_villages_to_nearest: bool = True

    city_road_connection_count: int = 3
    town_road_connection_count: int = 2
    village_road_connection_count: int = 1

    cross_race_major_connections: int = 1

    road_max_search_multiplier: int = 12

    road_mountain_cost_multiplier: float = 2.5
    road_river_crossing_cost: float = 1.4
    road_same_river_bonus: float = 0.75

    # =========================
    # Опасность
    # =========================

    danger_source_count: int = 18
    monster_lair_count: int = 6
    beast_pack_count: int = 10
    bandit_camp_count: int = 2

    natural_danger_weight: float = 0.28
    danger_distance_from_city_weight: float = 0.55
    danger_source_strength_weight: float = 0.75

    # =========================
    # Экономика
    # =========================

    trade_partner_min_count: int = 2
    trade_partner_max_count: int = 5

    trade_route_min_value: float = 0.12

    terrain_trade_cost_weight: float = 1.0
    height_trade_penalty_weight: float = 2.0
    danger_trade_penalty_weight: float = 4.0
    border_trade_penalty: float = 0.4

    road_trade_bonus: float = 0.55
    river_forg_trade_bonus: float = 0.35
    alliance_trade_bonus: float = 0.25

    base_price_food: float = 10.0
    base_price_wood_goods: float = 18.0
    base_price_metal: float = 35.0
    base_price_tools: float = 45.0
    base_price_weapons: float = 80.0
    base_price_armor: float = 95.0
    base_price_potions: float = 60.0
    base_price_poisons: float = 70.0
    base_price_medicine: float = 65.0
    base_price_luxury: float = 120.0
    base_price_mechanisms: float = 140.0
    base_price_magic_artifacts: float = 220.0

    # =========================
    # Сиды подсистем
    # =========================

    elevation_seed: Optional[int] = None
    elevation_detail_seed: Optional[int] = None
    ridge_seed: Optional[int] = None
    temperature_seed: Optional[int] = None
    moisture_seed: Optional[int] = None
    river_seed: Optional[int] = None

    def apply_era_preset(self, era: EraType | str) -> None:
        era = normalize_era(era)
        self.era = era

        if era == EraType.PRIMITIVE:
            self.apply_primitive_preset()

        elif era == EraType.ANTIQUITY:
            self.apply_antiquity_preset()

        elif era == EraType.MEDIEVAL:
            self.apply_medieval_preset()

        else:
            raise ValueError(f"Unknown era: {era}")

    def apply_primitive_preset(self) -> None:
        """
        Первобытный мир:
        - приоритет: forg -> elf -> dwarf -> human;
        - меньше крупных поселений;
        - больше деревень и малых центров;
        - дорог меньше и они слабее.
        """
        self.village_count = 22
        self.town_count = 5
        self.city_count = 1
        self.metropolis_count = 0

        self.race_priority = (
            "forg",
            "elf",
            "dwarf",
            "human",
        )

        self.capital_race = "forg"

        self.metropolis_races = ()

        self.city_races = (
            "forg",
        )

        self.town_race_distribution = {
            "forg": 2,
            "elf": 1,
            "dwarf": 1,
            "human": 1,
        }

        self.village_race_distribution = {
            "forg": 8,
            "elf": 6,
            "dwarf": 5,
            "human": 3,
        }

        self.city_road_connection_count = 1
        self.town_road_connection_count = 1
        self.village_road_connection_count = 1
        self.cross_race_major_connections = 0

        self.same_race_hub_bonus = 0.36
        self.other_race_hub_penalty = 0.08

    def apply_antiquity_preset(self) -> None:
        """
        Античность:
        - приоритет: elf -> dwarf -> forg -> human;
        - базовое количество поселений:
          18 деревень, 8 town, 3 city, 1 metropolis/capital.
        """
        self.village_count = 18
        self.town_count = 8
        self.city_count = 3
        self.metropolis_count = 1

        self.race_priority = (
            "elf",
            "dwarf",
            "forg",
            "human",
        )

        self.capital_race = "elf"

        self.metropolis_races = (
            "elf",
        )

        self.city_races = (
            "elf",
            "dwarf",
            "forg",
        )

        self.town_race_distribution = {
            "elf": 2,
            "dwarf": 2,
            "forg": 2,
            "human": 2,
        }

        self.village_race_distribution = {
            "elf": 6,
            "dwarf": 5,
            "forg": 4,
            "human": 3,
        }

        self.city_road_connection_count = 3
        self.town_road_connection_count = 2
        self.village_road_connection_count = 1
        self.cross_race_major_connections = 1

        self.same_race_hub_bonus = 0.28
        self.other_race_hub_penalty = 0.10

    def apply_medieval_preset(self) -> None:
        """
        Средневековье:
        - приоритет: dwarf -> human -> elf -> forg;
        - больше крупных поселений;
        - forg уходят в менее доминирующее положение.
        """
        self.village_count = 16
        self.town_count = 10
        self.city_count = 5
        self.metropolis_count = 2

        self.race_priority = (
            "dwarf",
            "human",
            "elf",
            "forg",
        )

        self.capital_race = "dwarf"

        self.metropolis_races = (
            "dwarf",
            "human",
        )

        self.city_races = (
            "dwarf",
            "human",
            "dwarf",
            "human",
            "elf",
        )

        self.town_race_distribution = {
            "dwarf": 3,
            "human": 3,
            "elf": 3,
            "forg": 1,
        }

        self.village_race_distribution = {
            "dwarf": 5,
            "human": 5,
            "elf": 4,
            "forg": 2,
        }

        self.city_road_connection_count = 4
        self.town_road_connection_count = 2
        self.village_road_connection_count = 1
        self.cross_race_major_connections = 2

        self.same_race_hub_bonus = 0.24
        self.other_race_hub_penalty = 0.12


def create_settings_for_era(
    era: EraType | str = EraType.ANTIQUITY,
    **overrides,
) -> WorldGenSettings:
    settings = WorldGenSettings()
    settings.apply_era_preset(era)

    for key, value in overrides.items():
        if not hasattr(settings, key):
            raise AttributeError(f"WorldGenSettings has no field '{key}'")

        setattr(settings, key, value)

    return settings