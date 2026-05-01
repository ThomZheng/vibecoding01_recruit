import pytest

from core.models import ArenaState, BossPersona, DuelConfig, MaskLevel
from core.orchestrator import DuelOrchestrator
from core.state import can_transition, init_session_state, transition_state
from llm.client import LLMClient, LLMResponse


class MockLLMClient(LLMClient):
    def __init__(self, boss="Q", candidate="A", judge=None):
        self.boss = boss
        self.candidate = candidate
        self.judge = judge or '{"match_score":70,"consistency_score":65,"honesty_score":80,"red_flags":[],"analysis":"ok"}'
        self.calls = []

    def chat_completion(self, messages, model=None, temperature=0.7, max_tokens=150, **kwargs):
        self.calls.append({"messages": messages, "temp": temperature})
        system = next((m["content"] for m in messages if m["role"] == "system"), "")

        if "评分" in system or "judge" in system.lower():
            content = self.judge
        elif temperature > 0.5:
            content = self.boss
        else:
            content = self.candidate

        return LLMResponse(content=content, usage={"prompt_tokens": 5, "completion_tokens": 3}, model="mock", finish_reason="stop")


def test_full_duel_flow():
    config = DuelConfig(
        boss_persona=BossPersona.TECH_GEEK,
        pressure_level=8,
        mask_level=MaskLevel.EXPERT,
        resume_text="5年经验",
        max_rounds=3,
    )
    llm = MockLLMClient(boss="技术问题？", candidate="我会这个。", judge='{"match_score":85,"consistency_score":80,"honesty_score":75,"red_flags":["包装痕迹"],"analysis":"技术扎实但有包装"}')
    orch = DuelOrchestrator(config, llm)

    result = orch.run_duel()

    assert len(result.messages) == 6
    assert result.judge_result.match_score == 85
    assert result.judge_result.honesty_score == 75
    assert "包装痕迹" in result.judge_result.red_flags
    assert result.duration_seconds > 0


def test_state_machine_full_flow():
    mock_state = {}
    init_session_state(mock_state)

    assert mock_state["arena_state"] == ArenaState.IDLE

    ok, _ = transition_state(mock_state, ArenaState.CONFIGURED)
    assert ok is True
    assert mock_state["arena_state"] == ArenaState.CONFIGURED

    ok, _ = transition_state(mock_state, ArenaState.FIGHTING)
    assert ok is True
    assert mock_state["arena_state"] == ArenaState.FIGHTING

    mock_state["current_round"] = 5
    ok, _ = transition_state(mock_state, ArenaState.JUDGING, {"current_round": 5})
    assert ok is True
    assert mock_state["arena_state"] == ArenaState.JUDGING

    ok, _ = transition_state(mock_state, ArenaState.FINISHED)
    assert ok is True
    assert mock_state["arena_state"] == ArenaState.FINISHED

    ok, _ = transition_state(mock_state, ArenaState.IDLE)
    assert ok is True
    assert mock_state["arena_state"] == ArenaState.IDLE


def test_invalid_transitions():
    assert can_transition(ArenaState.IDLE, ArenaState.FIGHTING, {})[0] is False
    assert can_transition(ArenaState.FIGHTING, ArenaState.CONFIGURED, {})[0] is False
    assert can_transition(ArenaState.JUDGING, ArenaState.FIGHTING, {})[0] is False


def test_empty_resume_flow():
    config = DuelConfig(resume_text="", max_rounds=2)
    llm = MockLLMClient()
    orch = DuelOrchestrator(config, llm)

    result = orch.run_duel()
    assert len(result.messages) == 4
    assert result.judge_result is not None
