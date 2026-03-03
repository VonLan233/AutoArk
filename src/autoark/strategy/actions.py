"""Action types for battle strategy decisions."""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum
from typing import Optional, Union

from autoark.data.operators import get_operator
from autoark.models.battle_state import BattleState
from autoark.models.geometry import GridPosition
from autoark.models.map_state import TileType
from autoark.models.operator import Direction


class ActionType(str, Enum):
    DEPLOY = "DEPLOY"
    SKILL = "SKILL"
    RETREAT = "RETREAT"
    WAIT = "WAIT"


@dataclass
class DeployAction:
    """Deploy an operator onto the battlefield."""

    operator: str
    grid_pos: GridPosition
    direction: Direction

    def __str__(self) -> str:
        return (
            f"DEPLOY {self.operator} at ({self.grid_pos.row},{self.grid_pos.col}) "
            f"facing {self.direction.value}"
        )


@dataclass
class SkillAction:
    """Activate an operator's skill."""

    operator: str

    def __str__(self) -> str:
        return f"SKILL {self.operator}"


@dataclass
class RetreatAction:
    """Retreat an operator from the battlefield."""

    operator: str

    def __str__(self) -> str:
        return f"RETREAT {self.operator}"


@dataclass
class WaitAction:
    """Wait / do nothing this tick."""

    reason: str = ""

    def __str__(self) -> str:
        return f"WAIT {self.reason}" if self.reason else "WAIT"


Action = Union[DeployAction, SkillAction, RetreatAction, WaitAction]

# Regex patterns for parsing LLM action lines
_DEPLOY_RE = re.compile(
    r"DEPLOY\s+(\S+)\s+at\s+\((\d+)\s*,\s*(\d+)\)\s+facing\s+(\w+)",
    re.IGNORECASE,
)
_SKILL_RE = re.compile(r"SKILL\s+(\S+)", re.IGNORECASE)
_RETREAT_RE = re.compile(r"RETREAT\s+(\S+)", re.IGNORECASE)
_WAIT_RE = re.compile(r"WAIT\s*(.*)", re.IGNORECASE)


def parse_action_line(line: str) -> Optional[Action]:
    """Parse a single LLM output line into a typed Action."""
    line = line.strip()
    if not line:
        return None

    m = _DEPLOY_RE.match(line)
    if m:
        name, row, col, direction = m.group(1), int(m.group(2)), int(m.group(3)), m.group(4)
        try:
            d = Direction(direction.lower())
        except ValueError:
            return None
        return DeployAction(
            operator=name,
            grid_pos=GridPosition(row=row, col=col),
            direction=d,
        )

    m = _SKILL_RE.match(line)
    if m:
        return SkillAction(operator=m.group(1))

    m = _RETREAT_RE.match(line)
    if m:
        return RetreatAction(operator=m.group(1))

    m = _WAIT_RE.match(line)
    if m:
        return WaitAction(reason=m.group(1).strip())

    return None


def parse_actions(llm_text: str) -> list[Action]:
    """Parse all action lines from LLM output text."""
    actions: list[Action] = []
    for line in llm_text.splitlines():
        action = parse_action_line(line)
        if action is not None:
            actions.append(action)
    return actions


def validate_action(action: Action, state: BattleState) -> tuple[bool, str]:
    """Validate an action against the current battle state.

    Returns (is_valid, reason).
    """
    if isinstance(action, DeployAction):
        return _validate_deploy(action, state)
    if isinstance(action, SkillAction):
        return _validate_skill(action, state)
    if isinstance(action, RetreatAction):
        return _validate_retreat(action, state)
    if isinstance(action, WaitAction):
        return True, ""
    return False, f"Unknown action type: {type(action)}"


def _validate_deploy(action: DeployAction, state: BattleState) -> tuple[bool, str]:
    """Validate a deploy action."""
    # Check operator is in bar
    bar_names = {op.name.lower() for op in state.bar_operators}
    if bar_names and action.operator.lower() not in bar_names:
        return False, f"{action.operator} not in deployment bar"

    # Check DP cost
    op_info = get_operator(action.operator)
    if op_info and state.metrics.dp is not None:
        bar_op = next(
            (op for op in state.bar_operators if op.name.lower() == action.operator.lower()),
            None,
        )
        cost = bar_op.cost if (bar_op and bar_op.cost is not None) else op_info.deploy_cost
        if state.metrics.dp < cost:
            return False, f"Not enough DP ({state.metrics.dp} < {cost})"

    # Check tile is deployable
    if state.map_layout:
        tile = state.map_layout.get_tile(action.grid_pos.row, action.grid_pos.col)
        if tile is None:
            return False, f"Tile ({action.grid_pos.row},{action.grid_pos.col}) not on map"
        if not tile.is_deployable:
            return False, f"Tile ({action.grid_pos.row},{action.grid_pos.col}) not deployable"
        # Check ranged vs melee placement
        if op_info:
            if op_info.is_ranged and tile.tile_type == TileType.GROUND:
                return False, f"{action.operator} is ranged, can't deploy on ground tile"
            if not op_info.is_ranged and tile.tile_type == TileType.RANGED:
                return False, f"{action.operator} is melee, can't deploy on ranged tile"

    # Check tile not already occupied
    for deployed in state.deployed_operators:
        if deployed.grid_position == action.grid_pos:
            return False, (
                f"Tile ({action.grid_pos.row},{action.grid_pos.col}) "
                f"occupied by {deployed.name}"
            )

    return True, ""


def _validate_skill(action: SkillAction, state: BattleState) -> tuple[bool, str]:
    """Validate a skill activation."""
    deployed_names = {op.name.lower() for op in state.deployed_operators}
    if deployed_names and action.operator.lower() not in deployed_names:
        return False, f"{action.operator} not deployed"
    return True, ""


def _validate_retreat(action: RetreatAction, state: BattleState) -> tuple[bool, str]:
    """Validate a retreat action."""
    deployed_names = {op.name.lower() for op in state.deployed_operators}
    if deployed_names and action.operator.lower() not in deployed_names:
        return False, f"{action.operator} not deployed"
    return True, ""


def validate_actions(actions: list[Action], state: BattleState) -> list[Action]:
    """Filter actions, keeping only valid ones. Logs warnings for invalid."""
    from loguru import logger

    valid: list[Action] = []
    for action in actions:
        ok, reason = validate_action(action, state)
        if ok:
            valid.append(action)
        else:
            logger.warning(f"Invalid action '{action}': {reason}")
    return valid
