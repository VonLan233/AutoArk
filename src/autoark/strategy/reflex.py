"""Reflex layer — fast rule-based tactical decisions that bypass LLM.

Inspired by AIRI's reflex/manager.ts inhibition control pattern.
Simple rules fire immediately, saving LLM latency for obvious situations.
"""

from __future__ import annotations

from typing import Optional

from loguru import logger

from autoark.core.config import StrategyConfig
from autoark.data.operators import get_operator
from autoark.models.battle_state import BattleState
from autoark.models.operator import OperatorClass
from autoark.strategy.actions import (
    Action,
    WaitAction,
)


class ReflexManager:
    """Rule engine for fast tactical decisions without LLM involvement.

    If a reflex rule fires, its actions are returned immediately and the
    LLM brain layer is skipped for this tick. If no rules fire, returns
    None to hand control to the brain.
    """

    def __init__(self, config: StrategyConfig) -> None:
        self.config = config

    def evaluate(self, state: BattleState) -> Optional[list[Action]]:
        """Evaluate reflex rules against current state.

        Returns a list of actions if a rule fires, or None to defer to brain.
        """
        # Rule 1: Emergency — HP critically low
        actions = self._check_emergency(state)
        if actions is not None:
            return actions

        # Rule 2: DP is capped — auto-deploy a waiting vanguard to spend it
        actions = self._check_dp_overflow(state)
        if actions is not None:
            return actions

        # Rule 3: Skill-ready auto-trigger operators
        actions = self._check_auto_skills(state)
        if actions is not None:
            return actions

        return None

    def _check_emergency(self, state: BattleState) -> Optional[list[Action]]:
        """If HP drops to critical, emit a wait (let brain handle next tick with urgency)."""
        if state.metrics.hp is not None and state.metrics.hp <= self.config.hp_emergency_threshold:
            logger.warning(f"REFLEX: HP critical ({state.metrics.hp})")
            return [WaitAction(reason="HP critical — need brain assessment")]
        return None

    def _check_dp_overflow(self, state: BattleState) -> Optional[list[Action]]:
        """If DP is near max and a cheap vanguard is available, suggest deploying it."""
        if state.metrics.dp is None:
            return None
        if state.metrics.dp < self.config.dp_auto_deploy_threshold:
            return None

        # Find an available vanguard in bar
        for bar_op in state.bar_operators:
            if not bar_op.available:
                continue
            op_info = get_operator(bar_op.name)
            if op_info and op_info.op_class == OperatorClass.VANGUARD:
                # We know DP is high but we don't know *where* to deploy —
                # defer to brain for positioning. Signal the situation instead.
                logger.info(
                    f"REFLEX: DP overflow ({state.metrics.dp}), vanguard {bar_op.name} available"
                )
                return [WaitAction(reason=f"DP high ({state.metrics.dp}), consider deploying")]
        return None

    def _check_auto_skills(self, state: BattleState) -> Optional[list[Action]]:
        """If deployed operators with auto-trigger skills are ready, activate them.

        Note: In the actual game, auto-trigger skills fire automatically.
        This is a placeholder for manual-trigger skills on operators that
        the strategy has previously flagged for auto-activation.
        """
        # For now, no auto-skill rules — this is a hook for future expansion
        return None
