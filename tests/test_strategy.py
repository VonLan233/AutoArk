"""Tests for the strategy layer: actions, context, reflex, and brain."""

from __future__ import annotations

import pytest

from autoark.core.config import StrategyConfig
from autoark.models.battle_state import BattleMetrics, BattleState
from autoark.models.geometry import GridPosition
from autoark.models.operator import BarOperator, DeployedOperator, Direction, OperatorClass
from autoark.strategy.actions import (
    DeployAction,
    RetreatAction,
    SkillAction,
    WaitAction,
    parse_action_line,
    parse_actions,
    validate_action,
    validate_actions,
)
from autoark.strategy.context import BattleContext
from autoark.strategy.reflex import ReflexManager


# ── Action Parsing ──────────────────────────────────────────────


class TestParseActionLine:
    def test_deploy(self):
        action = parse_action_line("DEPLOY Myrtle at (2,1) facing right")
        assert isinstance(action, DeployAction)
        assert action.operator == "Myrtle"
        assert action.grid_pos == GridPosition(row=2, col=1)
        assert action.direction == Direction.RIGHT

    def test_deploy_case_insensitive(self):
        action = parse_action_line("deploy SilverAsh at (0, 3) facing UP")
        assert isinstance(action, DeployAction)
        assert action.operator == "SilverAsh"
        assert action.direction == Direction.UP

    def test_skill(self):
        action = parse_action_line("SKILL Eyjafjalla")
        assert isinstance(action, SkillAction)
        assert action.operator == "Eyjafjalla"

    def test_retreat(self):
        action = parse_action_line("RETREAT Myrtle")
        assert isinstance(action, RetreatAction)
        assert action.operator == "Myrtle"

    def test_wait_with_reason(self):
        action = parse_action_line("WAIT accumulating DP")
        assert isinstance(action, WaitAction)
        assert action.reason == "accumulating DP"

    def test_wait_no_reason(self):
        action = parse_action_line("WAIT")
        assert isinstance(action, WaitAction)
        assert action.reason == ""

    def test_invalid_line(self):
        assert parse_action_line("This is not an action") is None

    def test_empty_line(self):
        assert parse_action_line("") is None
        assert parse_action_line("   ") is None

    def test_invalid_direction(self):
        assert parse_action_line("DEPLOY Myrtle at (2,1) facing diagonal") is None


class TestParseActions:
    def test_multiline(self):
        text = """\
DEPLOY Myrtle at (2,1) facing right
WAIT accumulating DP
SKILL Myrtle
Some explanation text that should be ignored
RETREAT Myrtle
"""
        actions = parse_actions(text)
        assert len(actions) == 4
        assert isinstance(actions[0], DeployAction)
        assert isinstance(actions[1], WaitAction)
        assert isinstance(actions[2], SkillAction)
        assert isinstance(actions[3], RetreatAction)

    def test_empty_text(self):
        assert parse_actions("") == []

    def test_no_valid_actions(self):
        assert parse_actions("Just some text\nNo actions here\n") == []


# ── Action Validation ───────────────────────────────────────────


def _make_state(**kwargs) -> BattleState:
    """Helper to build a BattleState with overrides."""
    defaults = {
        "metrics": BattleMetrics(dp=50, hp=3),
        "bar_operators": [
            BarOperator(name="Myrtle", cost=9, available=True, index=0),
            BarOperator(name="SilverAsh", cost=18, available=True, index=1),
        ],
        "deployed_operators": [
            DeployedOperator(
                name="Thorns",
                grid_position=GridPosition(row=1, col=2),
            ),
        ],
    }
    defaults.update(kwargs)
    return BattleState(**defaults)


class TestValidateAction:
    def test_deploy_valid(self):
        state = _make_state()
        action = DeployAction("Myrtle", GridPosition(row=2, col=1), Direction.RIGHT)
        ok, reason = validate_action(action, state)
        assert ok, reason

    def test_deploy_not_in_bar(self):
        state = _make_state()
        action = DeployAction("Surtr", GridPosition(row=2, col=1), Direction.RIGHT)
        ok, reason = validate_action(action, state)
        assert not ok
        assert "not in deployment bar" in reason

    def test_deploy_not_enough_dp(self):
        state = _make_state(metrics=BattleMetrics(dp=5, hp=3))
        action = DeployAction("Myrtle", GridPosition(row=2, col=1), Direction.RIGHT)
        ok, reason = validate_action(action, state)
        assert not ok
        assert "Not enough DP" in reason

    def test_deploy_tile_occupied(self):
        state = _make_state()
        action = DeployAction("Myrtle", GridPosition(row=1, col=2), Direction.RIGHT)
        ok, reason = validate_action(action, state)
        assert not ok
        assert "occupied" in reason

    def test_skill_valid(self):
        state = _make_state()
        action = SkillAction("Thorns")
        ok, _ = validate_action(action, state)
        assert ok

    def test_skill_not_deployed(self):
        state = _make_state()
        action = SkillAction("Myrtle")
        ok, reason = validate_action(action, state)
        assert not ok
        assert "not deployed" in reason

    def test_retreat_valid(self):
        state = _make_state()
        action = RetreatAction("Thorns")
        ok, _ = validate_action(action, state)
        assert ok

    def test_retreat_not_deployed(self):
        state = _make_state()
        action = RetreatAction("Bagpipe")
        ok, reason = validate_action(action, state)
        assert not ok
        assert "not deployed" in reason

    def test_wait_always_valid(self):
        state = _make_state()
        ok, _ = validate_action(WaitAction("test"), state)
        assert ok


