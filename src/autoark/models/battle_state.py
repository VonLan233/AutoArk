"""Complete battle state representation."""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel

from autoark.models.enemy import EnemyInstance, WaveInfo
from autoark.models.map_state import MapLayout
from autoark.models.operator import BarOperator, DeployedOperator


class BattleMetrics(BaseModel):
    """Numeric values read via OCR from the battle HUD."""

    dp: Optional[int] = None
    hp: Optional[int] = None
    kills_current: Optional[int] = None
    kills_total: Optional[int] = None


class BattleState(BaseModel):
    """Complete snapshot of the battlefield at a point in time."""

    metrics: BattleMetrics = BattleMetrics()
    deployed_operators: list[DeployedOperator] = []
    bar_operators: list[BarOperator] = []
    visible_enemies: list[EnemyInstance] = []
    wave_info: Optional[WaveInfo] = None
    map_layout: Optional[MapLayout] = None
    paused: bool = False
    speed_multiplier: int = 1
    screenshot_path: Optional[str] = None

    def to_llm_text(self) -> str:
        """Serialize battle state to compact text for LLM consumption.

        Uses a terse format to minimize token usage while preserving
        all strategically relevant information.
        """
        lines: list[str] = []

        # Metrics
        m = self.metrics
        parts = []
        if m.dp is not None:
            parts.append(f"DP={m.dp}")
        if m.hp is not None:
            parts.append(f"HP={m.hp}")
        if m.kills_current is not None:
            kill_str = str(m.kills_current)
            if m.kills_total is not None:
                kill_str += f"/{m.kills_total}"
            parts.append(f"Kills={kill_str}")
        if parts:
            lines.append("HUD: " + " | ".join(parts))

        # State flags
        flags = []
        if self.paused:
            flags.append("PAUSED")
        if self.speed_multiplier != 1:
            flags.append(f"{self.speed_multiplier}x")
        if flags:
            lines.append("State: " + " ".join(flags))

        # Deployed operators
        if self.deployed_operators:
            lines.append(f"Deployed ({len(self.deployed_operators)}):")
            for op in self.deployed_operators:
                op_parts = [f"  {op.name}"]
                if op.grid_position:
                    op_parts.append(f"@({op.grid_position.row},{op.grid_position.col})")
                if op.direction:
                    op_parts.append(f"facing={op.direction.value}")
                if op.skill_active:
                    op_parts.append("SKILL_ON")
                if op.hp_ratio < 1.0:
                    op_parts.append(f"HP={op.hp_ratio:.0%}")
                lines.append(" ".join(op_parts))

        # Bar operators
        if self.bar_operators:
            bar_items = []
            for op in self.bar_operators:
                item = op.name
                if op.cost is not None:
                    item += f"({op.cost})"
                if not op.available:
                    item += "[X]"
                bar_items.append(item)
            lines.append("Bar: " + ", ".join(bar_items))

        # Visible enemies
        if self.visible_enemies:
            lines.append(f"Enemies ({len(self.visible_enemies)}):")
            for e in self.visible_enemies:
                e_parts = [f"  {e.name or '?'}"]
                if e.is_boss:
                    e_parts.append("BOSS")
                if e.hp_ratio < 1.0:
                    e_parts.append(f"HP={e.hp_ratio:.0%}")
                lines.append(" ".join(e_parts))

        # Wave info
        if self.wave_info:
            w = self.wave_info
            wave_str = f"Wave {w.current_wave}"
            if w.total_waves:
                wave_str += f"/{w.total_waves}"
            lines.append(wave_str)

        # Map
        if self.map_layout:
            lines.append(f"Map: {self.map_layout.name} ({self.map_layout.rows}x{self.map_layout.cols})")

        return "\n".join(lines)
