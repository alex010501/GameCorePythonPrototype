from dataclasses import dataclass, field
from typing import Dict, List, Optional

from core.hex import HexCoord
from core.cell import HexCell


@dataclass
class HexMap:
    radius: int
    cells: Dict[HexCoord, HexCell] = field(default_factory=dict)

    def generate_empty(self) -> None:
        self.cells.clear()

        for q in range(-self.radius, self.radius + 1):
            r_min = max(-self.radius, -q - self.radius)
            r_max = min(self.radius, -q + self.radius)

            for r in range(r_min, r_max + 1):
                s = -q - r
                coord = HexCoord(q, r, s)
                self.cells[coord] = HexCell(coord=coord)

    def get_cell(self, coord: HexCoord) -> Optional[HexCell]:
        return self.cells.get(coord)

    def get_neighbors(self, coord: HexCoord) -> List[HexCell]:
        result = []

        for neighbor_coord in coord.neighbors():
            cell = self.get_cell(neighbor_coord)

            if cell is not None:
                result.append(cell)

        return result

    def cell_count(self) -> int:
        return len(self.cells)

    def expected_cell_count(self) -> int:
        return 1 + 3 * self.radius * (self.radius + 1)