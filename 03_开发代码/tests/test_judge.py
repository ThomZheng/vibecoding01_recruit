import pytest

from agents.judge import JudgeAgent
from core.models import JudgeResult, Message
from llm.client import LLMClient, LLMResponse


class MockLLMClient(LLMClient):
    def __init__(self, response_text: str):
        self.response_text = response_text

    def chat_completion(self, messages, model=None, temperature=0.7, max_tokens=150, **kwargs):
        return LLMResponse(
            content=self.response_text,
            usage={"prompt_tokens": 10, "completion_tokens": 5},
            model="mock-model",
            finish_reason="stop",
        )


def test_judge_parse_valid_json():
    json_response = '''{
        "match_score": 85,
        "consistency_score": 70,
        "honesty_score": 90,
        "red_flags": ["疑点1"],
        "analysis": "表现良好"
    }'''

    llm = MockLLMClient(json_response)
    agent = JudgeAgent(llm)

    history = [
        Message(role="boss", content="你好"),
        Message(role="candidate", content="您好"),
    ]

    result = agent.generate(history)

    assert isinstance(result, JudgeResult)
    assert result.match_score == 85
    assert result.consistency_score == 70
    assert result.honesty_score == 90
    assert result.red_flags == ["疑点1"]
    assert result.analysis == "表现良好"


def test_judge_parse_json_with_markdown():
    json_response = '''```json
    {
        "match_score": 60,
        "consistency_score": 55,
        "honesty_score": 40,
        "red_flags": ["包装过度"],
        "analysis": "需要复核"
    }
    ```'''

    llm = MockLLMClient(json_response)
    agent = JudgeAgent(llm)

    history = [Message(role="boss", content="Q1"), Message(role="candidate", content="A1")]
    result = agent.generate(history)

    assert result.match_score == 60
    assert result.honesty_score == 40


def test_judge_parse_invalid_json():
    llm = MockLLMClient("这不是 JSON 格式")
    agent = JudgeAgent(llm)

    history = [Message(role="boss", content="Q1")]
    result = agent.generate(history)

    assert result.match_score == 0
    assert result.consistency_score == 0
    assert result.honesty_score == 0
    assert len(result.red_flags) == 1
    assert "评分解析失败" in result.red_flags[0]


def test_judge_format_dialogue():
    llm = MockLLMClient('{"match_score": 50}')
    agent = JudgeAgent(llm)

    history = [
        Message(role="boss", content="问题1"),
        Message(role="candidate", content="回答1"),
        Message(role="boss", content="问题2"),
    ]

    dialogue = agent._format_dialogue(history)
    assert "[面试官] 问题1" in dialogue
    assert "[候选人] 回答1" in dialogue
    assert "[面试官] 问题2" in dialogue
