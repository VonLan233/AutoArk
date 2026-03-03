"""Base recognizer interface and shared utilities."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Optional

import numpy as np
from loguru import logger

from autoark.core.maa_manager import MAAManager


class BaseRecognizer(ABC):
    """Abstract base class for game state recognizers."""

    def __init__(self, manager: MAAManager) -> None:
        self.manager = manager

    def _run_ocr(
        self,
        task_name: str,
        roi: Optional[tuple[int, int, int, int]] = None,
    ) -> Optional[str]:
        """Run an OCR pipeline task and return the recognized text."""
        override: dict[str, Any] = {}
        if roi:
            override[task_name] = {
                "recognition": "OCR",
                "expected": ["\\d+"],
                "roi": list(roi),
                "action": "DoNothing",
            }

        try:
            self.manager.run_task(task_name, override or None)
            node = self.manager.get_latest_node(task_name)
            if node and node.recognition and node.recognition.hit:
                text = node.recognition.best_result.text
                logger.debug(f"OCR '{task_name}': {text}")
                return text
        except Exception as e:
            logger.warning(f"OCR '{task_name}' failed: {e}")

        return None

    def _run_template_match(self, task_name: str) -> bool:
        """Run a template matching pipeline task and return whether it matched."""
        try:
            self.manager.run_task(task_name)
            node = self.manager.get_latest_node(task_name)
            if node and node.recognition:
                return node.recognition.hit
        except Exception as e:
            logger.warning(f"Template match '{task_name}' failed: {e}")
        return False

    @abstractmethod
    def recognize(self, image: Optional[np.ndarray] = None) -> Any:
        """Perform recognition and return the result."""
        ...
