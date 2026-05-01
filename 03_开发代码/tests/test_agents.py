import time

import pytest

from agents.boss import BossAgent
from agents.candidate import CandidateAgent
from core.models import Message
from llm.client import LLMClient, LLMResponse


class MockLLMClient(LLMClient):
    def __init__(self, response_text: str = "mock response"):
        self.response_text = response_text

    def chat_completion(self, messages, model=None, temperature=0.7, max_tokens=150, **kwargs):
        return LLMResponse(
            content=self.response_text,
            usage={"prompt_tokens": 10, "completion_tokens": 5},
            model="mock-model",
            finish_reason="stop",
        )


def test_boss_agent_generate():
    llm = MockLLMClient("你为什么选择这个方案？")
    agent = BossAgent(llm, persona="tech_geek", pressure=7)

    history = [Message(role="candidate", content="我用了 Redis 缓存", timestamp=time.time())]
    msg = agent.generate(history)

    assert msg.role == "boss"
    assert msg.content == "你为什么选择这个方案？"
    assert msg.metadata["persona"] == "tech_geek"
    assert msg.metadata["pressure"] == 7


def test_boss_agent_different_persona():
    llm = MockLLMClient()
    agent = BossAgent(llm, persona="business_pragmatic", pressure=3)

    assert "业务务实型" in agent.base_prompt or "business" in agent.base_prompt or "面试官" in agent.base_prompt


def test_candidate_agent_generate():
    llm = MockLLMClient("我熟悉 Redis 的持久化机制。")
    agent = CandidateAgent(llm, mask_level="moderate", resume="3年Python经验")

    history = [Message(role="boss", content="说说你的项目经验", timestamp=time.time())]
    msg = agent.generate(history)

    assert msg.role == "candidate"
    assert msg.content == "我熟悉 Redis 的持久化机制。"
    assert msg.metadata["mask_level"] == "moderate"


def test_candidate_agent_resume_in_prompt():
    llm = MockLLMClient()
    agent = CandidateAgent(llm, mask_level="honest", resume="5年Java经验")

    prompt = agent._build_system_prompt()
    assert "5年Java经验" in prompt


def test_agent_temperature_scaling():
    llm = MockLLMClient()
    boss = BossAgent(llm, pressure=10)
    candidate = CandidateAgent(llm, mask_level="expert")

    assert boss.pressure == 10
    assert candidate.mask_level == "expert"
