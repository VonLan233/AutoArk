"""Deployed operator recognizer.

Initial implementation relies on LLM Vision for operator identification.
Template matching can be added later for faster, offline recognition.
"""

from __future__ import annotations

import re

from loguru import logger

from autoark.models.operator import DeployedOperator, Direction
from autoark.models.geometry import GridPosition
from autoark.llm.base import LLMResponse


# Parse lines like: DEPLOYED: SilverAsh at (3,5) facing right
_DEPLOYED_RE = re.compile(
    r"DEPLOYED:\s*(\S+)\s+at\s+\((\d+),\s*(\d+)\)\s+facing\s+(\w+)",
    re.IGNORECASE,
)

_DIR_MAP = {
    "up": Direction.UP,
    "down": Direction.DOWN,
    "left": Direction.LEFT,
    "right": Direction.RIGHT,
}


def parse_deployed_operators(vision_response: LLMResponse) -> list[DeployedOperator]:
    """Parse deployed operator information from LLM vision output."""
    operators: list[DeployedOperator] = []

    for line in vision_response.content.splitlines():
        match = _DEPLOYED_RE.search(line)
        if not match:
            continue

        name = match.group(1)
        row = int(match.group(2))
        col = int(match.group(3))
        dir_str = match.group(4).lower()
        direction = _DIR_MAP.get(dir_str)

        operators.append(
            DeployedOperator(
                name=name,
                grid_position=GridPosition(row=row, col=col),
                direction=direction,
            )
        )

    logger.debug(f"Parsed {len(operators)} deployed operators from vision")
    return operators
