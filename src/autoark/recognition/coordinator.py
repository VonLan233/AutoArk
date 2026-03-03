"""Recognition coordinator — combines all recognizers into a unified state."""

from __future__ import annotations

from typing import Optional

import numpy as np
from loguru import logger

from autoark.core.maa_manager import MAAManager
from autoark.core.screenshot import capture
from autoark.llm.base import BaseLLMClient
from autoark.models.battle_state import BattleState
from autoark.models.cc_state import GamePhase
from autoark.recognition.deployed_ops import parse_deployed_operators
from autoark.recognition.metrics import MetricsRecognizer
from autoark.recognition.operator_bar import OperatorBarRecognizer
from autoark.recognition.phase_detector import PhaseDetector
from autoark.recognition.vision_recognizer import VisionRecognizer


class RecognitionCoordinator:
    """Orchestrates all recognizers to produce a complete BattleState."""

    def __init__(
        self,
        manager: MAAManager,
        llm_client: Optional[BaseLLMClient] = None,
    ) -> None:
        self.manager = manager
        self._metrics = MetricsRecognizer(manager)
        self._phase = PhaseDetector(manager)
        self._bar = OperatorBarRecognizer(manager)
        self._vision: Optional[VisionRecognizer] = None
        if llm_client:
            self._vision = VisionRecognizer(llm_client)

    def detect_phase(self, image: Optional[np.ndarray] = None) -> GamePhase:
        """Quick game phase detection."""
        return self._phase.recognize(image)

    def capture_battle_state(
        self,
        image: Optional[np.ndarray] = None,
    ) -> BattleState:
        """Capture a complete battle state snapshot using OCR recognizers.

        This performs fast, synchronous recognition only (MAA pipeline).
        For deployed operator identification, use capture_battle_state_with_vision().
        """
        if image is None:
            image = capture(self.manager.controller)

        metrics = self._metrics.recognize(image)
        bar_operators = self._bar.recognize(image)

        phase = self._phase.recognize(image)
        paused = phase == GamePhase.BATTLE_PAUSED

        state = BattleState(
            metrics=metrics,
            bar_operators=bar_operators,
            paused=paused,
        )

        logger.info(f"Battle state captured: {metrics}")
        return state

    async def capture_battle_state_with_vision(
        self,
        image: Optional[np.ndarray] = None,
    ) -> BattleState:
        """Capture battle state including LLM vision analysis.

        Combines fast OCR metrics with LLM-based operator/enemy identification.
        """
        if image is None:
            image = capture(self.manager.controller)

        # Fast path: OCR metrics
        state = self.capture_battle_state(image)

        # Slow path: LLM vision for deployed operators
        if self._vision:
            try:
                vision_response = await self._vision.analyze_battle(image)
                deployed = parse_deployed_operators(vision_response)
                state.deployed_operators = deployed
            except Exception as e:
                logger.warning(f"Vision analysis failed: {e}")

        return state
