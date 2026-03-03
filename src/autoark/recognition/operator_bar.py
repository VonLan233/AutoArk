"""Operator deployment bar recognizer."""

from __future__ import annotations

import re
from typing import Optional

import numpy as np
from loguru import logger

from autoark.models.operator import BarOperator
from autoark.recognition.base import BaseRecognizer


class OperatorBarRecognizer(BaseRecognizer):
    """Detect operators in the bottom deployment bar and their costs."""

    def recognize(self, image: Optional[np.ndarray] = None) -> list[BarOperator]:
        """Read operator costs from the deployment bar.

        Currently reads the aggregated cost text from ReadOperatorCost pipeline.
        Returns a list with partial BarOperator data (costs only, names require
        vision-based recognition).
        """
        operators: list[BarOperator] = []

        text = self._run_ocr("ReadOperatorCost")
        if not text:
            logger.debug("No operator cost text found in bar")
            return operators

        # ReadOperatorCost scans the full bar region; individual costs
        # are separated by spaces or detected as separate OCR hits.
        cost_values = re.findall(r"\d+", text)

        for i, cost_str in enumerate(cost_values):
            try:
                cost = int(cost_str)
            except ValueError:
                continue
            operators.append(
                BarOperator(
                    name=f"Op{i + 1}",  # placeholder until vision identifies them
                    cost=cost,
                    index=i,
                )
            )

        logger.debug(f"Operator bar: {len(operators)} operators detected")
        return operators
