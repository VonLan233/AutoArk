"""AutoArk CLI entry point."""

from __future__ import annotations

import argparse
import asyncio
import sys

from loguru import logger


def main():
    parser = argparse.ArgumentParser(
        prog="autoark",
        description="LLM-driven Arknights automation powered by MAA Framework",
    )
    parser.add_argument(
        "-v", "--verbose", action="store_true", help="Enable debug logging"
    )
    parser.add_argument(
        "-c", "--config", default=None, help="Path to YAML config file"
    )
    subparsers = parser.add_subparsers(dest="command")

    # test-connection
    subparsers.add_parser("test-connection", help="Test ADB device connection")

    # screenshot
    sp_ss = subparsers.add_parser("screenshot", help="Capture a screenshot")
    sp_ss.add_argument("-o", "--output", default="screenshot.png", help="Output path")

    # test-ocr
    sp_ocr = subparsers.add_parser("test-ocr", help="Test OCR on a screen region")
    sp_ocr.add_argument(
        "roi", nargs="*", type=int, help="ROI as x y w h (default: DP region)"
    )

    # detect-phase
    subparsers.add_parser("detect-phase", help="Detect current game phase")

    # battle-state
    subparsers.add_parser("battle-state", help="Capture and display full battle state")

    # test-llm
    sp_llm = subparsers.add_parser("test-llm", help="Test LLM connection")
    sp_llm.add_argument(
        "-p", "--prompt", default="Say hello in one sentence.",
        help="Prompt to send",
    )

    # test-vision
    sp_vision = subparsers.add_parser("test-vision", help="Send screenshot to LLM for analysis")
    sp_vision.add_argument(
        "-p", "--prompt", default="Describe what you see in this game screenshot.",
        help="Vision prompt",
    )

    # battle
    sp_battle = subparsers.add_parser("battle", help="Run automated battle with LLM strategy")
    sp_battle.add_argument(
        "--dry-run", action="store_true",
        help="Print decisions without executing actions",
    )

    args = parser.parse_args()

    if not args.verbose:
        logger.remove()
        logger.add(sys.stderr, level="INFO")

    if args.command is None:
        parser.print_help()
        return

    from autoark.core.config import AutoArkConfig

    config = AutoArkConfig()
    if args.config:
        config = AutoArkConfig.from_yaml(args.config)

    # Commands that don't need MAA
    if args.command == "test-llm":
        _cmd_test_llm(config, args)
        return

    # Commands that need MAA
    from maa.toolkit import Toolkit

    Toolkit.init_option("./")

    if args.command == "test-connection":
        _cmd_test_connection(config)
    elif args.command == "screenshot":
        _cmd_screenshot(config, args)
    elif args.command == "test-ocr":
        _cmd_test_ocr(config, args)
    elif args.command == "detect-phase":
        _cmd_detect_phase(config)
    elif args.command == "battle-state":
        _cmd_battle_state(config)
    elif args.command == "test-vision":
        _cmd_test_vision(config, args)
    elif args.command == "battle":
        _cmd_battle(config, args)


def _cmd_test_connection(config):
    from autoark.core.connection import connect, discover_devices

    discover_devices()
    controller = connect(config.device)
    print(f"Connected! UUID={controller.uuid}, Resolution={controller.resolution}")


def _cmd_screenshot(config, args):
    from autoark.core.connection import connect
    from autoark.core.screenshot import capture, save_png

    controller = connect(config.device)
    image = capture(controller)
    save_png(image, args.output)


def _cmd_test_ocr(config, args):
    from autoark.core.connection import connect
    from autoark.core.maa_manager import MAAManager
    from autoark.core.screenshot import capture, crop_roi, save_png

    controller = connect(config.device)
    manager = MAAManager(config.maa)
    manager.load_resources()
    manager.bind(controller)

    roi = tuple(args.roi) if len(args.roi) == 4 else (25, 645, 120, 40)
    image = capture(controller)
    cropped = crop_roi(image, roi)
    save_png(cropped, "ocr_region.png")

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
    node = manager.get_latest_node("ReadDP")
    if node and node.recognition and node.recognition.hit:
        best = node.recognition.best_result
        print(f"OCR Result: text={best.text}, score={best.score:.3f}")
    else:
        print("OCR: no text found in region. Check the game screen and ROI.")


def _cmd_detect_phase(config):
    from autoark.core.connection import connect
    from autoark.core.maa_manager import MAAManager
    from autoark.recognition.coordinator import RecognitionCoordinator

    controller = connect(config.device)
    manager = MAAManager(config.maa)
    manager.load_resources()
    manager.bind(controller)

    coordinator = RecognitionCoordinator(manager)
    phase = coordinator.detect_phase()
    print(f"Current game phase: {phase.value}")


def _cmd_battle_state(config):
    from autoark.core.connection import connect
    from autoark.core.maa_manager import MAAManager
    from autoark.recognition.coordinator import RecognitionCoordinator

    controller = connect(config.device)
    manager = MAAManager(config.maa)
    manager.load_resources()
    manager.bind(controller)

    coordinator = RecognitionCoordinator(manager)
    state = coordinator.capture_battle_state()

    print("=== Battle State ===")
    print(state.to_llm_text())
    print()
    print("=== Raw ===")
    print(state.model_dump_json(indent=2))


def _cmd_test_llm(config, args):
    from autoark.llm import LLMMessage, create_llm_client

    client = create_llm_client(config.llm)
    messages = [LLMMessage(role="user", content=args.prompt)]

    async def _run():
        response = await client.complete(messages)
        print(f"Model: {response.model}")
        print(f"Response: {response.content}")
        print(f"Tokens: {response.usage_prompt_tokens}+{response.usage_completion_tokens}")

    asyncio.run(_run())


def _cmd_test_vision(config, args):
    from autoark.core.connection import connect
    from autoark.core.screenshot import capture, save_png
    from autoark.llm import LLMMessage, create_llm_client

    controller = connect(config.device)
    image = capture(controller)
    save_png(image, ".maa/tmp/vision_test.png")

    client = create_llm_client(config.llm)

    async def _run():
        response = await client.complete_with_image(
            messages=[],
            image_path=".maa/tmp/vision_test.png",
            prompt=args.prompt,
        )
        print(f"Model: {response.model}")
        print(f"Response: {response.content}")
        print(f"Tokens: {response.usage_prompt_tokens}+{response.usage_completion_tokens}")

    asyncio.run(_run())


def _cmd_battle(config, args):
    from autoark.core.connection import connect
    from autoark.core.maa_manager import MAAManager
    from autoark.llm import create_llm_client
    from autoark.strategy.engine import StrategyEngine

    if args.dry_run:
        config.strategy.dry_run = True

    controller = connect(config.device)
    manager = MAAManager(config.maa)
    manager.load_resources()
    manager.bind(controller)

    llm_client = create_llm_client(config.llm)
    engine = StrategyEngine(config, manager, llm_client)

    print("Starting automated battle...")
    if config.strategy.dry_run:
        print("(DRY RUN — actions will be printed but not executed)")

    async def _run():
        try:
            await engine.run_battle()
        except KeyboardInterrupt:
            engine.stop()
            print("\nBattle stopped by user.")

    asyncio.run(_run())


if __name__ == "__main__":
    main()
