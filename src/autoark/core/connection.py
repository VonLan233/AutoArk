"""ADB device discovery and connection."""

from __future__ import annotations

import platform

from loguru import logger
from maa.controller import AdbController
from maa.toolkit import Toolkit

from autoark.core.config import DeviceConfig


def _detect_platform() -> str:
    """Detect the current operating system."""
    system = platform.system().lower()
    if system == "windows":
        return "windows"
    elif system == "darwin":
        return "macos"
    elif system == "linux":
        return "linux"
    return "unknown"


def _get_mumu_address(config: DeviceConfig) -> str:
    """Calculate the ADB address for a Mumu Player instance."""
    address = config.mumu.adb_address
    logger.info(f"Mumu Player instance {config.mumu.instance_index} -> {address}")
    return address


def discover_devices() -> list:
    """Discover all ADB devices using MAA Toolkit."""
    logger.info("Scanning for ADB devices...")
    devices = Toolkit.find_adb_devices()
    if not devices:
        logger.warning("No ADB devices found")
    else:
        for i, dev in enumerate(devices):
            logger.info(f"  [{i}] {dev.name} @ {dev.address} (adb: {dev.adb_path})")
    return devices


def connect(config: DeviceConfig) -> AdbController:
    """Connect to an ADB device.

    Connection priority:
    1. Explicit address in config
    2. Emulator-specific auto-detection (e.g. Mumu on Windows)
    3. MAA auto-discovery (fallback)
    """
    resolved_platform = config.platform
    if resolved_platform == "auto":
        resolved_platform = _detect_platform()
    logger.debug(f"Platform: {resolved_platform}")

    if config.address:
        # Explicit address takes priority
        logger.info(f"Connecting to specified device: {config.address}")
        adb_path = config.adb_path or "adb"
        controller = AdbController(
            adb_path=adb_path,
            address=config.address,
            screencap_methods=config.screencap_methods or 0,
            input_methods=config.input_methods or 0,
        )
    elif (
        resolved_platform == "windows"
        and config.emulator in ("auto", "mumu")
    ):
        # Try Mumu auto-detection on Windows
        address = _get_mumu_address(config)
        adb_path = config.adb_path or "adb"
        logger.info(f"Trying Mumu Player at {address}")
        controller = AdbController(
            adb_path=adb_path,
            address=address,
            screencap_methods=config.screencap_methods or 0,
            input_methods=config.input_methods or 0,
        )
        try:
            controller.post_connection().wait()
            if controller.connected:
                logger.info(f"Connected to Mumu Player! UUID: {controller.uuid}")
                return controller
        except Exception:
            logger.warning("Mumu auto-detection failed, falling back to MAA discovery")

        # Fall through to auto-discovery
        devices = discover_devices()
        if not devices:
            raise RuntimeError(
                "No ADB device found. Start Mumu Player or set device.address in config."
            )
        device = devices[0]
        logger.info(f"Using device: {device.name} @ {device.address}")
        controller = AdbController(
            adb_path=device.adb_path,
            address=device.address,
            screencap_methods=device.screencap_methods,
            input_methods=device.input_methods,
            config=device.config,
        )
    else:
        # Standard MAA auto-discovery
        devices = discover_devices()
        if not devices:
            raise RuntimeError(
                "No ADB device found. Start an emulator or connect a device, "
                "then retry. You can also set device.address in config."
            )
        device = devices[0]
        logger.info(f"Using device: {device.name} @ {device.address}")
        controller = AdbController(
            adb_path=device.adb_path,
            address=device.address,
            screencap_methods=device.screencap_methods,
            input_methods=device.input_methods,
            config=device.config,
        )

    logger.info("Connecting...")
    controller.post_connection().wait()

    if not controller.connected:
        raise RuntimeError("Failed to connect to device")

    logger.info(f"Connected! UUID: {controller.uuid}")
    return controller
