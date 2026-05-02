import argparse

from core.map import HexMap
from core.world import World
from core.generator import WorldGenerator
from core.enums import EraType
from core.generator_settings import create_settings_for_era

from data_io.world_json import save_world_to_json


def parse_args():
    parser = argparse.ArgumentParser(description="AgeForger world generator")

    parser.add_argument(
        "--radius",
        type=int,
        default=16,
        help="Hex map radius",
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="World seed",
    )

    parser.add_argument(
        "--era",
        default=EraType.ANTIQUITY.value,
        choices=[
            EraType.PRIMITIVE.value,
            EraType.ANTIQUITY.value,
            EraType.MEDIEVAL.value,
        ],
        help="Starting historical era",
    )

    parser.add_argument(
        "--output",
        default="world.json",
        help="Output JSON file",
    )

    return parser.parse_args()


def main() -> None:
    args = parse_args()

    settings = create_settings_for_era(
        era=args.era,

        # Общие параметры рельефа.
        ocean_edge_width=1,
        shallow_edge_width=1,

        center_mountain_bias=0.22,
        edge_lowland_bias=0.16,

        macro_noise_scale=0.85,
        macro_noise_weight=0.42,

        detail_noise_scale=3.6,
        detail_noise_weight=0.14,

        ridge_noise_scale=2.8,
        ridge_noise_weight=0.15,

        mountain_chain_count=3,
        local_peak_count=6,
        valley_count=8,

        hill_percentile=0.70,
        mountain_percentile=0.91,

        highland_percentile=0.82,
        alpine_percentile=0.97,

        # Реки.
        river_count=10,
        river_min_length=5,
        river_source_percentile=0.68,
        river_source_min_elevation=0.48,
        river_source_min_spacing=3,
        river_attempt_multiplier=20,

        river_downhill_weight=5.0,
        river_uphill_penalty=18.0,
        river_max_uphill_step=0.020,

        river_target_weight=1.25,
        river_mouth_alignment_weight=2.5,
        river_mouth_randomness=0.35,

        river_allow_merging=False,
        river_existing_penalty=100.0,
        river_near_existing_penalty=1.5,

        river_randomness=0.035,
        river_turn_penalty=0.035,

        global_temperature=1.0,
        global_moisture=0.56,
    )

    hex_map = HexMap(radius=args.radius)
    world = World(hex_map=hex_map, seed=args.seed)

    generator = WorldGenerator(world, settings)
    generator.generate()

    save_world_to_json(world, args.output, settings=settings)

    print("World generated")
    print(f"Era: {settings.era.value}")
    print(f"Radius: {args.radius}")
    print(f"Seed: {args.seed}")
    print(f"Cells: {world.hex_map.cell_count()}")
    print(f"Expected cells: {world.hex_map.expected_cell_count()}")
    print(f"Settlements: {len(world.settlements)}")
    print(f"Road paths: {len(world.road_paths)}")
    print(f"River paths: {len(world.river_paths)}")
    print(f"Output: {args.output}")


if __name__ == "__main__":
    main()