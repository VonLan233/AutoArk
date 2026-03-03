"""Strategy engine — main battle loop orchestrating all cognitive layers.

Inspired by AIRI's cognitive-engine.ts pattern:
  Perception (recognition/) → Reflex → Brain (LLM) → Executor
"""

from __future__ import annotations

import asyncio

from loguru import logger

from autoark.core.config import AutoArkConfig
from autoark.core.maa_manager import MAAManager
from autoark.llm.base import BaseLLMClient
from autoark.recognition.coordinator import RecognitionCoordinator
from autoark.strategy.actions import Action
from autoark.strategy.brain import StrategyBrain
from autoark.strategy.context import BattleContext
from autoark.strategy.executor import ActionExecutor
from autoark.strategy.reflex import ReflexManager


class StrategyEngine:
    """Orchestrates the four-layer cognitive loop for automated battle.

    Layer A: Perception  — RecognitionCoordinator (already built in Phase 2)
    Layer B: Reflex      — ReflexManager (fast rule-based bypass)
    Layer C: Conscious   — StrategyBrain (LLM reasoning)
    Layer D: Action      — ActionExecutor (MAA click/swipe)
    """

    def __init__(
        self,
        config: AutoArkConfig,
        manager: MAAManager,
        llm_client: BaseLLMClient,
    ) -> None:
        self.config = config
        strategy_cfg = config.strategy

        # Layer A: Perception
        self.coordinator = RecognitionCoordinator(manager, llm_client)

        # Layer B: Reflex
        self.reflex = ReflexManager(strategy_cfg)

        # Layer C: Conscious
        self.context = BattleContext(max_history=strategy_cfg.max_history)
        self.brain = StrategyBrain(llm_client, strategy_cfg, self.context)

        # Layer D: Action
        self.executor = ActionExecutor(manager)

        self._running = False

    async def run_battle(self) -> None:
        """Main battle loop. Runs until stopped or battle ends."""
        self._running = True
        tick = 0
        interval = self.config.strategy.decision_interval
        dry_run = self.config.strategy.dry_run

        logger.info(f"Starting battle loop (interval={interval}s, dry_run={dry_run})")

        while self._running:
            tick += 1
            logger.info(f"--- Tick {tick} ---")

            try:
                await self._tick(dry_run)
            except Exception as e:
                logger.error(f"Tick {tick} error: {e}")

            await asyncio.sleep(interval)

    async def _tick(self, dry_run: bool) -> None:
        """Execute one decision cycle."""
        # Layer A: Capture state
        state = self.coordinator.capture_battle_state()
        logger.info(f"State: {state.to_llm_text()}")

        # Check for battle end
        if state.metrics.hp is not None and state.metrics.hp <= 0:
            logger.info("Battle lost (HP=0), stopping")
            self.stop()
            return

        # Layer B: Reflex check
        actions: list[Action] = []
        if self.config.strategy.reflex_enabled:
            reflex_result = self.reflex.evaluate(state)
            if reflex_result is not None:
                actions = reflex_result
                logger.info(f"Reflex fired: {[str(a) for a in actions]}")

        # Layer C: Brain (if reflex didn't fire)
        if not actions:
            actions = await self.brain.decide(state)
            logger.info(f"Brain decided: {[str(a) for a in actions]}")

        # Layer D: Execute
        if dry_run:
            for a in actions:
                logger.info(f"[DRY RUN] Would execute: {a}")
        else:
            outcomes = await self.executor.execute(actions, state)
            for outcome in outcomes:
                logger.info(f"Executed: {outcome}")

    def stop(self) -> None:
        """Signal the battle loop to stop."""
        self._running = False
        logger.info("Battle loop stop requested")
