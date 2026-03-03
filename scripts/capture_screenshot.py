#!/usr/bin/env python3
"""Capture a screenshot from the connected device and save as PNG."""

import sys
from pathlib import Path

from maa.toolkit import Toolkit

from autoark.core.config import DeviceConfig
from autoark.core.connection import connect
from autoark.core.screenshot import capture, save_png


def main():
    output = sys.argv[1] if len(sys.argv) > 1 else "screenshot.png"

    print("=== AutoArk: Capture Screenshot ===\n")

    Toolkit.init_option("./")

    config = DeviceConfig()
    controller = connect(config)

    print("Capturing screenshot...")
    image = capture(controller)
    print(f"Image shape: {image.shape} (H x W x C)")

    save_png(image, output)
    print(f"\nSaved to {Path(output).resolve()}")


if __name__ == "__main__":
    main()
