import pytest

from core.models import ArenaState, BossPersona, DuelConfig, JudgeResult, MaskLevel, Message


def test_boss_persona_enum():
    assert BossPersona.TECH_GEEK.value == "tech_geek"
    assert BossPersona.BUSINESS_PRAGMATIC.value == "business_pragmatic"
    assert BossPersona.PRESSURE_TESTER.value == "pressure_tester"


def test_mask_level_enum():
    assert MaskLevel.HONEST.value == "honest"
    assert MaskLevel.MODERATE.value == "moderate"
    assert MaskLevel.EXPERT.value == "expert"


def test_arena_state_enum():
    assert ArenaState.IDLE.value == "idle"
    assert ArenaState.FIGHTING.value == "fighting"
    assert ArenaState.FINISHED.value == "finished"


def test_duel_config_defaults():
    config = DuelConfig()
    assert config.boss_persona == BossPersona.TECH_GEEK
    assert config.pressure_level == 5
    assert config.mask_level == MaskLevel.HONEST
    assert config.resume_text == ""
    assert config.max_rounds == 5


def test_duel_config_custom():
    config = DuelConfig(
        boss_persona=BossPersona.PRESSURE_TESTER,
        pressure_level=8,
        mask_level=MaskLevel.EXPERT,
        resume_text="测试简历",
        max_rounds=3,
    )
    assert config.boss_persona == BossPersona.PRESSURE_TESTER
    assert config.pressure_level == 8
    assert config.mask_level == MaskLevel.EXPERT
    assert config.resume_text == "测试简历"
    assert config.max_rounds == 3


def test_message_creation():
    msg = Message(role="boss", content="你好", timestamp=123.0)
    assert msg.role == "boss"
    assert msg.content == "你好"
    assert msg.timestamp == 123.0
    assert msg.metadata is None


def test_judge_result_defaults():
    result = JudgeResult()
    assert result.match_score == 0
    assert result.consistency_score == 0
    assert result.honesty_score == 0
    assert result.red_flags == []
    assert result.analysis is None


def test_judge_result_custom():
    result = JudgeResult(
        match_score=85,
        consistency_score=70,
        honesty_score=90,
        red_flags=["疑点1", "疑点2"],
        analysis="总体表现良好",
    )
    assert result.match_score == 85
    assert result.consistency_score == 70
    assert result.honesty_score == 90
    assert result.red_flags == ["疑点1", "疑点2"]
    assert result.analysis == "总体表现良好"
