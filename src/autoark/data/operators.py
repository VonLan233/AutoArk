"""Operator database — static data for commonly used CC operators."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from autoark.models.operator import OperatorClass, OperatorInfo, SkillInfo

# Hardcoded database of commonly used Crisis Contract operators.
# This will be replaced by a data-driven approach (JSON/YAML) in the future.
OPERATOR_DB: dict[str, OperatorInfo] = {
    "SilverAsh": OperatorInfo(
        name="SilverAsh",
        op_class=OperatorClass.GUARD,
        rarity=6,
        deploy_cost=18,
        skills=[
            SkillInfo(name="Power Strike γ", skill_index=0, sp_cost=4),
            SkillInfo(name="Attack Range Up", skill_index=1, sp_cost=30),
            SkillInfo(name="Truesilver Slash", skill_index=2, sp_cost=70),
        ],
        is_ranged=False,
    ),
    "Eyjafjalla": OperatorInfo(
        name="Eyjafjalla",
        op_class=OperatorClass.CASTER,
        rarity=6,
        deploy_cost=24,
        skills=[
            SkillInfo(name="Fire Blast", skill_index=0, sp_cost=4),
            SkillInfo(name="Ignition", skill_index=1, sp_cost=30, auto_trigger=True),
            SkillInfo(name="Volcano", skill_index=2, sp_cost=80),
        ],
        is_ranged=True,
    ),
    "Saria": OperatorInfo(
        name="Saria",
        op_class=OperatorClass.DEFENDER,
        rarity=6,
        deploy_cost=24,
        skills=[
            SkillInfo(name="First Aid", skill_index=0, sp_cost=4, auto_trigger=True),
            SkillInfo(name="Medical Shield", skill_index=1, sp_cost=25),
            SkillInfo(name="Calcification", skill_index=2, sp_cost=30),
        ],
        is_ranged=False,
    ),
    "Myrtle": OperatorInfo(
        name="Myrtle",
        op_class=OperatorClass.VANGUARD,
        rarity=4,
        deploy_cost=9,
        skills=[
            SkillInfo(name="Support β", skill_index=0, sp_cost=14),
            SkillInfo(name="Support γ", skill_index=1, sp_cost=18),
        ],
        is_ranged=False,
    ),
    "Surtr": OperatorInfo(
        name="Surtr",
        op_class=OperatorClass.GUARD,
        rarity=6,
        deploy_cost=18,
        skills=[
            SkillInfo(name="Laevatein", skill_index=0, sp_cost=4),
            SkillInfo(name="Twilight", skill_index=1, sp_cost=25),
            SkillInfo(name="Twilight Destroyer", skill_index=2, sp_cost=15),
        ],
        is_ranged=False,
    ),
    "Exusiai": OperatorInfo(
        name="Exusiai",
        op_class=OperatorClass.SNIPER,
        rarity=6,
        deploy_cost=13,
        skills=[
            SkillInfo(name="Charge α", skill_index=0, sp_cost=5, auto_trigger=True),
            SkillInfo(name="Charge β", skill_index=1, sp_cost=20, auto_trigger=True),
            SkillInfo(name="Overloading", skill_index=2, sp_cost=30, auto_trigger=True),
        ],
        is_ranged=True,
    ),
    "Thorns": OperatorInfo(
        name="Thorns",
        op_class=OperatorClass.GUARD,
        rarity=6,
        deploy_cost=17,
        skills=[
            SkillInfo(name="Destreza", skill_index=0, sp_cost=4),
            SkillInfo(name="Reflection", skill_index=1, sp_cost=25),
            SkillInfo(name="Destreza Command", skill_index=2, sp_cost=20),
        ],
        is_ranged=False,
    ),
    "Bagpipe": OperatorInfo(
        name="Bagpipe",
        op_class=OperatorClass.VANGUARD,
        rarity=6,
        deploy_cost=13,
        skills=[
            SkillInfo(name="Charge", skill_index=0, sp_cost=5),
            SkillInfo(name="Burning Sun", skill_index=1, sp_cost=20),
            SkillInfo(name="High Voltage", skill_index=2, sp_cost=20),
        ],
        is_ranged=False,
    ),
    "Mudrock": OperatorInfo(
        name="Mudrock",
        op_class=OperatorClass.DEFENDER,
        rarity=6,
        deploy_cost=31,
        skills=[
            SkillInfo(name="Ward of the Fertile Soil", skill_index=0, sp_cost=9, auto_trigger=True),
            SkillInfo(name="Crag Splitter", skill_index=1, sp_cost=15),
            SkillInfo(name="Bloodline of Desecrated Earth", skill_index=2, sp_cost=25),
        ],
        is_ranged=False,
    ),
    "Angelina": OperatorInfo(
        name="Angelina",
        op_class=OperatorClass.SUPPORTER,
        rarity=6,
        deploy_cost=17,
        skills=[
            SkillInfo(name="Chain Caster", skill_index=0, sp_cost=3, auto_trigger=True),
            SkillInfo(name="Arcane Staff - Anti-Gravity", skill_index=1, sp_cost=45),
            SkillInfo(name="Arcane Staff - Meteorite", skill_index=2, sp_cost=70),
        ],
        is_ranged=True,
    ),
}


def get_operator(name: str) -> Optional[OperatorInfo]:
    """Look up an operator by name (case-insensitive)."""
    # Exact match first
    if name in OPERATOR_DB:
        return OPERATOR_DB[name]
    # Case-insensitive fallback
    name_lower = name.lower()
    for key, op in OPERATOR_DB.items():
        if key.lower() == name_lower:
            return op
    return None


def load_operator_db(path: str | Path) -> dict[str, OperatorInfo]:
    """Load operator data from a JSON file (future expansion)."""
    import json

    with open(path) as f:
        data = json.load(f)

    db: dict[str, OperatorInfo] = {}
    for name, op_data in data.items():
        db[name] = OperatorInfo.model_validate(op_data)
    return db
