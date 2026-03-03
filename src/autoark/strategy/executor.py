"""Action executor — translates typed Actions into MAA controller commands.

Handles grid→pixel coordinate mapping and click execution via MAA.
"""

from __future__ import annotations

from loguru import logger

from autoark.core.maa_manager import MAAManager
from autoark.models.battle_state import BattleState
from autoark.models.geometry import GridPosition, Position
from autoark.models.operator import Direction
from autoark.strategy.actions import (
    Action,
    DeployAction,
    RetreatAction,
    SkillAction,
    WaitAction,
)

# Default pixel geometry for 1280x720 resolution
_DEFAULT_GRID_ORIGIN = Position(x=200, y=150)  # top-left of grid in pixels
_DEFAULT_TILE_WIDTH = 100
_DEFAULT_TILE_HEIGHT = 85
_SWIPE_DISTANCE = 120  # pixels for direction swipe


class ActionExecutor:
    """Executes parsed actions via MAA controller.

    Converts grid positions to pixel coordinates and issues
    click / swipe commands through the MAA controller.
    """

    def __init__(
        self,
        manager: MAAManager,
        *,
        grid_origin: Position = _DEFAULT_GRID_ORIGIN,
        tile_width: int = _DEFAULT_TILE_WIDTH,
        tile_height: int = _DEFAULT_TILE_HEIGHT,
    ) -> None:
        self.manager = manager
        self.grid_origin = grid_origin
        self.tile_width = tile_width
        self.tile_height = tile_height

    def grid_to_pixel(self, grid_pos: GridPosition) -> Position:
        """Convert grid coordinates to pixel center position."""
        px = self.grid_origin.x + grid_pos.col * self.tile_width + self.tile_width // 2
        py = self.grid_origin.y + grid_pos.row * self.tile_height + self.tile_height // 2
        return Position(x=px, y=py)

    def direction_to_offset(self, direction: Direction) -> Position:
        """Convert a facing direction to a pixel offset for swipe."""
        offsets = {
            Direction.UP: Position(x=0, y=-_SWIPE_DISTANCE),
            Direction.DOWN: Position(x=0, y=_SWIPE_DISTANCE),
            Direction.LEFT: Position(x=-_SWIPE_DISTANCE, y=0),
            Direction.RIGHT: Position(x=_SWIPE_DISTANCE, y=0),
        }
        return offsets[direction]

    async def execute(self, actions: list[Action], state: BattleState) -> list[str]:
        """Execute a list of actions. Returns a list of outcome descriptions."""
        outcomes: list[str] = []
        for action in actions:
            outcome = await self._execute_one(action, state)
            outcomes.append(outcome)
        return outcomes

    async def _execute_one(self, action: Action, state: BattleState) -> str:
        """Execute a single action via MAA controller."""
        if isinstance(action, DeployAction):
            return await self._execute_deploy(action, state)
        if isinstance(action, SkillAction):
            return await self._execute_skill(action, state)
        if isinstance(action, RetreatAction):
            return await self._execute_retreat(action, state)
        if isinstance(action, WaitAction):
            logger.info(f"WAIT: {action.reason}")
            return f"waited: {action.reason}"
        return f"unknown action: {action}"

    async def _execute_deploy(self, action: DeployAction, state: BattleState) -> str:
        """Execute deploy: select operator from bar, click target tile, swipe direction."""
        controller = self.manager.controller

        # Step 1: Find and click the operator in the bar
        bar_op = next(
            (op for op in state.bar_operators if op.name.lower() == action.operator.lower()),
            None,
        )
        if bar_op and bar_op.bbox:
            center = bar_op.bbox.center
            logger.info(f"Clicking bar operator {action.operator} at ({center.x}, {center.y})")
            controller.post_click(center.x, center.y).wait()
        else:
            logger.warning(f"No bbox for bar operator {action.operator}, using index fallback")
            # Fallback: try to find by bar index
            if bar_op:
                # Estimate position from index (bottom bar, roughly centered)
                est_x = 300 + bar_op.index * 100
                est_y = 680
                controller.post_click(est_x, est_y).wait()

        # Step 2: Click target tile
        target = self.grid_to_pixel(action.grid_pos)
        logger.info(
            f"Deploying {action.operator} to grid ({action.grid_pos.row},{action.grid_pos.col}) "
            f"-> pixel ({target.x},{target.y})"
        )
        controller.post_click(target.x, target.y).wait()

        # Step 3: Swipe for direction
        offset = self.direction_to_offset(action.direction)
        end_x = target.x + offset.x
        end_y = target.y + offset.y
        logger.info(f"Swiping {action.direction.value} to ({end_x},{end_y})")
        controller.post_swipe(target.x, target.y, end_x, end_y, 200).wait()

        return f"deployed {action.operator} at ({action.grid_pos.row},{action.grid_pos.col})"

    async def _execute_skill(self, action: SkillAction, state: BattleState) -> str:
        """Execute skill: click on deployed operator to activate skill."""
        controller = self.manager.controller

        deployed = next(
            (op for op in state.deployed_operators if op.name.lower() == action.operator.lower()),
            None,
        )
        if deployed and deployed.position:
            pos = deployed.position
            logger.info(f"Activating skill for {action.operator} at ({pos.x},{pos.y})")
            controller.post_click(pos.x, pos.y).wait()
            # Double-click to confirm skill activation
            controller.post_click(pos.x, pos.y).wait()
            return f"skill activated: {action.operator}"

        if deployed and deployed.grid_position:
            pos = self.grid_to_pixel(deployed.grid_position)
            logger.info(f"Activating skill for {action.operator} at grid->pixel ({pos.x},{pos.y})")
            controller.post_click(pos.x, pos.y).wait()
            controller.post_click(pos.x, pos.y).wait()
            return f"skill activated: {action.operator}"

        logger.warning(f"Cannot find position for {action.operator} to activate skill")
        return f"skill failed: {action.operator} position unknown"

    async def _execute_retreat(self, action: RetreatAction, state: BattleState) -> str:
        """Execute retreat: click operator, then click retreat button."""
        controller = self.manager.controller

        deployed = next(
            (op for op in state.deployed_operators if op.name.lower() == action.operator.lower()),
            None,
        )
        if deployed and deployed.position:
            pos = deployed.position
        elif deployed and deployed.grid_position:
            pos = self.grid_to_pixel(deployed.grid_position)
        else:
            logger.warning(f"Cannot find position for {action.operator} to retreat")
            return f"retreat failed: {action.operator} position unknown"

        # Click operator to select
        logger.info(f"Retreating {action.operator} at ({pos.x},{pos.y})")
        controller.post_click(pos.x, pos.y).wait()

        # Click retreat button (typically bottom-right of operator popup)
        # This position will need tuning per resolution
        retreat_x = pos.x + 60
        retreat_y = pos.y + 60
        controller.post_click(retreat_x, retreat_y).wait()

        return f"retreated: {action.operator}"
