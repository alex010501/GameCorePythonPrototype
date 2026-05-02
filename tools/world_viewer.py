import argparse
import json
import math
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
from matplotlib.patches import Patch, Polygon
from matplotlib.widgets import RadioButtons, CheckButtons


VISUALIZATION_MODES = [
    "terrain",
    "biome",
    "elevation",
    "temperature",
    "moisture",
]


TERRAIN_COLORS = {
    "ocean": "#1e3a8a",
    "shallow_water": "#38bdf8",

    "plains": "#84cc16",
    "hills": "#a3a3a3",
    "mountains": "#525252",

    "forest": "#15803d",
    "desert": "#facc15",
    "swamp": "#166534",
    "water": "#3b82f6",
}


BIOME_COLORS = {
    "ocean": "#1e3a8a",
    "coastal": "#38bdf8",

    "tundra": "#e5e7eb",
    "boreal_forest": "#14532d",
    "cold_steppe": "#a3a3a3",

    "temperate_grassland": "#84cc16",
    "temperate_forest": "#15803d",
    "steppe": "#d9f99d",

    "desert": "#facc15",
    "savanna": "#ca8a04",
    "tropical_forest": "#166534",

    "wetland": "#0f766e",

    "highland": "#78716c",
    "alpine": "#f8fafc",
}


RACE_COLORS = {
    "elf": "#22c55e",
    "dwarf": "#a16207",
    "forg": "#06b6d4",
    "human": "#ef4444",

    # для совместимости со старыми json, если где-то осталось waterfolk
    "waterfolk": "#06b6d4",
}


SETTLEMENT_MARKERS = {
    "village": "o",
    "town": "s",
    "city": "D",
    "metropolis": "P",
    "capital": "*",
}


SETTLEMENT_SIZES = {
    "village": 34,
    "town": 58,
    "city": 84,
    "metropolis": 120,
    "capital": 170,
}


ROAD_WIDTHS = {
    1: 1.0,
    2: 1.8,
    3: 2.6,
    4: 3.4,
}


DISPLAY_NAMES = {
    "ocean": "Ocean",
    "shallow_water": "Shallow water",

    "plains": "Plains",
    "hills": "Hills",
    "mountains": "Mountains",
    "forest": "Forest",
    "desert": "Desert",
    "swamp": "Swamp",
    "water": "Water",

    "coastal": "Coastal",
    "tundra": "Tundra",
    "boreal_forest": "Boreal forest",
    "cold_steppe": "Cold steppe",

    "temperate_grassland": "Temperate grassland",
    "temperate_forest": "Temperate forest",
    "steppe": "Steppe",

    "savanna": "Savanna",
    "tropical_forest": "Tropical forest",
    "wetland": "Wetland",

    "highland": "Highland",
    "alpine": "Alpine",

    "elf": "Elves",
    "dwarf": "Dwarves",
    "forg": "Forg / Володазы",
    "waterfolk": "Waterfolk",
    "human": "Humans",

    "village": "Village",
    "town": "Town",
    "city": "City",
    "metropolis": "Metropolis",
    "capital": "Capital",
}


def load_world(filename: str) -> dict[str, Any]:
    path = Path(filename)

    if not path.exists():
        raise FileNotFoundError(f"World file not found: {filename}")

    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    if "cells" not in data:
        raise ValueError("Invalid world JSON: missing 'cells' field")

    return data


def validate_cube_coordinates(data: dict[str, Any]) -> None:
    for cell in data["cells"]:
        q = int(cell["q"])
        r = int(cell["r"])
        s = int(cell["s"])

        if q + r + s != 0:
            raise ValueError(
                f"Invalid cube coordinate: ({q}, {r}, {s}), "
                f"q + r + s must be 0"
            )


def hex_to_pixel(q: int, r: int, size: float = 1.0) -> tuple[float, float]:
    x = size * math.sqrt(3.0) * (q + r / 2.0)
    y = size * 1.5 * r
    return x, y


def hex_corners(x: float, y: float, radius: float) -> list[tuple[float, float]]:
    corners = []

    for i in range(6):
        angle_deg = 30 + 60 * i
        angle_rad = math.radians(angle_deg)

        px = x + radius * math.cos(angle_rad)
        py = y + radius * math.sin(angle_rad)

        corners.append((px, py))

    return corners


