"""Enemy and wave data models."""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel

from autoark.models.geometry import BoundingBox, Position


class EnemyInstance(BaseModel):
    """A visible enemy on the battlefield."""

    name: Optional[str] = None
    position: Optional[Position] = None
    hp_ratio: float = 1.0
    bbox: Optional[BoundingBox] = None
    is_boss: bool = False


class WaveInfo(BaseModel):
    """Wave/spawn information."""

    current_wave: int = 1
    total_waves: Optional[int] = None
    kills_current: int = 0
    kills_total: Optional[int] = None
