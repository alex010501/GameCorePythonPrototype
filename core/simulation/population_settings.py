from dataclasses import dataclass, field

from core.enums import RaceType, Estate, MagicElement, SettlementType, EraType


RACE_LIFESPANS = {
    RaceType.ELF: 240,
    RaceType.DWARF: 120,
    RaceType.HUMAN: 60,
    RaceType.FORG: 40,
}


RACE_MAGIC_ELEMENT = {
    RaceType.ELF: MagicElement.AIR,
    RaceType.DWARF: MagicElement.EARTH,
    RaceType.HUMAN: MagicElement.FIRE,
    RaceType.FORG: MagicElement.WATER,
}


ESTATE_ORDER = {
    Estate.SLAVE: 0,
    Estate.PEASANT: 1,
    Estate.ARTISAN: 2,
    Estate.MERCHANT: 3,
    Estate.PRIEST: 4,
    Estate.WARRIOR: 5,
    Estate.NOBLE: 6,
    Estate.KING: 7,
}


@dataclass
class PopulationSettings:
    # Смертность за шаг 10 лет
    random_death_chance: float = 0.025
    max_old_age_death_chance: float = 0.75

    # Опасность около поселения: danger 0..1
    danger_death_multiplier: float = 0.08

    # Военная смертность задаётся отдельно по поселениям
    war_death_multiplier: float = 0.15

    # Рождаемость.
    # Чем меньше срок жизни, тем выше прирост.
    base_birth_rate_per_10_years: float = 0.32

    # На сколько возрастает возраст за шаг
    simulation_step_years: int = 10

    # Вероятность магии по расам
    magic_chance_by_race: dict[RaceType, float] = field(
        default_factory=lambda: {
            RaceType.ELF: 0.10,
            RaceType.DWARF: 0.06,
            RaceType.HUMAN: 0.05,
            RaceType.FORG: 0.08,
        }
    )

    # Доля рабов у доминантной расы по эпохе
    slave_share_by_era: dict[EraType, float] = field(
        default_factory=lambda: {
            EraType.PRIMITIVE: 0.04,
            EraType.ANTIQUITY: 0.12,
            EraType.MEDIEVAL: 0.08,
        }
    )

    # Распределение сословий по типу поселения
    estate_distribution_by_settlement_type: dict[SettlementType, dict[Estate, float]] = field(
        default_factory=lambda: {
            SettlementType.VILLAGE: {
                Estate.PEASANT: 0.72,
                Estate.ARTISAN: 0.08,
                Estate.MERCHANT: 0.04,
                Estate.PRIEST: 0.03,
                Estate.WARRIOR: 0.10,
                Estate.NOBLE: 0.03,
            },
            SettlementType.TOWN: {
                Estate.PEASANT: 0.52,
                Estate.ARTISAN: 0.15,
                Estate.MERCHANT: 0.11,
                Estate.PRIEST: 0.05,
                Estate.WARRIOR: 0.12,
                Estate.NOBLE: 0.05,
            },
            SettlementType.CITY: {
                Estate.PEASANT: 0.38,
                Estate.ARTISAN: 0.18,
                Estate.MERCHANT: 0.16,
                Estate.PRIEST: 0.08,
                Estate.WARRIOR: 0.13,
                Estate.NOBLE: 0.07,
            },
            SettlementType.METROPOLIS: {
                Estate.PEASANT: 0.30,
                Estate.ARTISAN: 0.18,
                Estate.MERCHANT: 0.18,
                Estate.PRIEST: 0.10,
                Estate.WARRIOR: 0.14,
                Estate.NOBLE: 0.09,
                Estate.KING: 0.01,
            },
            SettlementType.CAPITAL: {
                Estate.PEASANT: 0.28,
                Estate.ARTISAN: 0.18,
                Estate.MERCHANT: 0.18,
                Estate.PRIEST: 0.10,
                Estate.WARRIOR: 0.14,
                Estate.NOBLE: 0.10,
                Estate.KING: 0.02,
            },
        }
    )