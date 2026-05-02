import random

from core.world import World
from core.hex import HexCoord
from core.enums import TerrainType
from core.generator_settings import WorldGenSettings

from core.generation.common import HexProjection, clamp, percentile


class RiverGenerator:
    def __init__(
        self,
        world: World,
        settings: WorldGenSettings,
        projection: HexProjection,
        river_seed: int,
    ):
        self.world = world
        self.map = world.hex_map
        self.settings = settings
        self.projection = projection

        self.center = HexCoord(0, 0, 0)
        self.random = random.Random(river_seed)

    @staticmethod
    def coord_key(coord: HexCoord) -> tuple[int, int, int]:
        return coord.q, coord.r, coord.s

    def generate(self) -> None:
        self.generate_rivers()
        self.apply_river_moisture()

    def is_near_existing_river(
        self,
        coord: HexCoord,
        occupied_river_cells: set[HexCoord],
    ) -> bool:
        if coord in occupied_river_cells:
            return True

        for neighbor_coord in coord.neighbors():
            if neighbor_coord in occupied_river_cells:
                return True

        return False

    def pick_river_mouth(self, source):
        settings = self.settings

        mouth_candidates = [
            cell
            for cell in self.map.cells.values()
            if cell.terrain == TerrainType.SHALLOW_WATER
        ]

        if not mouth_candidates:
            mouth_candidates = [
                cell
                for cell in self.map.cells.values()
                if cell.terrain == TerrainType.OCEAN
            ]

        if not mouth_candidates:
            return None

        sx, sy = self.projection.normalized(source.coord)
        source_len = (sx * sx + sy * sy) ** 0.5

        def mouth_score(mouth_cell):
            mx, my = self.projection.normalized(mouth_cell.coord)
            mouth_len = (mx * mx + my * my) ** 0.5

            if source_len < 1e-6 or mouth_len < 1e-6:
                alignment = 0.0
            else:
                alignment = (sx * mx + sy * my) / (source_len * mouth_len)

            distance = source.coord.distance_to(mouth_cell.coord) / self.map.radius

            random_part = self.random.uniform(
                0.0,
                settings.river_mouth_randomness,
            )

            return (
                distance
                - settings.river_mouth_alignment_weight * alignment
                + random_part
            )

        scored = sorted(mouth_candidates, key=mouth_score)

        top_n = min(len(scored), max(3, len(scored) // 8))

        return self.random.choice(scored[:top_n])

    def generate_rivers(self) -> None:
        settings = self.settings

        self.world.river_paths.clear()

        for cell in self.map.cells.values():
            cell.has_river = False
            cell.river_level = 0

        playable_cells = [
            cell
            for cell in self.map.cells.values()
            if cell.terrain not in (TerrainType.OCEAN, TerrainType.SHALLOW_WATER)
        ]

        if not playable_cells:
            return

        source_level = percentile(
            [cell.elevation for cell in playable_cells],
            settings.river_source_percentile,
        )

        source_min_elevation = max(
            settings.river_source_min_elevation,
            source_level,
        )

        source_candidates = [
            cell
            for cell in playable_cells
            if cell.terrain in (TerrainType.MOUNTAINS, TerrainType.HILLS)
            and cell.elevation >= source_min_elevation
        ]

        source_candidates.sort(
            key=lambda c: (
                c.elevation
                + 0.12 * c.moisture
                + self.random.uniform(0.0, 0.18)
            ),
            reverse=True,
        )

        max_attempts = min(
            len(source_candidates),
            settings.river_count * settings.river_attempt_multiplier,
        )

        selected_sources = []
        occupied_river_cells: set[HexCoord] = set()

        for source in source_candidates[:max_attempts]:
            if len(self.world.river_paths) >= settings.river_count:
                break

            source_too_close = False

            for selected in selected_sources:
                if source.coord.distance_to(selected.coord) < settings.river_source_min_spacing:
                    source_too_close = True
                    break

            if source_too_close:
                continue

            if self.is_near_existing_river(source.coord, occupied_river_cells):
                continue

            mouth = self.pick_river_mouth(source)

            path = self.trace_river_from_source(
                source=source,
                occupied_river_cells=occupied_river_cells,
                mouth=mouth,
            )

            if len(path) < settings.river_min_length:
                continue

            if not settings.river_allow_merging:
                overlap = sum(
                    1
                    for cell in path
                    if cell.coord in occupied_river_cells
                )

                if overlap > 0:
                    continue

            river_path = []

            for cell in path:
                if cell.terrain in (TerrainType.OCEAN, TerrainType.SHALLOW_WATER):
                    continue

                cell.has_river = True
                cell.river_level += 1

                key = self.coord_key(cell.coord)
                river_path.append(key)
                occupied_river_cells.add(cell.coord)

            if len(river_path) >= settings.river_min_length:
                self.world.river_paths.append(river_path)
                selected_sources.append(source)

        print(f"Generated river paths: {len(self.world.river_paths)} / {settings.river_count}")

    def trace_river_from_source(
        self,
        source,
        occupied_river_cells: set[HexCoord],
        mouth,
    ):
        settings = self.settings

        current = source
        previous = None

        visited = set()
        path = []

        max_steps = self.map.radius * 6

        for _ in range(max_steps):
            if current.coord in visited:
                break

            visited.add(current.coord)
            path.append(current)

            neighbors = self.map.get_neighbors(current.coord)

            water_neighbors = [
                n for n in neighbors
                if n.terrain in (TerrainType.OCEAN, TerrainType.SHALLOW_WATER)
            ]

            if water_neighbors:
                break

            candidates = [
                n for n in neighbors
                if n.coord not in visited
                and n.terrain not in (TerrainType.OCEAN, TerrainType.SHALLOW_WATER)
            ]

            if not candidates:
                break

            valid_candidates = []

            for candidate in candidates:
                uphill = candidate.elevation - current.elevation

                if uphill > settings.river_max_uphill_step:
                    continue

                if not settings.river_allow_merging and candidate.coord in occupied_river_cells:
                    continue

                valid_candidates.append(candidate)

            if not valid_candidates:
                fallback = min(candidates, key=lambda c: c.elevation)
                fallback_uphill = fallback.elevation - current.elevation

                if fallback_uphill <= settings.river_max_uphill_step * 2.5:
                    valid_candidates = [fallback]
                else:
                    break

            current_target_distance = 0.0

            if mouth is not None:
                current_target_distance = (
                    current.coord.distance_to(mouth.coord) / self.map.radius
                )

            def river_score(candidate):
                descent = current.elevation - candidate.elevation
                uphill = max(0.0, candidate.elevation - current.elevation)

                target_progress = 0.0

                if mouth is not None:
                    next_target_distance = (
                        candidate.coord.distance_to(mouth.coord) / self.map.radius
                    )

                    target_progress = current_target_distance - next_target_distance

                existing_penalty = 0.0

                if candidate.coord in occupied_river_cells:
                    existing_penalty += settings.river_existing_penalty

                elif self.is_near_existing_river(candidate.coord, occupied_river_cells):
                    existing_penalty += settings.river_near_existing_penalty

                turn_penalty = 0.0

                if previous is not None:
                    prev_step = (
                        current.coord.q - previous.coord.q,
                        current.coord.r - previous.coord.r,
                        current.coord.s - previous.coord.s,
                    )

                    next_step = (
                        candidate.coord.q - current.coord.q,
                        candidate.coord.r - current.coord.r,
                        candidate.coord.s - current.coord.s,
                    )

                    if prev_step != next_step:
                        turn_penalty = settings.river_turn_penalty

                random_component = self.random.uniform(
                    0.0,
                    settings.river_randomness,
                )

                return (
                    -settings.river_downhill_weight * descent
                    + settings.river_uphill_penalty * uphill
                    - settings.river_target_weight * target_progress
                    + existing_penalty
                    + turn_penalty
                    + random_component
                )

            next_cell = min(valid_candidates, key=river_score)

            previous = current
            current = next_cell

        return path

    def apply_river_moisture(self) -> None:
        settings = self.settings

        river_cells = [
            cell for cell in self.map.cells.values()
            if cell.has_river
        ]

        for cell in river_cells:
            cell.moisture = clamp(
                cell.moisture + settings.river_moisture_bonus
            )

            for neighbor in self.map.get_neighbors(cell.coord):
                if neighbor.terrain not in (TerrainType.OCEAN, TerrainType.SHALLOW_WATER):
                    neighbor.moisture = clamp(
                        neighbor.moisture + settings.river_moisture_bonus * 0.45
                    )