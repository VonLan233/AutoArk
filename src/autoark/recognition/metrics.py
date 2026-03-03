"""Battle metrics recognizer — reads DP, HP, and kill count via OCR."""

from __future__ import annotations

import re
from typing import Optional

import numpy as np
from loguru import logger

from autoark.models.battle_state import BattleMetrics
from autoark.recognition.base import BaseRecognizer


class MetricsRecognizer(BaseRecognizer):
    """Reads numeric battle HUD values using the existing MAA OCR pipeline."""

    def recognize(self, image: Optional[np.ndarray] = None) -> BattleMetrics:
        dp = self._read_dp()
        hp = self._read_hp()
        kills_current, kills_total = self._read_kills()

        metrics = BattleMetrics(
            dp=dp,
            hp=hp,
            kills_current=kills_current,
            kills_total=kills_total,
        )
        logger.debug(f"Metrics: {metrics}")
        return metrics

    def _read_dp(self) -> Optional[int]:
        text = self._run_ocr("ReadDP")
        return _parse_int(text)

    def _read_hp(self) -> Optional[int]:
        text = self._run_ocr("ReadHP")
        return _parse_int(text)

    def _read_kills(self) -> tuple[Optional[int], Optional[int]]:
        text = self._run_ocr("ReadKillCount")
        if not text:
            return None, None

        match = re.match(r"(\d+)/(\d+)", text)
        if match:
            return int(match.group(1)), int(match.group(2))

        val = _parse_int(text)
        return val, None


def _parse_int(text: Optional[str]) -> Optional[int]:
    if not text:
        return None
    # Strip non-digit characters
    digits = re.sub(r"[^\d]", "", text)
    if digits:
        return int(digits)
    return None
