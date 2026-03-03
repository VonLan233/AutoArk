"""Battle context management — conversation history and token budget."""

from __future__ import annotations

from dataclasses import dataclass, field
from autoark.llm.base import LLMMessage
from autoark.strategy.actions import Action


@dataclass
class TurnRecord:
    """One decision turn in battle history."""

    turn_number: int
    state_text: str
    actions: list[Action]
    outcome: str = ""  # e.g. "executed", "partial", "failed"

    def to_text(self) -> str:
        lines = [f"[Turn {self.turn_number}]"]
        lines.append(self.state_text)
        if self.actions:
            lines.append("Actions:")
            for a in self.actions:
                lines.append(f"  {a}")
        if self.outcome:
            lines.append(f"Result: {self.outcome}")
        return "\n".join(lines)


@dataclass
class BattleContext:
    """Manages LLM conversation history for a single battle.

    Keeps a rolling window of recent turns plus an optional summary
    of older turns to stay within token budget.
    """

    max_history: int = 50
    summary: str = ""
    history: list[TurnRecord] = field(default_factory=list)
    _turn_counter: int = 0

    def add_turn(
        self,
        state_text: str,
        actions: list[Action],
        outcome: str = "",
    ) -> TurnRecord:
        """Record a new decision turn."""
        self._turn_counter += 1
        record = TurnRecord(
            turn_number=self._turn_counter,
            state_text=state_text,
            actions=actions,
            outcome=outcome,
        )
        self.history.append(record)

        if len(self.history) > self.max_history:
            self._compress()

        return record

    def _compress(self) -> None:
        """Archive oldest turns into a text summary."""
        # Keep the most recent half, summarize the rest
        cutpoint = len(self.history) // 2
        old_turns = self.history[:cutpoint]
        self.history = self.history[cutpoint:]

        # Build a compact summary of archived turns
        archived_lines = []
        for t in old_turns:
            action_strs = ", ".join(str(a) for a in t.actions)
            archived_lines.append(
                f"T{t.turn_number}: {action_strs} -> {t.outcome}"
            )

        new_summary = "\n".join(archived_lines)
        if self.summary:
            self.summary = self.summary + "\n" + new_summary
        else:
            self.summary = new_summary

    def build_messages(self, system_prompt: str) -> list[LLMMessage]:
        """Build a complete message list for LLM from history.

        Structure:
          [system] system_prompt
          [user]   summary (if any)
          [user/assistant] alternating history turns
          (the most recent turn's state is the last user message)
        """
        messages = [LLMMessage(role="system", content=system_prompt)]

        # Include summary of old turns
        if self.summary:
            messages.append(LLMMessage(
                role="user",
                content=f"Previous battle history (summarized):\n{self.summary}",
            ))
            messages.append(LLMMessage(
                role="assistant",
                content="Understood, I'll consider the battle history.",
            ))

        # Include recent turns as user/assistant pairs
        for turn in self.history[:-1]:  # all but the latest (which is current)
            messages.append(LLMMessage(
                role="user",
                content=f"[Turn {turn.turn_number}]\n{turn.state_text}",
            ))
            action_text = "\n".join(str(a) for a in turn.actions)
            messages.append(LLMMessage(
                role="assistant",
                content=action_text or "WAIT",
            ))

        # Latest turn state as the current user message
        if self.history:
            latest = self.history[-1]
            messages.append(LLMMessage(
                role="user",
                content=f"[Turn {latest.turn_number}]\n{latest.state_text}",
            ))

        return messages

    def reset(self) -> None:
        """Clear all history for a new battle."""
        self.history.clear()
        self.summary = ""
        self._turn_counter = 0

    @property
    def turn_count(self) -> int:
        return self._turn_counter
