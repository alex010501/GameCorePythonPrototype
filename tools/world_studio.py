import math
import random
from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSlider,
    QSpinBox,
    QSplitter,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.backends.backend_qtagg import NavigationToolbar2QT as NavigationToolbar
from matplotlib.figure import Figure
from matplotlib.patches import Patch, Polygon

from core.map import HexMap
from core.world import World
from core.generator import WorldGenerator
from core.enums import EraType
from core.generator_settings import create_settings_for_era

from data_io.world_json import save_world_to_json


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
    "town": 56,
    "city": 80,
    "metropolis": 110,
    "capital": 150,
}


DISPLAY_NAMES = {
    "ocean": "Ocean",
    "shallow_water": "Shallow water",

    "plains": "Plains",
    "hills": "Hills",
    "mountains": "Mountains",

    "coastal": "Coastal",
    "tundra": "Tundra",
    "boreal_forest": "Boreal forest",
    "cold_steppe": "Cold steppe",
    "temperate_grassland": "Temperate grassland",
    "temperate_forest": "Temperate forest",
    "steppe": "Steppe",
    "desert": "Desert",
    "savanna": "Savanna",
    "tropical_forest": "Tropical forest",
    "wetland": "Wetland",
    "highland": "Highland",
    "alpine": "Alpine",

    "elf": "Elves",
    "dwarf": "Dwarves",
    "forg": "Forg / Володазы",
    "human": "Humans",
}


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

    return "#ffffff"


def world_to_dict(world: World, settings: Any | None = None) -> dict[str, Any]:
    data = {
        "seed": world.seed,
        "radius": world.hex_map.radius,
        "cell_count": world.hex_map.cell_count(),

        "river_paths": [
            [
                {"q": q, "r": r, "s": s}
                for q, r, s in river_path
            ]
            for river_path in world.river_paths
        ],

        "settlements": [
            {
                "id": settlement.id,
                "name": settlement.name,
                "type": settlement.type.value,
                "race": settlement.race.value,
                "q": settlement.coord.q,
                "r": settlement.coord.r,
                "s": settlement.coord.s,
                "population": settlement.population,
                "food_score": settlement.food_score,
                "industry_score": settlement.industry_score,
                "trade_score": settlement.trade_score,
                "strategic_score": settlement.strategic_score,
                "is_capital": settlement.is_capital,
            }
            for settlement in world.settlements
        ],

        "road_paths": [
            {
                "from_settlement_id": road.from_settlement_id,
                "to_settlement_id": road.to_settlement_id,
                "level": road.level,
                "path": [
                    {
                        "q": coord.q,
                        "r": coord.r,
                        "s": coord.s,
                    }
                    for coord in road.path
                ],
            }
            for road in world.road_paths
        ],

        "cells": [],
    }

    for cell in world.hex_map.cells.values():
        data["cells"].append({
            "q": cell.coord.q,
            "r": cell.coord.r,
            "s": cell.coord.s,

            "terrain": cell.terrain.value,
            "biome": cell.biome.value,

            "elevation": cell.elevation,
            "moisture": cell.moisture,
            "temperature": cell.temperature,

            "movement_cost": cell.movement_cost,

            "has_river": cell.has_river,
            "river_level": cell.river_level,

            "settlement_id": cell.settlement_id,
            "road_level": cell.road_level,
        })

    return data


