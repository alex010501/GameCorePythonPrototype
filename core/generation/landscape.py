import math
import random

from perlin_noise import PerlinNoise

from core.world import World
from core.hex import HexCoord
from core.enums import TerrainType, BiomeType
from core.generator_settings import WorldGenSettings

from core.generation.common import (
    HexProjection,
    clamp,
    percentile,
    noise01,
)


class LandscapeGenerator:
    def __init__(
        self,
        world: World,
        settings: WorldGenSettings,
        projection: HexProjection,
        elevation_seed: int,
        elevation_detail_seed: int,
        ridge_seed: int,
        temperature_seed: int,
        moisture_seed: int,
    ):
        self.world = world
        self.map = world.hex_map
        self.settings = settings
        self.projection = projection

        self.center = HexCoord(0, 0, 0)

        self.elevation_noise = PerlinNoise(octaves=3, seed=elevation_seed)
        self.elevation_detail_noise = PerlinNoise(octaves=5, seed=elevation_detail_seed)
        self.ridge_noise = PerlinNoise(octaves=6, seed=ridge_seed)
        self.temperature_noise = PerlinNoise(octaves=2, seed=temperature_seed)
        self.moisture_noise = PerlinNoise(octaves=3, seed=moisture_seed)

        self.landform_random = random.Random(
            elevation_seed * 1009 + ridge_seed * 9176
        )

        self.mountain_chains: list[dict] = []
        self.local_peaks: list[dict] = []
        self.valleys: list[dict] = []

    def generate_base_landscape(self) -> None:
        self.prepare_landform_features()
        self.generate_elevation()
        self.generate_terrain()
        self.generate_temperature()
        self.generate_moisture()

    def finalize_landscape(self) -> None:
        self.assign_biomes()
        self.update_movement_costs()

    def random_point_near_center(self, max_radius: float = 0.75) -> tuple[float, float]:
        for _ in range(100):
            x = self.landform_random.uniform(-max_radius, max_radius)
            y = self.landform_random.uniform(-max_radius, max_radius)

            if math.sqrt(x * x + y * y) <= max_radius:
                return x, y

        return 0.0, 0.0

    def prepare_landform_features(self) -> None:
        settings = self.settings

        self.mountain_chains.clear()
        self.local_peaks.clear()
        self.valleys.clear()

        for _ in range(settings.mountain_chain_count):
            self.mountain_chains.append({
                "angle": self.landform_random.uniform(0.0, math.pi),
                "offset": self.landform_random.uniform(-0.26, 0.26),
                "width": self.landform_random.uniform(
                    settings.mountain_chain_width_min,
                    settings.mountain_chain_width_max,
                ),
                "strength": self.landform_random.uniform(
                    settings.mountain_chain_strength_min,
                    settings.mountain_chain_strength_max,
                ),
                "wobble": self.landform_random.uniform(0.03, 0.12),
                "phase": self.landform_random.uniform(-1000.0, 1000.0),
            })

        for _ in range(settings.local_peak_count):
            x, y = self.random_point_near_center(max_radius=0.72)

            self.local_peaks.append({
                "x": x,
                "y": y,
                "radius": self.landform_random.uniform(
                    settings.local_peak_radius_min,
                    settings.local_peak_radius_max,
                ),
                "strength": self.landform_random.uniform(
                    settings.local_peak_strength_min,
                    settings.local_peak_strength_max,
                ),
            })

        for _ in range(settings.valley_count):
            x, y = self.random_point_near_center(max_radius=0.90)

            self.valleys.append({
                "x": x,
                "y": y,
                "radius": self.landform_random.uniform(
                    settings.valley_radius_min,
                    settings.valley_radius_max,
                ),
                "strength": self.landform_random.uniform(
                    settings.valley_strength_min,
                    settings.valley_strength_max,
                ),
            })

    def mountain_chain_value(self, x: float, y: float, chain: dict) -> float:
        angle = chain["angle"]
        offset = chain["offset"]
        width = chain["width"]
        strength = chain["strength"]
        wobble_strength = chain["wobble"]
        phase = chain["phase"]

        cos_a = math.cos(angle)
        sin_a = math.sin(angle)

        normal = x * cos_a + y * sin_a
        along = -x * sin_a + y * cos_a

        wobble_noise = noise01(
            self.ridge_noise,
            along * 1.8 + phase,
            phase * 0.37,
        )

        wobble = (wobble_noise - 0.5) * 2.0 * wobble_strength

        distance_to_axis = abs(normal - offset - wobble)
        ridge = math.exp(-((distance_to_axis / width) ** 2))

        segment_noise = noise01(
            self.ridge_noise,
            along * 2.4 + phase * 2.0,
            normal * 0.7 - phase,
        )

        segmentation = 0.55 + 0.45 * segment_noise

        radial = math.sqrt(x * x + y * y)
        center_taper = clamp(1.15 - 0.75 * radial)

        return strength * ridge * segmentation * center_taper

    @staticmethod
    def blob_value(x: float, y: float, blob: dict) -> float:
        dx = x - blob["x"]
        dy = y - blob["y"]

        radius = blob["radius"]
        strength = blob["strength"]

        d2 = (dx * dx + dy * dy) / (radius * radius)

        return strength * math.exp(-d2)

    def generate_elevation(self) -> None:
        radius = self.map.radius
        settings = self.settings

        raw_values: dict[HexCoord, float] = {}

        for cell in self.map.cells.values():
            dist = cell.coord.distance_to(self.center)
            dist_norm = dist / radius

            x_norm, y_norm = self.projection.normalized(cell.coord)

            center_highland = (1.0 - dist_norm) ** 0.75
            edge_lowland = dist_norm ** 1.7

            macro_noise = noise01(
                self.elevation_noise,
                x_norm * settings.macro_noise_scale,
                y_norm * settings.macro_noise_scale,
            )

            detail_noise = noise01(
                self.elevation_detail_noise,
                x_norm * settings.detail_noise_scale + 17.3,
                y_norm * settings.detail_noise_scale - 41.8,
            )

            ridge_raw = noise01(
                self.ridge_noise,
                x_norm * settings.ridge_noise_scale - 8.1,
                y_norm * settings.ridge_noise_scale + 5.6,
            )

            ridge_value = 1.0 - abs(2.0 * ridge_raw - 1.0)

            macro_signed = (macro_noise - 0.5) * 2.0
            detail_signed = (detail_noise - 0.5) * 2.0

            chain_value = sum(
                self.mountain_chain_value(x_norm, y_norm, chain)
                for chain in self.mountain_chains
            )

            peak_value = sum(
                self.blob_value(x_norm, y_norm, peak)
                for peak in self.local_peaks
            )

            valley_value = sum(
                self.blob_value(x_norm, y_norm, valley)
                for valley in self.valleys
            )

            raw_elevation = (
                0.35
                + settings.center_mountain_bias * center_highland
                - settings.edge_lowland_bias * edge_lowland
                + settings.macro_noise_weight * macro_signed
                + settings.detail_noise_weight * detail_signed
                + settings.ridge_noise_weight * ridge_value * center_highland
                + chain_value
                + peak_value
                - valley_value
            )

            raw_values[cell.coord] = raw_elevation

        values = list(raw_values.values())

        low = percentile(values, 0.04)
        high = percentile(values, 0.96)

        if abs(high - low) < 1e-6:
            high = low + 1.0

        for cell in self.map.cells.values():
            normalized = (raw_values[cell.coord] - low) / (high - low)
            cell.elevation = clamp(normalized)

    def generate_terrain(self) -> None:
        radius = self.map.radius
        settings = self.settings

        playable_cells = []

        for cell in self.map.cells.values():
            dist = cell.coord.distance_to(self.center)
            edge_distance = radius - dist

            if edge_distance < settings.ocean_edge_width:
                cell.terrain = TerrainType.OCEAN
                continue

            if edge_distance < settings.ocean_edge_width + settings.shallow_edge_width:
                cell.terrain = TerrainType.SHALLOW_WATER
                continue

            playable_cells.append(cell)

        elevations = [cell.elevation for cell in playable_cells]

        hill_level = percentile(elevations, settings.hill_percentile)
        mountain_level = percentile(elevations, settings.mountain_percentile)

        for cell in playable_cells:
            if cell.elevation >= mountain_level:
                cell.terrain = TerrainType.MOUNTAINS

            elif cell.elevation >= hill_level:
                cell.terrain = TerrainType.HILLS

            else:
                cell.terrain = TerrainType.PLAINS

    def generate_temperature(self) -> None:
        settings = self.settings

        for cell in self.map.cells.values():
            x_norm, y_norm = self.projection.normalized(cell.coord)

            equator_heat = 1.0 - abs(x_norm) ** 1.25

            noise_value = noise01(
                self.temperature_noise,
                x_norm * settings.temperature_noise_scale,
                y_norm * settings.temperature_noise_scale,
            )

            noise_component = (
                (noise_value - 0.5)
                * 2.0
                * settings.temperature_noise_weight
            )

            altitude_penalty = max(0.0, cell.elevation - 0.45)
            altitude_penalty *= settings.mountain_temperature_penalty

            temperature = (
                equator_heat * settings.global_temperature
                + noise_component
                - altitude_penalty
            )

            cell.temperature = clamp(temperature)

    def generate_moisture(self) -> None:
        radius = self.map.radius
        settings = self.settings

        for cell in self.map.cells.values():
            if cell.terrain in (TerrainType.OCEAN, TerrainType.SHALLOW_WATER):
                cell.moisture = 1.0
                continue

            x_norm, y_norm = self.projection.normalized(cell.coord)

            noise_value = noise01(
                self.moisture_noise,
                x_norm * settings.moisture_noise_scale - 7.4,
                y_norm * settings.moisture_noise_scale + 13.2,
            )

            noise_component = (
                (noise_value - 0.5)
                * 2.0
                * settings.moisture_noise_weight
            )

            dist = cell.coord.distance_to(self.center)
            edge_distance = radius - dist

            coast_bonus = 0.0

            if edge_distance <= settings.ocean_edge_width + settings.shallow_edge_width + 1:
                coast_bonus = settings.coast_moisture_bonus

            mountain_dry_penalty = 0.08 if cell.terrain == TerrainType.MOUNTAINS else 0.0

            moisture = (
                settings.global_moisture
                + noise_component
                + coast_bonus
                - mountain_dry_penalty
            )

            cell.moisture = clamp(moisture)

    def assign_biomes(self) -> None:
        playable_cells = [
            cell
            for cell in self.map.cells.values()
            if cell.terrain not in (TerrainType.OCEAN, TerrainType.SHALLOW_WATER)
        ]

        elevations = [cell.elevation for cell in playable_cells]

        highland_level = percentile(elevations, self.settings.highland_percentile)
        alpine_level = percentile(elevations, self.settings.alpine_percentile)

        for cell in self.map.cells.values():
            t = cell.temperature
            m = cell.moisture

            if cell.terrain == TerrainType.OCEAN:
                cell.biome = BiomeType.OCEAN
                continue

            if cell.terrain == TerrainType.SHALLOW_WATER:
                cell.biome = BiomeType.COASTAL
                continue

            if cell.elevation >= alpine_level and t < 0.55:
                cell.biome = BiomeType.ALPINE
                continue

            if cell.terrain == TerrainType.MOUNTAINS:
                cell.biome = BiomeType.HIGHLAND
                continue

            if cell.terrain == TerrainType.HILLS and cell.elevation >= highland_level:
                cell.biome = BiomeType.HIGHLAND
                continue

            if cell.has_river and m > 0.72 and cell.elevation < 0.50:
                cell.biome = BiomeType.WETLAND
                continue

            if t < 0.20:
                cell.biome = BiomeType.TUNDRA

            elif t < 0.38:
                if m > 0.45:
                    cell.biome = BiomeType.BOREAL_FOREST
                else:
                    cell.biome = BiomeType.COLD_STEPPE

            elif t < 0.68:
                if m > 0.58:
                    cell.biome = BiomeType.TEMPERATE_FOREST
                elif m > 0.30:
                    cell.biome = BiomeType.TEMPERATE_GRASSLAND
                else:
                    cell.biome = BiomeType.STEPPE

            else:
                if m > 0.65:
                    cell.biome = BiomeType.TROPICAL_FOREST
                elif m > 0.35:
                    cell.biome = BiomeType.SAVANNA
                else:
                    cell.biome = BiomeType.DESERT

    def update_movement_costs(self) -> None:
        for cell in self.map.cells.values():
            if cell.terrain == TerrainType.OCEAN:
                cell.movement_cost = 999.0

            elif cell.terrain == TerrainType.SHALLOW_WATER:
                cell.movement_cost = 2.8

            elif cell.terrain == TerrainType.MOUNTAINS:
                cell.movement_cost = 4.5

            elif cell.terrain == TerrainType.HILLS:
                cell.movement_cost = 2.0

            else:
                cell.movement_cost = 1.0

            if cell.biome == BiomeType.WETLAND:
                cell.movement_cost += 1.2

            elif cell.biome in (
                BiomeType.TEMPERATE_FOREST,
                BiomeType.BOREAL_FOREST,
                BiomeType.TROPICAL_FOREST,
            ):
                cell.movement_cost += 0.5

            if cell.has_river:
                cell.movement_cost += 0.4