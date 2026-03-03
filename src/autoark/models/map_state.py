"""Map layout and tile data models."""

from __future__ import annotations

from enum import Enum
from typing import Optional

from pydantic import BaseModel

from autoark.models.geometry import GridPosition


class TileType(str, Enum):
    GROUND = "ground"  # melee deployable
    RANGED = "ranged"  # ranged deployable
    ROAD = "road"  # enemy path, not deployable
    WALL = "wall"  # impassable
    START = "start"  # enemy spawn point
    END = "end"  # defense objective
    HOLE = "hole"  # pit / void
    SPECIAL = "special"  # map-specific mechanic


class MapTile(BaseModel):
    """A single tile in the map grid."""

    position: GridPosition
    tile_type: TileType
    is_deployable: bool = False
    height: int = 0  # elevation level


class MapLayout(BaseModel):
    """Complete map grid layout."""

    name: str
    rows: int
    cols: int
    tiles: list[MapTile] = []

    def get_tile(self, row: int, col: int) -> Optional[MapTile]:
        for tile in self.tiles:
            if tile.position.row == row and tile.position.col == col:
                return tile
        return None

    def deployable_tiles(self) -> list[MapTile]:
        return [t for t in self.tiles if t.is_deployable]