def value_to_grayscale(value: float) -> str:
    value = max(0.0, min(1.0, float(value)))
    c = int(value * 255)
    return f"#{c:02x}{c:02x}{c:02x}"


def value_to_blue_red(value: float) -> str:
    value = max(0.0, min(1.0, float(value)))

    r = int(255 * value)
    g = int(80 * (1.0 - abs(value - 0.5) * 2.0))
    b = int(255 * (1.0 - value))

    return f"#{r:02x}{g:02x}{b:02x}"


def value_to_blue_white(value: float) -> str:
    value = max(0.0, min(1.0, float(value)))

    r = int(230 * (1.0 - value))
    g = int(240 * (1.0 - value))
    b = 255

    return f"#{r:02x}{g:02x}{b:02x}"


def get_cell_color(cell: dict[str, Any], mode: str) -> str:
    if mode == "terrain":
        return TERRAIN_COLORS.get(cell.get("terrain"), "#ffffff")

    if mode == "biome":
        return BIOME_COLORS.get(cell.get("biome"), "#ffffff")

    if mode == "elevation":
        return value_to_grayscale(cell.get("elevation", 0.0))

    if mode == "temperature":
        return value_to_blue_red(cell.get("temperature", 0.0))

    if mode == "moisture":
        return value_to_blue_white(cell.get("moisture", 0.0))

    raise ValueError(f"Unknown visualization mode: {mode}")