class SliderSpinBox(QWidget):
    def __init__(
        self,
        minimum: float,
        maximum: float,
        value: float,
        step: float = 0.01,
        decimals: int = 3,
        parent=None,
    ):
        super().__init__(parent)

        self.minimum = minimum
        self.maximum = maximum
        self.step = step

        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setMinimum(0)
        self.slider.setMaximum(self.value_to_slider(maximum))

        self.spin = QDoubleSpinBox()
        self.spin.setDecimals(decimals)
        self.spin.setMinimum(minimum)
        self.spin.setMaximum(maximum)
        self.spin.setSingleStep(step)
        self.spin.setValue(value)

        self.slider.setValue(self.value_to_slider(value))

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.slider, 1)
        layout.addWidget(self.spin)

        self.slider.valueChanged.connect(self.on_slider_changed)
        self.spin.valueChanged.connect(self.on_spin_changed)

    def value_to_slider(self, value: float) -> int:
        return int(round((value - self.minimum) / self.step))

    def slider_to_value(self, slider_value: int) -> float:
        return self.minimum + slider_value * self.step

    def on_slider_changed(self, slider_value: int) -> None:
        value = self.slider_to_value(slider_value)

        if abs(self.spin.value() - value) > 1e-9:
            self.spin.blockSignals(True)
            self.spin.setValue(value)
            self.spin.blockSignals(False)

    def on_spin_changed(self, value: float) -> None:
        slider_value = self.value_to_slider(value)

        if self.slider.value() != slider_value:
            self.slider.blockSignals(True)
            self.slider.setValue(slider_value)
            self.slider.blockSignals(False)

    def value(self) -> float:
        return self.spin.value()

    def setValue(self, value: float) -> None:
        self.spin.setValue(value)
        self.slider.setValue(self.value_to_slider(value))


