"""Configuration models for AutoArk."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import yaml
from pydantic import BaseModel, Field


class MumuConfig(BaseModel):
    """Mumu Player 12 emulator settings."""

    instance_index: int = 0
    base_port: int = 16384
    port_increment: int = 32

    @property
    def adb_address(self) -> str:
        """Calculate the ADB address for this Mumu instance."""
        port = self.base_port + self.instance_index * self.port_increment
        return f"127.0.0.1:{port}"


class DeviceConfig(BaseModel):
    """ADB device connection settings."""

    adb_path: Optional[str] = None  # Auto-detect if None
    address: Optional[str] = None  # Auto-discover if None
    screencap_methods: int = 0  # 0 = use device default
    input_methods: int = 0  # 0 = use device default
    platform: str = "auto"  # "auto", "windows", "macos", "linux"
    emulator: str = "auto"  # "auto", "mumu", "bluestacks", "generic"
    mumu: MumuConfig = Field(default_factory=MumuConfig)


class MAAConfig(BaseModel):
    """MAA Framework settings."""

    resource_dir: Path = Field(default=Path("resources"))
    user_dir: Path = Field(default=Path(".maa"))
    save_draw: bool = False
    debug_mode: bool = False
    screenshot_target_long_side: int = 1280


class LLMConfig(BaseModel):
    """LLM backend settings."""

    backend: str = "api"  # "api" or "local"
    model: str = "claude-sonnet-4-20250514"
    api_key: Optional[str] = None
    base_url: Optional[str] = None
    local_url: str = "http://localhost:8000/v1"
    temperature: float = 0.3
    max_tokens: int = 1024


class StrategyConfig(BaseModel):
    """Strategy engine settings."""

    decision_interval: float = 2.0  # seconds between decision ticks
    max_retries: int = 3  # LLM call retry limit
    max_history: int = 50  # max turns kept in battle context
    reflex_enabled: bool = True  # enable reflex layer (skip LLM for simple cases)
    dp_auto_deploy_threshold: int = 99  # auto-deploy vanguard when DP >= this
    hp_emergency_threshold: int = 1  # trigger emergency reflex when HP <= this
    dry_run: bool = False  # print actions without executing


class AutoArkConfig(BaseModel):
    """Top-level configuration."""

    device: DeviceConfig = Field(default_factory=DeviceConfig)
    maa: MAAConfig = Field(default_factory=MAAConfig)
    llm: LLMConfig = Field(default_factory=LLMConfig)
    strategy: StrategyConfig = Field(default_factory=StrategyConfig)
    decision_interval: float = 2.0  # seconds between LLM decisions (legacy)

    @classmethod
    def from_yaml(cls, path: str | Path) -> AutoArkConfig:
        """Load config from a YAML file."""
        with open(path) as f:
            data = yaml.safe_load(f) or {}
        return cls.model_validate(data)

    def save_yaml(self, path: str | Path) -> None:
        """Save config to a YAML file."""
        with open(path, "w") as f:
            yaml.dump(self.model_dump(), f, default_flow_style=False)
