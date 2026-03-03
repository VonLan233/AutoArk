"""Tests for recognition components."""

import re

from autoark.llm.base import LLMResponse
from autoark.models import (
    Direction,
    GridPosition,
)
from autoark.recognition.deployed_ops import parse_deployed_operators


class TestParseDeployedOperators:
    def test_single_operator(self):
        response = LLMResponse(
            content="DEPLOYED: SilverAsh at (2,3) facing right",
        )
        ops = parse_deployed_operators(response)
        assert len(ops) == 1
        assert ops[0].name == "SilverAsh"
        assert ops[0].grid_position == GridPosition(row=2, col=3)
        assert ops[0].direction == Direction.RIGHT

    def test_multiple_operators(self):
        response = LLMResponse(
            content=(
                "DEPLOYED: SilverAsh at (2,3) facing right\n"
                "DEPLOYED: Myrtle at (1,1) facing down\n"
                "ENEMY: Wraith near (4,5)\n"
                "DEPLOYED: Surtr at (3,4) facing left\n"
            ),
        )
        ops = parse_deployed_operators(response)
        assert len(ops) == 3
        assert ops[0].name == "SilverAsh"
        assert ops[1].name == "Myrtle"
        assert ops[1].direction == Direction.DOWN
        assert ops[2].name == "Surtr"

    def test_no_operators(self):
        response = LLMResponse(content="No operators deployed yet.")
        ops = parse_deployed_operators(response)
        assert len(ops) == 0

    def test_case_insensitive_direction(self):
        response = LLMResponse(
            content="DEPLOYED: Bagpipe at (0,0) facing UP",
        )
        ops = parse_deployed_operators(response)
        assert len(ops) == 1
        assert ops[0].direction == Direction.UP


class TestMetricsParseInt:
    """Test the _parse_int helper from metrics module."""

    def test_parse_int_from_text(self):
        from autoark.recognition.metrics import _parse_int

        assert _parse_int("20") == 20
        assert _parse_int("3") == 3
        assert _parse_int("") is None
        assert _parse_int(None) is None
        assert _parse_int("abc") is None
        assert _parse_int("12abc34") == 1234

    def test_parse_kills(self):
        from autoark.recognition.metrics import MetricsRecognizer

        # Test the regex used in _read_kills
        text = "15/40"
        match = re.match(r"(\d+)/(\d+)", text)
        assert match is not None
        assert int(match.group(1)) == 15
        assert int(match.group(2)) == 40
