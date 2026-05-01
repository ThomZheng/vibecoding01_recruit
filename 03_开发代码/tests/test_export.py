import pytest

from core.models import BossPersona, DuelConfig, DuelResult, JudgeResult, MaskLevel, Message
from utils.export import export_to_json, export_to_markdown


def test_export_to_markdown():
    config = DuelConfig(
        boss_persona=BossPersona.TECH_GEEK,
        pressure_level=7,
        mask_level=MaskLevel.MODERATE,
        resume_text="3年Python经验",
        max_rounds=2,
    )
    messages = [
        Message(role="boss", content="问题1", timestamp=1.0),
        Message(role="candidate", content="回答1", timestamp=2.0),
    ]
    judge = JudgeResult(match_score=80, consistency_score=75, honesty_score=90, red_flags=["疑点1"], analysis="良好")
    result = DuelResult(config=config, messages=messages, judge_result=judge, duration_seconds=10.5, total_tokens=100)

    md = export_to_markdown(result)

    assert "Project Arena" in md
    assert "tech_geek" in md
    assert "问题1" in md
    assert "回答1" in md
    assert "80/100" in md
    assert "疑点1" in md
    assert "3年Python经验" in md


def test_export_to_json():
    config = DuelConfig(max_rounds=1)
    messages = [Message(role="boss", content="Q", timestamp=1.0)]
    judge = JudgeResult(match_score=60)
    result = DuelResult(config=config, messages=messages, judge_result=judge, duration_seconds=5.0)

    json_str = export_to_json(result)

    assert '"boss_persona"' in json_str
    assert '"match_score": 60' in json_str
    assert '"role": "boss"' in json_str
    assert '"content": "Q"' in json_str


def test_export_empty_judge():
    config = DuelConfig()
    result = DuelResult(config=config, messages=[], judge_result=None)

    md = export_to_markdown(result)
    json_str = export_to_json(result)

    assert "对话记录" in md
    assert '"judge_result": null' in json_str