class WorldViewer:
    def __init__(
        self,
        filename: str,
        initial_mode: str = "biome",
        size: float = 1.0,
        show_rivers: bool = True,
        show_roads: bool = True,
        show_settlements: bool = True,
        show_labels: bool = False,
        show_coords: bool = False,
    ):
        self.filename = filename
        self.data = load_world(filename)
        validate_cube_coordinates(self.data)

        self.mode = initial_mode
        self.size = size

        self.show_rivers = show_rivers
        self.show_roads = show_roads
        self.show_settlements = show_settlements
        self.show_labels = show_labels
        self.show_coords = show_coords

        self.fig = None
        self.ax = None
        self.info_ax = None

        self.radio = None
        self.check = None

        self.positions: dict[tuple[int, int, int], tuple[float, float]] = {}
        self.cell_by_key: dict[tuple[int, int, int], dict[str, Any]] = {}
        self.settlement_by_id: dict[int, dict[str, Any]] = {}

        self.river_cells: set[tuple[int, int, int]] = set()
        self.river_paths: list[list[tuple[int, int, int]]] = []

        self.road_paths: list[dict[str, Any]] = []
        self.settlements: list[dict[str, Any]] = []

        self.selected_key: tuple[int, int, int] | None = None

        self.all_x: list[float] = []
        self.all_y: list[float] = []

        self.radius = self.data.get("radius", "?")
        self.seed = self.data.get("seed", "?")
        self.cell_count = self.data.get("cell_count", len(self.data["cells"]))

        self.prepare_cache()

    def prepare_cache(self) -> None:
        self.positions.clear()
        self.cell_by_key.clear()
        self.settlement_by_id.clear()
        self.river_cells.clear()
        self.river_paths.clear()
        self.road_paths.clear()
        self.settlements.clear()
        self.all_x.clear()
        self.all_y.clear()

        for cell in self.data["cells"]:
            q = int(cell["q"])
            r = int(cell["r"])
            s = int(cell["s"])

            key = (q, r, s)
            x, y = hex_to_pixel(q, r, size=self.size)

            self.positions[key] = (x, y)
            self.cell_by_key[key] = cell
            self.all_x.append(x)
            self.all_y.append(y)

            if cell.get("has_river", False):
                self.river_cells.add(key)

        for raw_path in self.data.get("river_paths", []):
            path = []

            for point in raw_path:
                q = int(point["q"])
                r = int(point["r"])
                s = int(point["s"])

                key = (q, r, s)

                if key in self.positions:
                    path.append(key)

            if path:
                self.river_paths.append(path)

        self.road_paths = list(self.data.get("road_paths", []))
        self.settlements = list(self.data.get("settlements", []))

        for settlement in self.settlements:
            self.settlement_by_id[int(settlement["id"])] = settlement

        print(f"Loaded cells: {len(self.data['cells'])}")
        print(f"River cells: {len(self.river_cells)}")
        print(f"River paths: {len(self.river_paths)}")
        print(f"River path lengths: {[len(path) for path in self.river_paths]}")
        print(f"Road paths: {len(self.road_paths)}")
        print(f"Settlements: {len(self.settlements)}")

    def show(self, save_path: str | None = None) -> None:
        self.fig = plt.figure(figsize=(15, 9))

        self.ax = self.fig.add_axes([0.04, 0.05, 0.68, 0.90])
        self.info_ax = self.fig.add_axes([0.76, 0.05, 0.22, 0.28])
        self.info_ax.axis("off")

        radio_ax = self.fig.add_axes([0.76, 0.70, 0.20, 0.22])
        self.radio = RadioButtons(
            radio_ax,
            VISUALIZATION_MODES,
            active=VISUALIZATION_MODES.index(self.mode),
        )
        self.radio.on_clicked(self.on_mode_changed)
        radio_ax.set_title("Mode", fontsize=10)

        check_ax = self.fig.add_axes([0.76, 0.47, 0.20, 0.18])
        self.check = CheckButtons(
            check_ax,
            ["Rivers", "Roads", "Settlements", "Labels"],
            [
                self.show_rivers,
                self.show_roads,
                self.show_settlements,
                self.show_labels,
            ],
        )
        self.check.on_clicked(self.on_check_clicked)
        check_ax.set_title("Layers", fontsize=10)

        self.fig.canvas.mpl_connect("button_press_event", self.on_click)

        self.draw()

        if save_path:
            plt.savefig(save_path, dpi=200, bbox_inches="tight")
            print(f"Saved image to: {save_path}")

        plt.show()

    def draw(self) -> None:
        self.ax.clear()
        self.info_ax.clear()
        self.info_ax.axis("off")

        self.draw_cells()

        if self.show_roads:
            self.draw_roads()

        if self.show_rivers:
            self.draw_rivers()

        if self.show_settlements:
            self.draw_settlements()

        if self.selected_key is not None:
            self.draw_selected_cell()
            self.draw_info_text(self.build_cell_info(self.selected_key))
        else:
            self.draw_info_text(self.build_world_info())

        self.setup_view()
        self.draw_legend()

        self.fig.canvas.draw_idle()

    def draw_cells(self) -> None:
        hex_radius = self.size * 0.95

        for cell in self.data["cells"]:
            q = int(cell["q"])
            r = int(cell["r"])
            s = int(cell["s"])

            key = (q, r, s)
            x, y = self.positions[key]

            color = get_cell_color(cell, self.mode)
            corners = hex_corners(x, y, radius=hex_radius)

            polygon = Polygon(
                corners,
                closed=True,
                facecolor=color,
                edgecolor="#111111",
                linewidth=0.35,
                zorder=1,
            )

            self.ax.add_patch(polygon)

            if self.show_coords:
                self.ax.text(
                    x,
                    y,
                    f"{q},{r}",
                    ha="center",
                    va="center",
                    fontsize=5,
                    color="#111111",
                    zorder=5,
                )

    def draw_rivers(self) -> None:
        if self.river_paths:
            for path in self.river_paths:
                points = [
                    self.positions[key]
                    for key in path
                    if key in self.positions
                ]

                if len(points) < 2:
                    continue

                xs = [p[0] for p in points]
                ys = [p[1] for p in points]

                self.ax.plot(
                    xs,
                    ys,
                    color="#2563eb",
                    linewidth=2.2,
                    solid_capstyle="round",
                    solid_joinstyle="round",
                    zorder=10,
                )

                self.ax.scatter(
                    xs,
                    ys,
                    s=14,
                    color="#1d4ed8",
                    edgecolors="#bfdbfe",
                    linewidths=0.4,
                    zorder=11,
                )

        else:
            # fallback для старых json без river_paths:
            # только точки, без соединения всех соседних river-клеток.
            if not self.river_cells:
                return

            xs = []
            ys = []

            for key in self.river_cells:
                x, y = self.positions[key]
                xs.append(x)
                ys.append(y)

            self.ax.scatter(
                xs,
                ys,
                s=20,
                color="#1d4ed8",
                edgecolors="#bfdbfe",
                linewidths=0.4,
                zorder=11,
            )

    def draw_roads(self) -> None:
        for road in self.road_paths:
            points = []

            for point in road.get("path", []):
                q = int(point["q"])
                r = int(point["r"])
                s = int(point["s"])

                key = (q, r, s)

                if key in self.positions:
                    points.append(self.positions[key])

            if len(points) < 2:
                continue

            xs = [p[0] for p in points]
            ys = [p[1] for p in points]

            level = int(road.get("level", 1))
            linewidth = ROAD_WIDTHS.get(level, 1.2)

            self.ax.plot(
                xs,
                ys,
                color="#78350f",
                linewidth=linewidth,
                alpha=0.85,
                solid_capstyle="round",
                solid_joinstyle="round",
                zorder=7,
            )

    def draw_settlements(self) -> None:
        for settlement in self.settlements:
            q = int(settlement["q"])
            r = int(settlement["r"])
            s = int(settlement["s"])

            key = (q, r, s)

            if key not in self.positions:
                continue

            x, y = self.positions[key]

            race = settlement.get("race", "human")
            settlement_type = settlement.get("type", "village")

            color = RACE_COLORS.get(race, "#ef4444")
            marker = SETTLEMENT_MARKERS.get(settlement_type, "o")
            size = SETTLEMENT_SIZES.get(settlement_type, 40)

            self.ax.scatter(
                [x],
                [y],
                s=size,
                marker=marker,
                color=color,
                edgecolors="#111111",
                linewidths=0.9,
                zorder=14,
            )

            if self.show_labels:
                self.ax.text(
                    x,
                    y + 0.35,
                    settlement.get("name", "?"),
                    ha="center",
                    va="bottom",
                    fontsize=6,
                    color="#111111",
                    zorder=15,
                )

    def draw_selected_cell(self) -> None:
        if self.selected_key not in self.positions:
            return

        x, y = self.positions[self.selected_key]
        corners = hex_corners(x, y, radius=self.size * 1.04)

        polygon = Polygon(
            corners,
            closed=True,
            facecolor="none",
            edgecolor="#facc15",
            linewidth=2.7,
            zorder=30,
        )

        self.ax.add_patch(polygon)

    def setup_view(self) -> None:
        padding = self.size * 3.0

        self.ax.set_xlim(min(self.all_x) - padding, max(self.all_x) + padding)
        self.ax.set_ylim(min(self.all_y) - padding, max(self.all_y) + padding)

        era = "?"
        settings = self.data.get("settings")

        if isinstance(settings, dict):
            era = settings.get("era", "?")

        self.ax.set_title(
            f"AgeForger world viewer | mode: {self.mode} | "
            f"era={era} | R={self.radius} | seed={self.seed} | cells={self.cell_count}"
        )

        self.ax.set_aspect("equal", adjustable="box")
        self.ax.axis("off")

    def draw_legend(self) -> None:
        handles = []

        if self.mode == "terrain":
            used = sorted({cell.get("terrain") for cell in self.data["cells"]})

            for key in used:
                if key in TERRAIN_COLORS:
                    handles.append(
                        Patch(
                            facecolor=TERRAIN_COLORS[key],
                            edgecolor="black",
                            label=DISPLAY_NAMES.get(key, key),
                        )
                    )

        elif self.mode == "biome":
            used = sorted({cell.get("biome") for cell in self.data["cells"]})

            for key in used:
                if key in BIOME_COLORS:
                    handles.append(
                        Patch(
                            facecolor=BIOME_COLORS[key],
                            edgecolor="black",
                            label=DISPLAY_NAMES.get(key, key),
                        )
                    )

        if self.show_roads and self.road_paths:
            handles.append(
                Patch(
                    facecolor="#78350f",
                    edgecolor="#78350f",
                    label="Road",
                )
            )

        if self.show_rivers and (self.river_paths or self.river_cells):
            handles.append(
                Patch(
                    facecolor="#2563eb",
                    edgecolor="#bfdbfe",
                    label="River",
                )
            )

        if self.show_settlements and self.settlements:
            used_races = sorted({
                settlement.get("race", "human")
                for settlement in self.settlements
            })

            for race in used_races:
                color = RACE_COLORS.get(race, "#ef4444")

                handles.append(
                    Patch(
                        facecolor=color,
                        edgecolor="black",
                        label=DISPLAY_NAMES.get(race, race),
                    )
                )

        if handles:
            self.ax.legend(
                handles=handles,
                loc="upper left",
                fontsize=8,
                framealpha=0.92,
            )

    def draw_info_text(self, text: str) -> None:
        self.info_ax.clear()
        self.info_ax.axis("off")

        self.info_ax.text(
            0.0,
            1.0,
            text,
            ha="left",
            va="top",
            fontsize=8,
            family="monospace",
            transform=self.info_ax.transAxes,
        )

    def build_world_info(self) -> str:
        race_summary: dict[str, int] = {}
        settlement_type_summary: dict[str, int] = {}

        for settlement in self.settlements:
            race = settlement.get("race", "unknown")
            settlement_type = settlement.get("type", "unknown")

            race_summary[race] = race_summary.get(race, 0) + 1
            settlement_type_summary[settlement_type] = (
                settlement_type_summary.get(settlement_type, 0) + 1
            )

        lines = []

        lines.append("WORLD")
        lines.append(f"file: {self.filename}")
        lines.append(f"radius: {self.radius}")
        lines.append(f"seed: {self.seed}")
        lines.append(f"cells: {self.cell_count}")
        lines.append(f"rivers: {len(self.river_paths)}")
        lines.append(f"roads: {len(self.road_paths)}")
        lines.append(f"settlements: {len(self.settlements)}")

        settings = self.data.get("settings")

        if isinstance(settings, dict):
            lines.append(f"era: {settings.get('era', '?')}")

        lines.append("")
        lines.append("RACES")

        if race_summary:
            for race, count in sorted(race_summary.items()):
                lines.append(f"{race}: {count}")
        else:
            lines.append("none")

        lines.append("")
        lines.append("SETTLEMENT TYPES")

        if settlement_type_summary:
            for settlement_type, count in sorted(settlement_type_summary.items()):
                lines.append(f"{settlement_type}: {count}")
        else:
            lines.append("none")

        lines.append("")
        lines.append("Click on a cell to inspect it.")

        return "\n".join(lines)

    def build_cell_info(self, key: tuple[int, int, int]) -> str:
        cell = self.cell_by_key.get(key)

        if cell is None:
            return "No cell selected."

        lines = []

        lines.append("CELL")
        lines.append(f"coord: q={key[0]}, r={key[1]}, s={key[2]}")
        lines.append(f"terrain: {cell.get('terrain')}")
        lines.append(f"biome: {cell.get('biome')}")
        lines.append(f"elevation: {cell.get('elevation', 0.0):.3f}")
        lines.append(f"temperature: {cell.get('temperature', 0.0):.3f}")
        lines.append(f"moisture: {cell.get('moisture', 0.0):.3f}")
        lines.append(f"movement_cost: {cell.get('movement_cost', 0.0):.3f}")
        lines.append(f"has_river: {cell.get('has_river')}")
        lines.append(f"river_level: {cell.get('river_level')}")
        lines.append(f"road_level: {cell.get('road_level')}")

        settlement_id = cell.get("settlement_id")

        if settlement_id is not None:
            settlement = self.settlement_by_id.get(int(settlement_id))

            if settlement is not None:
                lines.append("")
                lines.append("SETTLEMENT")
                lines.append(f"id: {settlement.get('id')}")
                lines.append(f"name: {settlement.get('name')}")
                lines.append(f"type: {settlement.get('type')}")
                lines.append(f"race: {settlement.get('race')}")
                lines.append(f"population: {settlement.get('population')}")
                lines.append(f"food: {settlement.get('food_score', 0.0):.3f}")
                lines.append(f"industry: {settlement.get('industry_score', 0.0):.3f}")
                lines.append(f"trade: {settlement.get('trade_score', 0.0):.3f}")
                lines.append(f"strategic: {settlement.get('strategic_score', 0.0):.3f}")
                lines.append(f"is_capital: {settlement.get('is_capital')}")

        road_count = self.count_roads_through_cell(key)

        if road_count > 0:
            lines.append("")
            lines.append("ROADS")
            lines.append(f"roads through cell: {road_count}")

        river_count = self.count_rivers_through_cell(key)

        if river_count > 0:
            lines.append("")
            lines.append("RIVERS")
            lines.append(f"rivers through cell: {river_count}")

        return "\n".join(lines)

    def count_roads_through_cell(self, key: tuple[int, int, int]) -> int:
        count = 0

        for road in self.road_paths:
            for point in road.get("path", []):
                point_key = (
                    int(point["q"]),
                    int(point["r"]),
                    int(point["s"]),
                )

                if point_key == key:
                    count += 1
                    break

        return count

    def count_rivers_through_cell(self, key: tuple[int, int, int]) -> int:
        count = 0

        for river_path in self.river_paths:
            if key in river_path:
                count += 1

        return count

    def on_mode_changed(self, label: str) -> None:
        self.mode = label
        self.draw()

    def on_check_clicked(self, label: str) -> None:
        if label == "Rivers":
            self.show_rivers = not self.show_rivers

        elif label == "Roads":
            self.show_roads = not self.show_roads

        elif label == "Settlements":
            self.show_settlements = not self.show_settlements

        elif label == "Labels":
            self.show_labels = not self.show_labels

        self.draw()

    def on_click(self, event) -> None:
        if event.inaxes != self.ax:
            return

        if event.xdata is None or event.ydata is None:
            return

        nearest_key = None
        nearest_distance = float("inf")

        for key, (x, y) in self.positions.items():
            dx = event.xdata - x
            dy = event.ydata - y
            distance = math.sqrt(dx * dx + dy * dy)

            if distance < nearest_distance:
                nearest_distance = distance
                nearest_key = key

        if nearest_key is None:
            return

        if nearest_distance > self.size * 1.15:
            return

        self.selected_key = nearest_key
        self.draw()


