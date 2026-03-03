#!/usr/bin/env python3
"""Verify ADB device discovery and connection."""

from maa.toolkit import Toolkit

from autoark.core.config import DeviceConfig
from autoark.core.connection import connect, discover_devices


def main():
    print("=== AutoArk: Test ADB Connection ===\n")

    Toolkit.init_option("./")

    # Discover devices
    devices = discover_devices()
    if not devices:
        print("\nNo devices found. Make sure an emulator is running.")
        return

    print(f"\nFound {len(devices)} device(s).")
    for i, dev in enumerate(devices):
        print(f"  [{i}] {dev.name}")
        print(f"      Address: {dev.address}")
        print(f"      ADB: {dev.adb_path}")

    # Connect to the first device
    print("\nConnecting to device [0]...")
    config = DeviceConfig()
    controller = connect(config)

    print(f"\nConnection successful!")
    print(f"  UUID: {controller.uuid}")
    print(f"  Resolution: {controller.resolution}")


if __name__ == "__main__":
    main()
