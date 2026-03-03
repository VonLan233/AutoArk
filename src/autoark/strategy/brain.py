"""Conscious layer — LLM-based strategic reasoning with retry and context.

Inspired by AIRI's conscious/brain.ts pattern:
- Builds conversation from BattleContext history
- Calls LLM with exponential backoff on failure
- Parses and validates returned actions
"""

from __future__ import annotations

import asyncio

from loguru import logger

from autoark.core.config import StrategyConfig
from autoark.llm.base import BaseLLMClient
from autoark.models.battle_state import BattleState
from autoark.strategy.actions import Action, WaitAction, parse_actions, validate_actions
from autoark.strategy.context import BattleContext

# Strategy system prompt with strict action format
STRATEGY_SYSTEM_PROMPT = """\
You are an expert Arknights tactician controlling a real-time battle.

## Your Role
Analyze the battlefield state and issue precise actions. You will be called
repeatedly as the battle progresses. Each response should contain ONLY action
lines — no explanation, no commentary.

## Action Format (one per line)
DEPLOY <operator> at (<row>,<col>) facing <direction>
SKILL <operator>
RETREAT <operator>
WAIT <reason>

Directions: up, down, left, right

## Rules
1. Check DP before deploying — if DP < operator cost, WAIT
2. Prevent HP leaks above all else
3. Deploy vanguards early for DP generation
4. Save high-cost operators for when DP is sufficient
5. Activate skills at strategic moments (not immediately)
6. Retreat and redeploy to reposition if needed
7. If unsure, WAIT — doing nothing is better than a bad deploy

## Example Response
DEPLOY Myrtle at (2,1) facing right
WAIT accumulating DP
"""


class StrategyBrain:
    """LLM-based strategic reasoning engine.

    Maintains conversation context across battle turns and calls the LLM
    to produce action plans. Includes exponential backoff retry logic.
    """

    def __init__(
        self,
        llm_client: BaseLLMClient,
        config: StrategyConfig,
        context: BattleContext,
    ) -> None:
        self.llm_client = llm_client
        self.config = config
        self.context = context

    async def decide(self, state: BattleState) -> list[Action]:
        """Make a strategic decision for the current battle state.

        Adds the state to context, calls LLM, parses actions, validates them.
        """
        state_text = state.to_llm_text()

        # Record this turn (actions will be updated after LLM responds)
        turn = self.context.add_turn(state_text, [], "pending")

        # Build messages from context
        messages = self.context.build_messages(STRATEGY_SYSTEM_PROMPT)

        # Call LLM with retry
        response_text = await self._call_with_retry(messages)

        if response_text is None:
            logger.error("LLM failed after all retries, defaulting to WAIT")
            actions: list[Action] = [WaitAction(reason="LLM unavailable")]
            turn.actions = actions
            turn.outcome = "llm_failed"
            return actions

        # Parse and validate actions
        raw_actions = parse_actions(response_text)
        if not raw_actions:
            logger.warning(f"No actions parsed from LLM response:\n{response_text}")
            actions = [WaitAction(reason="no parseable actions")]
            turn.actions = actions
            turn.outcome = "parse_empty"
            return actions

        valid_actions: list[Action] = validate_actions(raw_actions, state)
        if not valid_actions:
            logger.warning("All parsed actions were invalid, defaulting to WAIT")
            valid_actions = [WaitAction(reason="all actions invalid")]

        # Update context with actual actions
        turn.actions = valid_actions
        turn.outcome = "decided"

        return valid_actions

    async def _call_with_retry(self, messages: list) -> str | None:
        """Call LLM with exponential backoff retry."""
        for attempt in range(self.config.max_retries):
            try:
                response = await self.llm_client.complete(messages)
                return response.content
            except Exception as e:
                wait_time = 2**attempt
                logger.warning(
                    f"LLM call failed (attempt {attempt + 1}/{self.config.max_retries}): {e}"
                )
                if attempt < self.config.max_retries - 1:
                    logger.info(f"Retrying in {wait_time}s...")
                    await asyncio.sleep(wait_time)
        return None
