"""Tests for data models — serialization, validation, and to_llm_text()."""

from autoark.models import (
    BarOperator,
    BattleMetrics,
    BattleState,
    BoundingBox,
    CCContract,
    CCPreBattleState,
    DeployedOperator,
    Direction,
    EnemyInstance,
    GamePhase,
    GridPosition,
    MapLayout,
    MapTile,
    OperatorClass,
    OperatorInfo,
    Position,
    SkillInfo,
    TileType,
    WaveInfo,
)


class TestGeometry:
    def test_position(self):
        p = Position(x=100, y=200)
        assert p.x == 100
        assert p.y == 200

    def test_grid_position(self):
        g = GridPosition(row=3, col=5)
        assert g.row == 3
        assert g.col == 5

    def test_bounding_box_center(self):
        bb = BoundingBox(x=10, y=20, width=100, height=50)
        center = bb.center
        assert center.x == 60
        assert center.y == 45

    def test_bounding_box_to_roi(self):
        bb = BoundingBox(x=10, y=20, width=100, height=50)
        assert bb.to_roi() == (10, 20, 100, 50)


class TestOperator:
    def test_operator_info(self):
        op = OperatorInfo(
            name="SilverAsh",
            op_class=OperatorClass.GUARD,
            rarity=6,
            deploy_cost=18,
        )
        assert op.name == "SilverAsh"
        assert op.op_class == OperatorClass.GUARD

    def test_deployed_operator(self):
        op = DeployedOperator(
            name="Myrtle",
            grid_position=GridPosition(row=2, col=3),
            direction=Direction.RIGHT,
            skill_active=True,
        )
        assert op.skill_active is True
        assert op.direction == Direction.RIGHT

    def test_bar_operator(self):
        op = BarOperator(name="Surtr", cost=18, available=True, index=0)
        assert op.cost == 18

    def test_skill_info(self):
        s = SkillInfo(name="Truesilver Slash", skill_index=2, sp_cost=70)
        assert s.skill_index == 2


class TestEnemy:
    def test_enemy_instance(self):
        e = EnemyInstance(name="Wraith", hp_ratio=0.5, is_boss=False)
        assert e.hp_ratio == 0.5

    def test_wave_info(self):
        w = WaveInfo(current_wave=2, total_waves=5, kills_current=10, kills_total=30)
        assert w.current_wave == 2
        assert w.kills_total == 30


class TestMapState:
    def test_tile_type_enum(self):
        assert TileType.GROUND == "ground"
        assert TileType.RANGED == "ranged"

    def test_map_layout_get_tile(self):
        tiles = [
            MapTile(position=GridPosition(row=0, col=0), tile_type=TileType.GROUND, is_deployable=True),
            MapTile(position=GridPosition(row=0, col=1), tile_type=TileType.ROAD),
        ]
        layout = MapLayout(name="test", rows=1, cols=2, tiles=tiles)
        assert layout.get_tile(0, 0) is not None
        assert layout.get_tile(0, 0).tile_type == TileType.GROUND
        assert layout.get_tile(9, 9) is None

    def test_deployable_tiles(self):
        tiles = [
            MapTile(position=GridPosition(row=0, col=0), tile_type=TileType.GROUND, is_deployable=True),
            MapTile(position=GridPosition(row=0, col=1), tile_type=TileType.ROAD, is_deployable=False),
            MapTile(position=GridPosition(row=1, col=0), tile_type=TileType.RANGED, is_deployable=True),
        ]
        layout = MapLayout(name="test", rows=2, cols=2, tiles=tiles)
        assert len(layout.deployable_tiles()) == 2


class TestBattleState:
    def test_empty_state(self):
        state = BattleState()
        text = state.to_llm_text()
        assert text == ""

    def test_metrics_only(self):
        state = BattleState(
            metrics=BattleMetrics(dp=20, hp=3, kills_current=5, kills_total=30),
        )
        text = state.to_llm_text()
        assert "DP=20" in text
        assert "HP=3" in text
        assert "Kills=5/30" in text

    def test_full_state(self):
        state = BattleState(
            metrics=BattleMetrics(dp=15, hp=3, kills_current=10, kills_total=40),
            deployed_operators=[
                DeployedOperator(
                    name="SilverAsh",
                    grid_position=GridPosition(row=2, col=3),
                    direction=Direction.RIGHT,
                    skill_active=True,
                ),
                DeployedOperator(
                    name="Myrtle",
                    grid_position=GridPosition(row=1, col=1),
                    direction=Direction.DOWN,
                    hp_ratio=0.7,
                ),
            ],
            bar_operators=[
                BarOperator(name="Surtr", cost=18, available=True, index=0),
                BarOperator(name="Exusiai", cost=13, available=False, index=1),
            ],
            visible_enemies=[
                EnemyInstance(name="Wraith", hp_ratio=0.5),
                EnemyInstance(name="Boss", is_boss=True),
            ],
            wave_info=WaveInfo(current_wave=3, total_waves=5),
            paused=True,
            speed_multiplier=2,
        )
        text = state.to_llm_text()

        assert "DP=15" in text
        assert "PAUSED" in text
        assert "2x" in text
        assert "SilverAsh" in text
        assert "SKILL_ON" in text
        assert "HP=70%" in text
        assert "Bar:" in text
        assert "Surtr(18)" in text
        assert "Exusiai(13)[X]" in text
        assert "Wraith" in text
        assert "BOSS" in text
        assert "Wave 3/5" in text

    def test_serialization_roundtrip(self):
        state = BattleState(
            metrics=BattleMetrics(dp=20, hp=3),
            deployed_operators=[
                DeployedOperator(name="SilverAsh"),
            ],
        )
        json_str = state.model_dump_json()
        restored = BattleState.model_validate_json(json_str)
        assert restored.metrics.dp == 20
        assert len(restored.deployed_operators) == 1


class TestCCState:
    def test_game_phase_enum(self):
        assert GamePhase.BATTLE_ACTIVE == "battle_active"
        assert GamePhase.UNKNOWN == "unknown"

    def test_cc_contract(self):
        c = CCContract(name="ATK Up", risk_level=2, selected=True)
        assert c.risk_level == 2

    def test_cc_pre_battle_to_llm_text(self):
        state = CCPreBattleState(
            map_name="Broken Path",
            total_risk=8,
            selected_contracts=[
                CCContract(name="ATK +50%", risk_level=2, description="All enemies ATK +50%"),
            ],
            available_contracts=[
                CCContract(name="HP Seal", risk_level=1, description="Max HP -1", selected=False),
            ],
        )
        text = state.to_llm_text()
        assert "Broken Path" in text
        assert "Risk Level: 8" in text
        assert "ATK +50%" in text
        assert "HP Seal" in text