class WorldMapCanvas(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)

        self.figure = Figure(figsize=(8, 8))
        self.canvas = FigureCanvas(self.figure)
        self.toolbar = NavigationToolbar(self.canvas, self)

        self.ax = self.figure.add_subplot(111)

        self.data: dict[str, Any] | None = None
        self.mode = "biome"

        self.show_rivers = True
        self.show_roads = True
        self.show_settlements = True
        self.show_labels = False

        self.size = 1.0
        self.positions: dict[tuple[int, int, int], tuple[float, float]] = {}
        self.cell_by_key: dict[tuple[int, int, int], dict[str, Any]] = {}
        self.settlement_by_id: dict[int, dict[str, Any]] = {}

        self.selected_key: tuple[int, int, int] | None = None

        self.info_callback = None

        layout = QVBoxLayout(self)
        layout.addWidget(self.toolbar)
        layout.addWidget(self.canvas)

        self.canvas.mpl_connect("button_press_event", self.on_click)

    def set_info_callback(self, callback) -> None:
        self.info_callback = callback

    def set_data(self, data: dict[str, Any]) -> None:
        self.data = data
        self.prepare_cache()
        self.draw()

    def set_mode(self, mode: str) -> None:
        self.mode = mode
        self.draw()

    def set_show_rivers(self, value: bool) -> None:
        self.show_rivers = value
        self.draw()

    def set_show_roads(self, value: bool) -> None:
        self.show_roads = value
        self.draw()

    def set_show_settlements(self, value: bool) -> None:
        self.show_settlements = value
        self.draw()

    def set_show_labels(self, value: bool) -> None:
        self.show_labels = value
        self.draw()

    def prepare_cache(self) -> None:
        self.positions.clear()
        self.cell_by_key.clear()
        self.settlement_by_id.clear()

        if self.data is None:
            return

        for cell in self.data["cells"]:
            q = int(cell["q"])
            r = int(cell["r"])
            s = int(cell["s"])

            key = (q, r, s)
            self.positions[key] = hex_to_pixel(q, r, size=self.size)
            self.cell_by_key[key] = cell

        for settlement in self.data.get("settlements", []):
            self.settlement_by_id[int(settlement["id"])] = settlement

    def draw(self) -> None:
        self.figure.clear()
        self.ax = self.figure.add_subplot(111)

        if self.data is None:
            self.ax.set_title("No world generated")
            self.ax.axis("off")
            self.canvas.draw_idle()
            return

        self.draw_cells()

        if self.show_roads:
            self.draw_roads()

        if self.show_rivers:
            self.draw_rivers()

        if self.show_settlements:
            self.draw_settlements()

        if self.selected_key is not None:
            self.draw_selected_cell()

        self.setup_view()
        self.draw_legend()

        self.canvas.draw_idle()

    def draw_cells(self) -> None:
        hex_radius = self.size * 0.95

        for cell in self.data["cells"]:
            q = int(cell["q"])
            r = int(cell["r"])
            s = int(cell["s"])

            x, y = self.positions[(q, r, s)]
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

    def draw_roads(self) -> None:
        for road in self.data.get("road_paths", []):
            points = []

            for point in road["path"]:
                key = (int(point["q"]), int(point["r"]), int(point["s"]))

                if key in self.positions:
                    points.append(self.positions[key])

            if len(points) < 2:
                continue

            xs = [p[0] for p in points]
            ys = [p[1] for p in points]

            level = int(road.get("level", 1))

            linewidth = {
                1: 1.0,
                2: 1.8,
                3: 2.6,
                4: 3.2,
            }.get(level, 1.2)

            self.ax.plot(
                xs,
                ys,
                color="#78350f",
                linewidth=linewidth,
                alpha=0.85,
                solid_capstyle="round",
                solid_joinstyle="round",
                zorder=6,
            )

    def draw_rivers(self) -> None:
        for river_path in self.data.get("river_paths", []):
            points = []

            for point in river_path:
                key = (int(point["q"]), int(point["r"]), int(point["s"]))

                if key in self.positions:
                    points.append(self.positions[key])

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
                zorder=9,
            )

            self.ax.scatter(
                xs,
                ys,
                s=14,
                color="#1d4ed8",
                edgecolors="#bfdbfe",
                linewidths=0.4,
                zorder=10,
            )

    def draw_settlements(self) -> None:
        for settlement in self.data.get("settlements", []):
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
                    settlement["name"],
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
        corners = hex_corners(x, y, radius=self.size * 1.02)

        polygon = Polygon(
            corners,
            closed=True,
            facecolor="none",
            edgecolor="#facc15",
            linewidth=2.5,
            zorder=20,
        )

        self.ax.add_patch(polygon)

    def setup_view(self) -> None:
        xs = [p[0] for p in self.positions.values()]
        ys = [p[1] for p in self.positions.values()]

        padding = self.size * 3.0

        self.ax.set_xlim(min(xs) - padding, max(xs) + padding)
        self.ax.set_ylim(min(ys) - padding, max(ys) + padding)

        radius = self.data.get("radius", "?")
        seed = self.data.get("seed", "?")
        cells = self.data.get("cell_count", len(self.data.get("cells", [])))

        self.ax.set_title(
            f"AgeForger world | mode: {self.mode} | R={radius} | seed={seed} | cells={cells}"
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

        if self.show_roads:
            handles.append(
                Patch(
                    facecolor="#78350f",
                    edgecolor="#78350f",
                    label="Road",
                )
            )

        if self.show_rivers:
            handles.append(
                Patch(
                    facecolor="#2563eb",
                    edgecolor="#bfdbfe",
                    label="River",
                )
            )

        if self.show_settlements:
            for race, color in RACE_COLORS.items():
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
                bbox_to_anchor=(1.02, 1.0),
                borderaxespad=0.0,
                fontsize=8,
            )

        self.figure.subplots_adjust(right=0.78)

    def on_click(self, event) -> None:
        if self.data is None:
            return

        if event.xdata is None or event.ydata is None:
            return

        nearest_key = None
        nearest_distance = float("inf")

        for key, (x, y) in self.positions.items():
            dx = event.xdata - x
            dy = event.ydata - y
            dist = math.sqrt(dx * dx + dy * dy)

            if dist < nearest_distance:
                nearest_distance = dist
                nearest_key = key

        if nearest_key is None:
            return

        if nearest_distance > self.size * 1.15:
            return

        self.selected_key = nearest_key

        if self.info_callback is not None:
            self.info_callback(self.build_cell_info(nearest_key))

        self.draw()

    def build_cell_info(self, key: tuple[int, int, int]) -> str:
        cell = self.cell_by_key.get(key)

        if cell is None:
            return "No cell selected."

        lines = []

        lines.append("CELL")
        lines.append(f"coord: q={key[0]}, r={key[1]}, s={key[2]}")
        lines.append(f"terrain: {cell.get('terrain')}")
        lines.append(f"biome: {cell.get('biome')}")
        lines.append(f"elevation: {cell.get('elevation', 0):.3f}")
        lines.append(f"temperature: {cell.get('temperature', 0):.3f}")
        lines.append(f"moisture: {cell.get('moisture', 0):.3f}")
        lines.append(f"movement_cost: {cell.get('movement_cost', 0):.3f}")
        lines.append(f"has_river: {cell.get('has_river')}")
        lines.append(f"river_level: {cell.get('river_level')}")
        lines.append(f"road_level: {cell.get('road_level')}")

        settlement_id = cell.get("settlement_id")

        if settlement_id is not None:
            settlement = self.settlement_by_id.get(int(settlement_id))

            if settlement is not None:
                lines.append("")
                lines.append("SETTLEMENT")
                lines.append(f"id: {settlement['id']}")
                lines.append(f"name: {settlement['name']}")
                lines.append(f"type: {settlement['type']}")
                lines.append(f"race: {settlement['race']}")
                lines.append(f"population: {settlement['population']}")
                lines.append(f"food: {settlement['food_score']:.3f}")
                lines.append(f"industry: {settlement['industry_score']:.3f}")
                lines.append(f"trade: {settlement['trade_score']:.3f}")
                lines.append(f"strategic: {settlement['strategic_score']:.3f}")
                lines.append(f"is_capital: {settlement['is_capital']}")

        return "\n".join(lines)


class WorldStudioWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("AgeForger World Studio")
        self.resize(1600, 950)

        self.current_world: World | None = None
        self.current_settings = None
        self.current_data: dict[str, Any] | None = None

        self.build_ui()
        self.apply_era_defaults()
        self.generate_world()

    def build_ui(self) -> None:
        root = QWidget()
        self.setCentralWidget(root)

        main_layout = QHBoxLayout(root)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        main_layout.addWidget(splitter)

        self.left_panel = self.build_left_panel()
        self.map_panel = self.build_map_panel()

        splitter.addWidget(self.left_panel)
        splitter.addWidget(self.map_panel)

        splitter.setSizes([420, 1180])

    def build_left_panel(self) -> QWidget:
        panel = QWidget()
        panel_layout = QVBoxLayout(panel)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)

        content = QWidget()
        self.controls_layout = QVBoxLayout(content)

        scroll.setWidget(content)

        panel_layout.addWidget(scroll)

        self.build_basic_group()
        self.build_landscape_group()
        self.build_river_group()
        self.build_settlement_group()
        self.build_output_group()

        self.generate_button = QPushButton("Сгенерировать мир")
        self.generate_button.clicked.connect(self.generate_world)
        panel_layout.addWidget(self.generate_button)

        self.random_seed_button = QPushButton("Случайный seed и генерация")
        self.random_seed_button.clicked.connect(self.random_seed_and_generate)
        panel_layout.addWidget(self.random_seed_button)

        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMinimumHeight(160)
        panel_layout.addWidget(self.log_text)

        return panel

    def build_basic_group(self) -> None:
        group = QGroupBox("Основные настройки")
        form = QFormLayout(group)

        self.era_combo = QComboBox()
        self.era_combo.addItem("Первобытный мир", EraType.PRIMITIVE.value)
        self.era_combo.addItem("Античность", EraType.ANTIQUITY.value)
        self.era_combo.addItem("Средневековье", EraType.MEDIEVAL.value)
        self.era_combo.setCurrentIndex(1)
        self.era_combo.currentIndexChanged.connect(self.apply_era_defaults)

        self.radius_spin = QSpinBox()
        self.radius_spin.setMinimum(6)
        self.radius_spin.setMaximum(40)
        self.radius_spin.setValue(16)

        self.seed_spin = QSpinBox()
        self.seed_spin.setMinimum(0)
        self.seed_spin.setMaximum(999_999_999)
        self.seed_spin.setValue(42)

        form.addRow("Эпоха", self.era_combo)
        form.addRow("Радиус карты", self.radius_spin)
        form.addRow("Seed", self.seed_spin)

        self.controls_layout.addWidget(group)

    def build_landscape_group(self) -> None:
        group = QGroupBox("Ландшафт и климат")
        form = QFormLayout(group)

        self.center_mountain_bias = SliderSpinBox(0.0, 0.6, 0.22, 0.01)
        self.edge_lowland_bias = SliderSpinBox(0.0, 0.4, 0.16, 0.01)

        self.macro_noise_weight = SliderSpinBox(0.0, 0.8, 0.42, 0.01)
        self.detail_noise_weight = SliderSpinBox(0.0, 0.5, 0.14, 0.01)
        self.ridge_noise_weight = SliderSpinBox(0.0, 0.5, 0.15, 0.01)

        self.hill_percentile = SliderSpinBox(0.45, 0.85, 0.70, 0.01)
        self.mountain_percentile = SliderSpinBox(0.75, 0.98, 0.91, 0.01)
        self.highland_percentile = SliderSpinBox(0.60, 0.95, 0.82, 0.01)
        self.alpine_percentile = SliderSpinBox(0.85, 0.995, 0.97, 0.005)

        self.global_temperature = SliderSpinBox(0.4, 1.4, 1.0, 0.01)
        self.global_moisture = SliderSpinBox(0.1, 1.0, 0.56, 0.01)

        self.mountain_chain_count = QSpinBox()
        self.mountain_chain_count.setMinimum(0)
        self.mountain_chain_count.setMaximum(12)
        self.mountain_chain_count.setValue(3)

        self.local_peak_count = QSpinBox()
        self.local_peak_count.setMinimum(0)
        self.local_peak_count.setMaximum(20)
        self.local_peak_count.setValue(6)

        self.valley_count = QSpinBox()
        self.valley_count.setMinimum(0)
        self.valley_count.setMaximum(20)
        self.valley_count.setValue(8)

        form.addRow("Смещение гор к центру", self.center_mountain_bias)
        form.addRow("Понижение краёв", self.edge_lowland_bias)
        form.addRow("Крупный шум высот", self.macro_noise_weight)
        form.addRow("Мелкий шум высот", self.detail_noise_weight)
        form.addRow("Горные гряды", self.ridge_noise_weight)

        form.addRow("Порог холмов", self.hill_percentile)
        form.addRow("Порог гор", self.mountain_percentile)
        form.addRow("Порог highland", self.highland_percentile)
        form.addRow("Порог alpine", self.alpine_percentile)

        form.addRow("Температура", self.global_temperature)
        form.addRow("Влажность", self.global_moisture)

        form.addRow("Горные цепи", self.mountain_chain_count)
        form.addRow("Пики", self.local_peak_count)
        form.addRow("Долины", self.valley_count)

        self.controls_layout.addWidget(group)

    def build_river_group(self) -> None:
        group = QGroupBox("Реки")
        form = QFormLayout(group)

        self.river_count = QSpinBox()
        self.river_count.setMinimum(0)
        self.river_count.setMaximum(40)
        self.river_count.setValue(10)

        self.river_min_length = QSpinBox()
        self.river_min_length.setMinimum(1)
        self.river_min_length.setMaximum(30)
        self.river_min_length.setValue(5)

        self.river_source_percentile = SliderSpinBox(0.3, 0.95, 0.68, 0.01)
        self.river_source_min_elevation = SliderSpinBox(0.1, 0.9, 0.48, 0.01)
        self.river_max_uphill_step = SliderSpinBox(0.0, 0.08, 0.020, 0.001, decimals=3)
        self.river_target_weight = SliderSpinBox(0.0, 4.0, 1.25, 0.05)
        self.river_randomness = SliderSpinBox(0.0, 0.15, 0.035, 0.005, decimals=3)

        form.addRow("Количество рек", self.river_count)
        form.addRow("Мин. длина реки", self.river_min_length)
        form.addRow("Высота источников", self.river_source_percentile)
        form.addRow("Мин. высота источника", self.river_source_min_elevation)
        form.addRow("Допустимый подъём", self.river_max_uphill_step)
        form.addRow("Тяга к устью", self.river_target_weight)
        form.addRow("Случайность русла", self.river_randomness)

        self.controls_layout.addWidget(group)

    def build_settlement_group(self) -> None:
        group = QGroupBox("Поселения")
        form = QFormLayout(group)

        self.village_count = QSpinBox()
        self.village_count.setMinimum(0)
        self.village_count.setMaximum(100)

        self.town_count = QSpinBox()
        self.town_count.setMinimum(0)
        self.town_count.setMaximum(50)

        self.city_count = QSpinBox()
        self.city_count.setMinimum(0)
        self.city_count.setMaximum(30)

        self.metropolis_count = QSpinBox()
        self.metropolis_count.setMinimum(0)
        self.metropolis_count.setMaximum(10)

        self.same_race_hub_bonus = SliderSpinBox(0.0, 0.8, 0.28, 0.01)
        self.other_race_hub_penalty = SliderSpinBox(0.0, 0.5, 0.10, 0.01)

        form.addRow("Деревни", self.village_count)
        form.addRow("Towns", self.town_count)
        form.addRow("Города", self.city_count)
        form.addRow("Мегаполисы", self.metropolis_count)
        form.addRow("Бонус своей расы", self.same_race_hub_bonus)
        form.addRow("Штраф чужой расы", self.other_race_hub_penalty)

        self.controls_layout.addWidget(group)

    def build_output_group(self) -> None:
        group = QGroupBox("Сохранение")
        form = QFormLayout(group)

        self.save_checkbox = QCheckBox("Сохранять JSON после генерации")
        self.save_checkbox.setChecked(True)

        self.output_path = QLineEdit("world.json")

        browse_button = QPushButton("...")
        browse_button.clicked.connect(self.browse_output)

        path_layout = QHBoxLayout()
        path_layout.addWidget(self.output_path)
        path_layout.addWidget(browse_button)

        form.addRow(self.save_checkbox)
        form.addRow("Файл", path_layout)

        self.controls_layout.addWidget(group)
        self.controls_layout.addStretch()

    def build_map_panel(self) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout(panel)

        top_bar = QHBoxLayout()

        self.mode_combo = QComboBox()
        for mode in VISUALIZATION_MODES:
            self.mode_combo.addItem(mode, mode)
        self.mode_combo.setCurrentText("biome")
        self.mode_combo.currentTextChanged.connect(self.on_mode_changed)

        self.rivers_checkbox = QCheckBox("Реки")
        self.rivers_checkbox.setChecked(True)
        self.rivers_checkbox.stateChanged.connect(
            lambda state: self.map_canvas.set_show_rivers(state == Qt.CheckState.Checked.value)
        )

        self.roads_checkbox = QCheckBox("Дороги")
        self.roads_checkbox.setChecked(True)
        self.roads_checkbox.stateChanged.connect(
            lambda state: self.map_canvas.set_show_roads(state == Qt.CheckState.Checked.value)
        )

        self.settlements_checkbox = QCheckBox("Поселения")
        self.settlements_checkbox.setChecked(True)
        self.settlements_checkbox.stateChanged.connect(
            lambda state: self.map_canvas.set_show_settlements(state == Qt.CheckState.Checked.value)
        )

        self.labels_checkbox = QCheckBox("Названия")
        self.labels_checkbox.setChecked(False)
        self.labels_checkbox.stateChanged.connect(
            lambda state: self.map_canvas.set_show_labels(state == Qt.CheckState.Checked.value)
        )

        top_bar.addWidget(QLabel("Режим:"))
        top_bar.addWidget(self.mode_combo)
        top_bar.addWidget(self.rivers_checkbox)
        top_bar.addWidget(self.roads_checkbox)
        top_bar.addWidget(self.settlements_checkbox)
        top_bar.addWidget(self.labels_checkbox)
        top_bar.addStretch()

        layout.addLayout(top_bar)

        center_layout = QHBoxLayout()

        self.map_canvas = WorldMapCanvas()
        self.map_canvas.set_info_callback(self.set_info_text)

        self.info_text = QTextEdit()
        self.info_text.setReadOnly(True)
        self.info_text.setMinimumWidth(260)
        self.info_text.setMaximumWidth(360)

        center_layout.addWidget(self.map_canvas, 1)
        center_layout.addWidget(self.info_text)

        layout.addLayout(center_layout)

        return panel

    def apply_era_defaults(self) -> None:
        era = self.era_combo.currentData()
        settings = create_settings_for_era(era)

        self.village_count.setValue(settings.village_count)
        self.town_count.setValue(settings.town_count)
        self.city_count.setValue(settings.city_count)
        self.metropolis_count.setValue(settings.metropolis_count)

        self.same_race_hub_bonus.setValue(settings.same_race_hub_bonus)
        self.other_race_hub_penalty.setValue(settings.other_race_hub_penalty)

    def make_settings_from_ui(self):
        era = self.era_combo.currentData()

        settings = create_settings_for_era(
            era=era,

            center_mountain_bias=self.center_mountain_bias.value(),
            edge_lowland_bias=self.edge_lowland_bias.value(),

            macro_noise_weight=self.macro_noise_weight.value(),
            detail_noise_weight=self.detail_noise_weight.value(),
            ridge_noise_weight=self.ridge_noise_weight.value(),

            hill_percentile=self.hill_percentile.value(),
            mountain_percentile=self.mountain_percentile.value(),
            highland_percentile=self.highland_percentile.value(),
            alpine_percentile=self.alpine_percentile.value(),

            global_temperature=self.global_temperature.value(),
            global_moisture=self.global_moisture.value(),

            mountain_chain_count=self.mountain_chain_count.value(),
            local_peak_count=self.local_peak_count.value(),
            valley_count=self.valley_count.value(),

            river_count=self.river_count.value(),
            river_min_length=self.river_min_length.value(),
            river_source_percentile=self.river_source_percentile.value(),
            river_source_min_elevation=self.river_source_min_elevation.value(),
            river_max_uphill_step=self.river_max_uphill_step.value(),
            river_target_weight=self.river_target_weight.value(),
            river_randomness=self.river_randomness.value(),

            village_count=self.village_count.value(),
            town_count=self.town_count.value(),
            city_count=self.city_count.value(),
            metropolis_count=self.metropolis_count.value(),

            same_race_hub_bonus=self.same_race_hub_bonus.value(),
            other_race_hub_penalty=self.other_race_hub_penalty.value(),
        )

        return settings

    def generate_world(self) -> None:
        try:
            radius = self.radius_spin.value()
            seed = self.seed_spin.value()

            settings = self.make_settings_from_ui()

            hex_map = HexMap(radius=radius)
            world = World(hex_map=hex_map, seed=seed)

            generator = WorldGenerator(world, settings)
            generator.generate()

            data = world_to_dict(world, settings)

            self.current_world = world
            self.current_settings = settings
            self.current_data = data

            if self.save_checkbox.isChecked():
                save_world_to_json(
                    world,
                    self.output_path.text(),
                    settings=settings,
                )

            self.map_canvas.set_data(data)
            self.map_canvas.set_mode(self.mode_combo.currentText())

            self.write_generation_log(world, settings)

        except Exception as exc:
            self.log_text.setPlainText(f"ERROR:\n{exc}")
            raise

    def random_seed_and_generate(self) -> None:
        self.seed_spin.setValue(random.randint(0, 999_999_999))
        self.generate_world()

    def write_generation_log(self, world: World, settings) -> None:
        race_summary: dict[str, int] = {}

        for settlement in world.settlements:
            race_summary[settlement.race.value] = race_summary.get(settlement.race.value, 0) + 1

        text = []

        text.append("WORLD GENERATED")
        text.append(f"era: {settings.era.value}")
        text.append(f"radius: {world.hex_map.radius}")
        text.append(f"seed: {world.seed}")
        text.append(f"cells: {world.hex_map.cell_count()}")
        text.append(f"settlements: {len(world.settlements)}")
        text.append(f"roads: {len(world.road_paths)}")
        text.append(f"rivers: {len(world.river_paths)}")
        text.append("")
        text.append("RACES:")

        for race, count in sorted(race_summary.items()):
            text.append(f"{race}: {count}")

        if self.save_checkbox.isChecked():
            text.append("")
            text.append(f"saved: {self.output_path.text()}")

        self.log_text.setPlainText("\n".join(text))

    def on_mode_changed(self, mode: str) -> None:
        self.map_canvas.set_mode(mode)

    def set_info_text(self, text: str) -> None:
        self.info_text.setPlainText(text)

    def browse_output(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Сохранить world.json",
            self.output_path.text(),
            "JSON files (*.json);;All files (*.*)",
        )

        if path:
            self.output_path.setText(path)


def main() -> None:
    app = QApplication([])

    window = WorldStudioWindow()
    window.show()

    app.exec()


if __name__ == "__main__":
    main()