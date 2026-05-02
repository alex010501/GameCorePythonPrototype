from dataclasses import dataclass
from typing import Optional

from core.enums import RaceType, Gender, Estate, MagicElement


@dataclass
class PopulationGroup:
    id: int
    settlement_id: int

    race: RaceType
    gender: Gender
    age: int

    lifespan: int
    estate: Estate

    count: int

    magic_element: MagicElement = MagicElement.NONE
    can_use_magic: bool = False

    father_group_id: Optional[int] = None
    mother_group_id: Optional[int] = None

    def is_alive(self) -> bool:
        return self.count > 0

    def is_adult(self) -> bool:
        return self.age >= 10

    def is_reproductive_age(self) -> bool:
        return self.age >= 10 and self.age <= int(self.lifespan * 0.65)