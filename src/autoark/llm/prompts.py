"""Prompt templates for LLM interactions."""

from __future__ import annotations

from autoark.llm.base import LLMMessage
from autoark.models.battle_state import BattleState
from autoark.models.cc_state import CCPreBattleState

BATTLE_SYSTEM_PROMPT = """\
You are an expert Arknights tactician. You analyze the battlefield and suggest optimal actions.

Rules:
- Prioritize preventing HP leaks over maximizing kill efficiency
- Consider operator deployment cost (DP) before suggesting deployments
- Account for operator skill timing and cooldowns
- When DP is low, suggest holding rather than deploying
- Retreat operators only when strategically necessary (refund DP, redeploy elsewhere)
- Deploy vanguards early for DP generation (Myrtle costs 9 DP)
- Only deploy operators currently shown in the Bar

## Action Format (one per line, no other text)
DEPLOY <operator> at (<row>,<col>) facing <direction>
SKILL <operator>
RETREAT <operator>
WAIT <reason>

Directions: up, down, left, right
Grid: (row,col) where row=0 is top, col=0 is left

## Example
DEPLOY Myrtle at (2,1) facing right
WAIT accumulating DP
"""

CC_CONTRACT_SYSTEM_PROMPT = """\
You are an Arknights Crisis Contract expert. Analyze the available contracts and suggest \
an optimal selection to reach the target risk level.

Considerations:
- Avoid contracts that stack multiplicatively (e.g., ATK up + DEF down)
- Prefer contracts that can be mitigated by squad composition
- HP seal contracts (reduce base HP) are generally safe at lower risk
- Enemy buff contracts are dangerous at high risk levels

Respond with a list of contracts to select, explaining the reasoning for each.
"""


def format_battle_state(state: BattleState) -> str:
    """Format a battle state for inclusion in an LLM prompt."""
    return state.to_llm_text()


def format_cc_state(state: CCPreBattleState) -> str:
    """Format a CC pre-battle state for inclusion in an LLM prompt."""
    return state.to_llm_text()


def build_battle_messages(
    state: BattleState,
    user_instruction: str = "",
) -> list[LLMMessage]:
    """Build a message list for battle analysis."""
    messages = [LLMMessage(role="system", content=BATTLE_SYSTEM_PROMPT)]

    state_text = format_battle_state(state)
    user_content = f"Current battlefield:\n{state_text}"
    if user_instruction:
        user_content += f"\n\nAdditional instruction: {user_instruction}"

    messages.append(LLMMessage(role="user", content=user_content))
    return messages


def build_cc_messages(
    state: CCPreBattleState,
    target_risk: int,
    user_instruction: str = "",
) -> list[LLMMessage]:
    """Build a message list for CC contract selection."""
    messages = [LLMMessage(role="system", content=CC_CONTRACT_SYSTEM_PROMPT)]

    state_text = format_cc_state(state)
    user_content = f"Target risk level: {target_risk}\n\n{state_text}"
    if user_instruction:
        user_content += f"\n\nAdditional instruction: {user_instruction}"

    messages.append(LLMMessage(role="user", content=user_content))
    return messages