class TestValidateActions:
    def test_filters_invalid(self):
        state = _make_state()
        actions = [
            DeployAction("Myrtle", GridPosition(row=2, col=1), Direction.RIGHT),  # valid
            SkillAction("Myrtle"),  # invalid (not deployed)
            WaitAction("ok"),  # valid
        ]
        valid = validate_actions(actions, state)
        assert len(valid) == 2
        assert isinstance(valid[0], DeployAction)
        assert isinstance(valid[1], WaitAction)


# ── Action String Representation ────────────────────────────────


class TestActionStr:
    def test_deploy_str(self):
        a = DeployAction("Myrtle", GridPosition(row=2, col=1), Direction.RIGHT)
        assert str(a) == "DEPLOY Myrtle at (2,1) facing right"

    def test_skill_str(self):
        assert str(SkillAction("Thorns")) == "SKILL Thorns"

    def test_retreat_str(self):
        assert str(RetreatAction("Myrtle")) == "RETREAT Myrtle"

    def test_wait_str(self):
        assert str(WaitAction("resting")) == "WAIT resting"
        assert str(WaitAction()) == "WAIT"

    def test_roundtrip(self):
        """Verify that str(action) can be parsed back."""
        original = DeployAction("Myrtle", GridPosition(row=2, col=1), Direction.RIGHT)
        parsed = parse_action_line(str(original))
        assert isinstance(parsed, DeployAction)
        assert parsed.operator == original.operator
        assert parsed.grid_pos == original.grid_pos
        assert parsed.direction == original.direction


# ── Battle Context ──────────────────────────────────────────────


class TestBattleContext:
    def test_add_turn(self):
        ctx = BattleContext(max_history=10)
        turn = ctx.add_turn("HUD: DP=50", [WaitAction("test")], "ok")
        assert turn.turn_number == 1
        assert ctx.turn_count == 1
        assert len(ctx.history) == 1

    def test_compression(self):
        ctx = BattleContext(max_history=4)
        for i in range(6):
            ctx.add_turn(f"state {i}", [WaitAction(f"turn {i}")], "ok")

        # After 6 turns with max_history=4, compression should have fired
        assert len(ctx.history) <= 4
        assert ctx.summary != ""
        assert ctx.turn_count == 6

    def test_build_messages(self):
        ctx = BattleContext()
        ctx.add_turn("HUD: DP=50", [WaitAction("resting")], "ok")
        ctx.add_turn("HUD: DP=60", [], "pending")

        msgs = ctx.build_messages("You are a tactician.")
        assert msgs[0].role == "system"
        assert msgs[0].content == "You are a tactician."
        # First turn as user + assistant pair
        assert msgs[1].role == "user"
        assert "Turn 1" in msgs[1].content
        assert msgs[2].role == "assistant"
        # Second turn as latest user message
        assert msgs[3].role == "user"
        assert "Turn 2" in msgs[3].content

    def test_build_messages_with_summary(self):
        ctx = BattleContext(max_history=4)
        for i in range(6):
            ctx.add_turn(f"state {i}", [WaitAction(f"t{i}")], "ok")
        ctx.add_turn("current", [], "pending")

        msgs = ctx.build_messages("system prompt")
        # Should have summary message
        has_summary = any("summarized" in m.content.lower() for m in msgs if m.role == "user")
        assert has_summary

    def test_reset(self):
        ctx = BattleContext()
        ctx.add_turn("state", [], "ok")
        ctx.reset()
        assert ctx.turn_count == 0
        assert ctx.history == []
        assert ctx.summary == ""


# ── Reflex Manager ──────────────────────────────────────────────


class TestReflexManager:
    def test_no_fire_normal_state(self):
        reflex = ReflexManager(StrategyConfig())
        state = _make_state()
        result = reflex.evaluate(state)
        assert result is None  # should defer to brain

    def test_fire_hp_critical(self):
        reflex = ReflexManager(StrategyConfig(hp_emergency_threshold=1))
        state = _make_state(metrics=BattleMetrics(dp=50, hp=1))
        result = reflex.evaluate(state)
        assert result is not None
        assert len(result) == 1
        assert isinstance(result[0], WaitAction)
        assert "critical" in result[0].reason.lower()

    def test_fire_dp_overflow(self):
        reflex = ReflexManager(StrategyConfig(dp_auto_deploy_threshold=99))
        state = _make_state(
            metrics=BattleMetrics(dp=99, hp=3),
            bar_operators=[
                BarOperator(
                    name="Myrtle",
                    op_class=OperatorClass.VANGUARD,
                    cost=9,
                    available=True,
                    index=0,
                ),
            ],
        )
        result = reflex.evaluate(state)
        assert result is not None
        assert isinstance(result[0], WaitAction)
        assert "DP" in result[0].reason

    def test_no_fire_dp_below_threshold(self):
        reflex = ReflexManager(StrategyConfig(dp_auto_deploy_threshold=99))
        state = _make_state(metrics=BattleMetrics(dp=50, hp=3))
        result = reflex.evaluate(state)
        assert result is None

    def test_disabled(self):
        """Reflex layer is bypassed by the engine when disabled, but evaluate itself works."""
        reflex = ReflexManager(StrategyConfig(reflex_enabled=False))
        state = _make_state(metrics=BattleMetrics(dp=50, hp=1))
        # Even with HP=1, if called, it fires (engine skips calling it when disabled)
        result = reflex.evaluate(state)
        assert result is not None
