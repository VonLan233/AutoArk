"""Game phase detection via template matching."""

from __future__ import annotations

from typing import Optional

import numpy as np
from loguru import logger

from autoark.models.cc_state import GamePhase
from autoark.recognition.base import BaseRecognizer

# Map pipeline task names to game phases.
# Each task does a template match against a known UI element.
_PHASE_TASKS = {
    "DetectBattleActive": GamePhase.BATTLE_ACTIVE,
    "DetectBattlePaused": GamePhase.BATTLE_PAUSED,
    "DetectBattleResult": GamePhase.BATTLE_RESULT,
    "DetectSquadSelect": GamePhase.SQUAD_SELECT,
    "DetectCCContractSelect": GamePhase.CC_CONTRACT_SELECT,
    "DetectMapSelect": GamePhase.MAP_SELECT,
    "DetectMainMenu": GamePhase.MAIN_MENU,
}


class PhaseDetector(BaseRecognizer):
    """Detect the current game phase using template matching."""

    def recognize(self, image: Optional[np.ndarray] = None) -> GamePhase:
        for task_name, phase in _PHASE_TASKS.items():
            try:
                if self._run_template_match(task_name):
                    logger.info(f"Detected phase: {phase.value}")
                    return phase
            except Exception:
                # Pipeline task may not exist yet — skip
                continue

        logger.debug("Phase detection: UNKNOWN")
        return GamePhase.UNKNOWN