def draw_world(
    filename: str,
    mode: str = "biome",
    size: float = 1.0,
    show_rivers: bool = True,
    show_roads: bool = True,
    show_settlements: bool = True,
    show_labels: bool = False,
    show_coords: bool = False,
    save_path: str | None = None,
) -> None:
    viewer = WorldViewer(
        filename=filename,
        initial_mode=mode,
        size=size,
        show_rivers=show_rivers,
        show_roads=show_roads,
        show_settlements=show_settlements,
        show_labels=show_labels,
        show_coords=show_coords,
    )

    viewer.show(save_path=save_path)


def main() -> None:
    parser = argparse.ArgumentParser(description="AgeForger world map viewer")

    parser.add_argument(
        "--file",
        default="world.json",
        help="Path to generated world JSON file",
    )

    parser.add_argument(
        "--mode",
        default="biome",
        choices=VISUALIZATION_MODES,
        help="Initial visualization mode",
    )

    parser.add_argument(
        "--size",
        type=float,
        default=1.0,
        help="Hex size",
    )

    parser.add_argument(
        "--no-rivers",
        action="store_true",
        help="Hide rivers on startup",
    )

    parser.add_argument(
        "--no-roads",
        action="store_true",
        help="Hide roads on startup",
    )

    parser.add_argument(
        "--no-settlements",
        action="store_true",
        help="Hide settlements on startup",
    )

    parser.add_argument(
        "--labels",
        action="store_true",
        help="Show settlement labels on startup",
    )

    parser.add_argument(
        "--coords",
        action="store_true",
        help="Show q,r coordinates on cells",
    )

    parser.add_argument(
        "--save",
        default=None,
        help="Optional path to save image, for example world.png",
    )

    args = parser.parse_args()

    draw_world(
        filename=args.file,
        mode=args.mode,
        size=args.size,
        show_rivers=not args.no_rivers,
        show_roads=not args.no_roads,
        show_settlements=not args.no_settlements,
        show_labels=args.labels,
        show_coords=args.coords,
        save_path=args.save,
    )


if __name__ == "__main__":
    main()