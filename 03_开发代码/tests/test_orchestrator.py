import pytest

from core.models import ArenaState, BossPersona, DuelConfig, MaskLevel, Message
from core.orchestrator import DuelOrchestrator
from llm.client import LLMClient, LLMResponse


class MockLLMClient(LLMClient):
    def __init__(self, boss_response="Boss question", candidate_response="Candidate answer", judge_response=None):
        self.boss_response = boss_response
        self.candidate_response = candidate_response
        self.judge_response = judge_response or '''{
            "match_score": 80,
            "consistency_score": 75,
            "honesty_score": 85,
            "red_flags": [],
            "analysis": "表现良好"
        }'''
        self.call_count = 0

    def chat_completion(self, messages, model=None, temperature=0.7, max_tokens=150, **kwargs):
        self.call_count += 1
        system_msg = next((m["content"] for m in messages if m["role"] == "system"), "")

        if "面试官" in system_msg or "评分" in system_msg or "judge" in system_msg.lower():
            content = self.judge_response
        elif temperature > 0.5:
            content = self.boss_response
        else:
            content = self.candidate_response

        return LLMResponse(
            content=content,
            usage={"prompt_tokens": 10, "completion_tokens": 5},
            model="mock-model",
            finish_reason="stop",
        )


def test_orchestrator_init():
    config = DuelConfig(boss_persona=BossPersona.TECH_GEEK, pressure_level=7, mask_level=MaskLevel.MODERATE)
    llm = MockLLMClient()
    orch = DuelOrchestrator(config, llm)

    assert orch.config == config
    assert len(orch.messages) == 0


def test_orchestrator_run_round():
    config = DuelConfig(max_rounds=5)
    llm = MockLLMClient()
    orch = DuelOrchestrator(config, llm)

    boss_msg, candidate_msg = orch.run_round()

    assert boss_msg.role == "boss"
    assert candidate_msg.role == "candidate"
    assert len(orch.messages) == 2


def test_orchestrator_run_duel():
    config = DuelConfig(max_rounds=3)
    llm = MockLLMClient()
    orch = DuelOrchestrator(config, llm)

    result = orch.run_duel()

    assert result.config == config
    assert len(result.messages) == 6  # 3 rounds * 2 messages
    assert result.judge_result is not None
    assert result.judge_result.match_score == 80
    assert result.duration_seconds > 0


def test_orchestrator_run_duel_with_callback():
    config = DuelConfig(max_rounds=2)
    llm = MockLLMClient()
    orch = DuelOrchestrator(config, llm)

    callback_count = 0

    def on_round_complete(boss_msg, candidate_msg):
        nonlocal callback_count
        callback_count += 1
        assert boss_msg.role == "boss"
        assert candidate_msg.role == "candidate"

    result = orch.run_duel(on_round_complete=on_round_complete)

    assert callback_count == 2
    assert len(result.messages) == 4
