"""Vision-based recognizer using multimodal LLM."""

from __future__ import annotations

from pathlib import Path
import numpy as np
from loguru import logger

from autoark.core.screenshot import save_png
from autoark.llm.base import BaseLLMClient, LLMMessage, LLMResponse

VISION_ANALYZE_PROMPT = """\
Analyze this Arknights battle screenshot. Identify:
1. Deployed operators: name, approximate grid position, facing direction
2. Visible enemies: type, approximate position, whether boss
3. UI state: is the game paused? Speed setting?

Be concise. Use this format:
DEPLOYED: <name> at (<row>,<col>) facing <dir>
ENEMY: <type> near (<row>,<col>) [BOSS if applicable]
STATE: paused=<yes/no> speed=<1x/2x>
"""

CC_CONTRACT_PROMPT = """\
Analyze this Arknights Crisis Contract screen. List all visible contracts:
CONTRACT: <name> | risk=<level> | <description> | selected=<yes/no>
"""


class VisionRecognizer:
    """Uses multimodal LLM for complex scene understanding."""

    def __init__(self, client: BaseLLMClient) -> None:
        self._client = client

    async def analyze_battle(
        self,
        image: np.ndarray,
        system_prompt: str = "",
    ) -> LLMResponse:
        """Send a battle screenshot to the LLM for visual analysis."""
        tmp_path = Path(".maa/tmp/vision_input.png")
        save_png(image, tmp_path)

        messages = []
        if system_prompt:
            messages.append(LLMMessage(role="system", content=system_prompt))

        response = await self._client.complete_with_image(
            messages=messages,
            image_path=tmp_path,
            prompt=VISION_ANALYZE_PROMPT,
        )
        logger.debug(f"Vision analysis: {len(response.content)} chars")
        return response

    async def analyze_cc_contracts(
        self,
        image: np.ndarray,
    ) -> LLMResponse:
        """Send a CC contract screen to the LLM for contract reading."""
        tmp_path = Path(".maa/tmp/cc_input.png")
        save_png(image, tmp_path)

        response = await self._client.complete_with_image(
            messages=[],
            image_path=tmp_path,
            prompt=CC_CONTRACT_PROMPT,
        )
        logger.debug(f"CC contract analysis: {len(response.content)} chars")
        return response

    async def describe_scene(
        self,
        image: np.ndarray,
        prompt: str,
    ) -> str:
        """General-purpose scene description."""
        tmp_path = Path(".maa/tmp/scene_input.png")
        save_png(image, tmp_path)

        response = await self._client.complete_with_image(
            messages=[],
            image_path=tmp_path,
            prompt=prompt,
        )
        return response.content
