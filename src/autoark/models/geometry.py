"""Geometric primitives for position and bounding box representation."""

from __future__ import annotations

from pydantic import BaseModel


class Position(BaseModel):
    """Pixel coordinates on screen."""

    x: int
    y: int


class GridPosition(BaseModel):
    """Tile-based grid coordinates on the map."""

    row: int
    col: int


class BoundingBox(BaseModel):
    """Axis-aligned bounding box in pixel coordinates."""

    x: int
    y: int
    width: int
    height: int

    @property
    def center(self) -> Position:
        return Position(x=self.x + self.width // 2, y=self.y + self.height // 2)

    def to_roi(self) -> tuple[int, int, int, int]:
        return (self.x, self.y, self.width, self.height)
