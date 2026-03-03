"""Crisis Contract (CC) state models."""

from __future__ import annotations

from enum import Enum
from typing import Optional

from pydantic import BaseModel


class GamePhase(str, Enum):
    MAIN_MENU = "main_menu"
    MAP_SELECT = "map_select"
    CC_CONTRACT_SELECT = "cc_contract_select"
    SQUAD_SELECT = "squad_select"
    BATTLE_ACTIVE = "battle_active"
    BATTLE_PAUSED = "battle_paused"
    BATTLE_RESULT = "battle_result"
    UNKNOWN = "unknown"


class CCContract(BaseModel):
    """A single Crisis Contract risk modifier."""

    name: str
    risk_level: int = 1
    description: Optional[str] = None
    selected: bool = False
    category: Optional[str] = None  # e.g. "enemy", "environment", "operator"


class CCPreBattleState(BaseModel):
    """State of the CC contract selection screen."""

    map_name: Optional[str] = None
    available_contracts: list[CCContract] = []
    selected_contracts: list[CCContract] = []
    total_risk: int = 0

    def to_llm_text(self) -> str:
        lines: list[str] = []
        if self.map_name:
            lines.append(f"CC Map: {self.map_name}")
        lines.append(f"Risk Level: {self.total_risk}")

        if self.selected_contracts:
            lines.append("Active Contracts:")
            for c in self.selected_contracts:
                lines.append(f"  [{c.risk_level}] {c.name}: {c.description or ''}")

        if self.available_contracts:
            lines.append("Available Contracts:")
            for c in self.available_contracts:
                sel = "*" if c.selected else " "
                lines.append(f"  [{sel}][{c.risk_level}] {c.name}: {c.description or ''}")

        return "\n".join(lines)
