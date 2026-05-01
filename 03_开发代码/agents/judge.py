import json
import time
from pathlib import Path
from typing import Any, List

from core.models import JudgeResult, Message
from llm.client import LLMClient

from agents.base import BaseAgent


class JudgeAgent(BaseAgent):
    def __init__(self, llm_client: LLMClient, model: str = None):
        super().__init__(llm_client, model)
        self.base_prompt = self._load_prompt()

    def _load_prompt(self) -> str:
        file_path = Path("prompts/judge/system.txt")
        if file_path.exists():
            return file_path.read_text(encoding="utf-8")
        return "你是一个面试评分专家。请对面试对话进行评分。"

    def _build_system_prompt(self, resume: str = "") -> str:
        resume_section = f"\n\n【候选人简历】：\n{resume}\n" if resume else ""
        return self.base_prompt + resume_section

    def generate(self, history: List[Message], context: Any = None) -> JudgeResult:
        resume = context.get("resume", "") if context else ""
        dialogue_text = self._format_dialogue(history)

        messages = [
            {"role": "system", "content": self._build_system_prompt(resume)},
            {"role": "user", "content": f"请对以下面试对话进行评分：\n\n{dialogue_text}"}
        ]

        content = self._call_llm(messages, temperature=0.3, max_tokens=800)
        return self._parse_result(content)

    def _format_dialogue(self, history: List[Message]) -> str:
        lines = []
        for msg in history:
            role_label = "面试官" if msg.role == "boss" else "候选人"
            lines.append(f"[{role_label}] {msg.content}")
        return "\n".join(lines)

    def _parse_result(self, content: str) -> JudgeResult:
        try:
            cleaned = content.strip()
            if cleaned.startswith("```"):
                cleaned = cleaned.strip("`")
                if cleaned.startswith("json"):
                    cleaned = cleaned[4:].strip()

            data = json.loads(cleaned)
            return JudgeResult(
                match_score=int(data.get("match_score", 0)),
                consistency_score=int(data.get("consistency_score", 0)),
                honesty_score=int(data.get("honesty_score", 0)),
                red_flags=data.get("red_flags", []),
                analysis=data.get("analysis", ""),
            )
        except (json.JSONDecodeError, ValueError, KeyError) as e:
            return JudgeResult(
                match_score=0,
                consistency_score=0,
                honesty_score=0,
                red_flags=[f"评分解析失败: {str(e)}"],
                analysis="裁判输出格式异常，请检查对话内容。",
            )
