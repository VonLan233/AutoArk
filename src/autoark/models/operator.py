"""Operator data models: static info, deployed state, and deployment bar."""

from __future__ import annotations

from enum import Enum
from typing import Optional

from pydantic import BaseModel

from autoark.models.geometry import BoundingBox, GridPosition, Position


class OperatorClass(str, Enum):
    VANGUARD = "vanguard"
    GUARD = "guard"
    DEFENDER = "defender"
    SNIPER = "sniper"
    CASTER = "caster"
    MEDIC = "medic"
    SUPPORTER = "supporter"
    SPECIALIST = "specialist"


class Direction(str, Enum):
    UP = "up"
    DOWN = "down"
    LEFT = "left"
    RIGHT = "right"


class SkillInfo(BaseModel):
    """Operator skill metadata."""

    name: str
    skill_index: int  # 0-based (S1=0, S2=1, S3=2)
    sp_cost: int = 0
    initial_sp: int = 0
    auto_trigger: bool = False


class OperatorInfo(BaseModel):
    """Static operator data (from database)."""

    name: str
    op_class: OperatorClass
    rarity: int  # 1-6
    deploy_cost: int = 0
    skills: list[SkillInfo] = []
    is_ranged: bool = False


class DeployedOperator(BaseModel):
    """An operator currently deployed on the battlefield."""

    name: str
    op_class: Optional[OperatorClass] = None
    position: Optional[Position] = None
    grid_position: Optional[GridPosition] = None
    direction: Optional[Direction] = None
    skill_active: bool = False
    skill_index: int = 0  # which skill is selected (0-based)
    hp_ratio: float = 1.0  # estimated HP percentage
    bbox: Optional[BoundingBox] = None


class BarOperator(BaseModel):
    """An operator in the deployment bar (bottom of screen)."""

    name: str
    op_class: Optional[OperatorClass] = None
    cost: Optional[int] = None
    available: bool = True  # enough DP to deploy
    bbox: Optional[BoundingBox] = None
    index: int = 0  # position in the bar (left to right)
