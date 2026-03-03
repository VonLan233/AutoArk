#!/usr/bin/env python3
"""Test OCR recognition on a screenshot region.

Usage:
    python scripts/test_ocr.py                    # OCR the DP region
    python scripts/test_ocr.py 25 645 120 40      # OCR a custom ROI (x y w h)
"""

import sys

from maa.toolkit import Toolkit

from autoark.core.config import AutoArkConfig
from autoark.core.connection import connect
from autoark.core.maa_manager import MAAManager
from autoark.core.screenshot import capture, crop_roi, save_png


def main():
    # Parse optional ROI from command line
    if len(sys.argv) == 5:
        roi = tuple(int(x) for x in sys.argv[1:5])
    else:
        # Default: DP region (may need tuning per resolution)
        roi = (25, 645, 120, 40)

    print("=== AutoArk: Test OCR ===\n")

    Toolkit.init_option("./")

    # Connect
    config = AutoArkConfig()
    controller = connect(config.device)

    # Load MAA resources
    manager = MAAManager(config.maa)
    manager.load_resources()
    manager.bind(controller)

    # Capture and show the ROI
    image = capture(controller)
    cropped = crop_roi(image, roi)
    save_png(cropped, "ocr_region.png")
    print(f"ROI {roi} saved to ocr_region.png")

    # Run OCR via pipeline
    print(f"\nRunning OCR on ROI {roi}...")
    x, y, w, h = roi
    manager.run_task(
        "ReadDP",
        pipeline_override={
            "ReadDP": {
                "recognition": "OCR",
                "expected": ["\\d+"],
                "roi": [x, y, w, h],
                "action": "DoNothing",
            }
        },
    )

    # Read results
    node = manager.get_latest_node("ReadDP")
    if node and node.recognition and node.recognition.hit:
        best = node.recognition.best_result
        print(f"\nOCR Result:")
        print(f"  Text: {best.text}")
        print(f"  Box:  {node.recognition.box}")
        print(f"  Score: {best.score:.3f}")
    else:
        print("\nOCR did not find any matching text in the region.")
        print("Tips:")
        print("  - Make sure the game is in a battle screen")
        print("  - Try adjusting the ROI coordinates")
        print("  - Check ocr_region.png to see what was captured")


if __name__ == "__main__":
    main()
