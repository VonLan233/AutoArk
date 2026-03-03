"""Map database — known CC map layouts."""

from __future__ import annotations

from typing import Optional

from autoark.models.geometry import GridPosition
from autoark.models.map_state import MapLayout, MapTile, TileType

# Known map layouts for Crisis Contract stages.
# Grid coordinates: (row=0 is top, col=0 is left)

_BROKEN_PATH = MapLayout(
    name="Broken Path",
    rows=4,
    cols=8,
    tiles=[
        # Row 0
        MapTile(position=GridPosition(row=0, col=0), tile_type=TileType.WALL),
        MapTile(position=GridPosition(row=0, col=1), tile_type=TileType.RANGED, is_deployable=True),
        MapTile(position=GridPosition(row=0, col=2), tile_type=TileType.ROAD),
        MapTile(position=GridPosition(row=0, col=3), tile_type=TileType.ROAD),
        MapTile(position=GridPosition(row=0, col=4), tile_type=TileType.ROAD),
        MapTile(position=GridPosition(row=0, col=5), tile_type=TileType.RANGED, is_deployable=True),
        MapTile(position=GridPosition(row=0, col=6), tile_type=TileType.WALL),
        MapTile(position=GridPosition(row=0, col=7), tile_type=TileType.START),
        # Row 1
        MapTile(position=GridPosition(row=1, col=0), tile_type=TileType.RANGED, is_deployable=True),
        MapTile(position=GridPosition(row=1, col=1), tile_type=TileType.GROUND, is_deployable=True),
        MapTile(position=GridPosition(row=1, col=2), tile_type=TileType.GROUND, is_deployable=True),
        MapTile(position=GridPosition(row=1, col=3), tile_type=TileType.ROAD),
        MapTile(position=GridPosition(row=1, col=4), tile_type=TileType.GROUND, is_deployable=True),
        MapTile(position=GridPosition(row=1, col=5), tile_type=TileType.GROUND, is_deployable=True),
        MapTile(position=GridPosition(row=1, col=6), tile_type=TileType.ROAD),
        MapTile(position=GridPosition(row=1, col=7), tile_type=TileType.ROAD),
        # Row 2
        MapTile(position=GridPosition(row=2, col=0), tile_type=TileType.ROAD),
        MapTile(position=GridPosition(row=2, col=1), tile_type=TileType.GROUND, is_deployable=True),
        MapTile(position=GridPosition(row=2, col=2), tile_type=TileType.GROUND, is_deployable=True),
        MapTile(position=GridPosition(row=2, col=3), tile_type=TileType.ROAD),
        MapTile(position=GridPosition(row=2, col=4), tile_type=TileType.GROUND, is_deployable=True),
        MapTile(position=GridPosition(row=2, col=5), tile_type=TileType.GROUND, is_deployable=True),
        MapTile(position=GridPosition(row=2, col=6), tile_type=TileType.RANGED, is_deployable=True),
        MapTile(position=GridPosition(row=2, col=7), tile_type=TileType.WALL),
        # Row 3
        MapTile(position=GridPosition(row=3, col=0), tile_type=TileType.END),
        MapTile(position=GridPosition(row=3, col=1), tile_type=TileType.ROAD),
        MapTile(position=GridPosition(row=3, col=2), tile_type=TileType.ROAD),
        MapTile(position=GridPosition(row=3, col=3), tile_type=TileType.ROAD),
        MapTile(position=GridPosition(row=3, col=4), tile_type=TileType.RANGED, is_deployable=True),
        MapTile(position=GridPosition(row=3, col=5), tile_type=TileType.WALL),
        MapTile(position=GridPosition(row=3, col=6), tile_type=TileType.WALL),
        MapTile(position=GridPosition(row=3, col=7), tile_type=TileType.WALL),
    ],
)

MAP_DB: dict[str, MapLayout] = {
    "Broken Path": _BROKEN_PATH,
}


def get_map_layout(name: str) -> Optional[MapLayout]:
    """Look up a map layout by name."""
    return MAP_DB.get(name)
