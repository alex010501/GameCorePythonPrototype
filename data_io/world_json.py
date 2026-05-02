import json
from dataclasses import asdict, is_dataclass
from enum import Enum
from typing import Any

from core.world import World


def make_jsonable(value: Any) -> Any:
    if isinstance(value, Enum):
        return value.value

    if isinstance(value, dict):
        return {
            make_jsonable(key): make_jsonable(item)
            for key, item in value.items()
        }

    if isinstance(value, (list, tuple)):
        return [
            make_jsonable(item)
            for item in value
        ]

    return value


def save_world_to_json(
    world: World,
    filename: str,
    settings: Any | None = None,
) -> None:
    settings_data = None

    if settings is not None and is_dataclass(settings):
        settings_data = make_jsonable(asdict(settings))

    data = {
        "seed": world.seed,
        "radius": world.hex_map.radius,
        "cell_count": world.hex_map.cell_count(),
        "settings": settings_data,

        "river_paths": [
            [
                {
                    "q": q,
                    "r": r,
                    "s": s,
                }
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

    with open(filename, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)