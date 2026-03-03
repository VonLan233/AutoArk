"""Screenshot capture and image utilities."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from loguru import logger
from maa.controller import AdbController
from PIL import Image


def capture(controller: AdbController) -> np.ndarray:
    """Take a screenshot and return it as a numpy BGR array."""
    image = controller.post_screencap().wait().get()
    if image is None:
        raise RuntimeError("Failed to capture screenshot")
    logger.debug(f"Screenshot captured: {image.shape}")
    return image


def crop_roi(image: np.ndarray, roi: tuple[int, int, int, int]) -> np.ndarray:
    """Crop a region of interest from an image.

    Args:
        image: BGR numpy array.
        roi: (x, y, width, height) region to extract.
    """
    x, y, w, h = roi
    return image[y : y + h, x : x + w]


def save_png(image: np.ndarray, path: str | Path) -> None:
    """Save a BGR numpy array as a PNG file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    # Convert BGR -> RGB for Pillow
    rgb = image[:, :, ::-1]
    Image.fromarray(rgb).save(str(path))
    logger.info(f"Screenshot saved to {path}")


def bgr_to_rgb(image: np.ndarray) -> np.ndarray:
    """Convert BGR image to RGB."""
    return image[:, :, ::-1]
