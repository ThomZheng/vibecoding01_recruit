import time
from pathlib import Path
from typing import Any, List

from core.models import Message
from llm.client import LLMClient

from agents.base import BaseAgent


class BossAgent(BaseAgent):
    PERSONA_FILES = {
        "tech_geek": "prompts/boss/tech_geek.txt",
        "business_pragmatic": "prompts/boss/business_pragmatic.txt",
        "pressure_tester": "prompts/boss/pressure_tester.txt",
    }

    def __init__(self, llm_client: LLMClient, persona: str = "tech_geek", pressure: int = 5, model: str = None):
        super().__init__(llm_client, model)
        self.persona = persona
        self.pressure = pressure
        self.base_prompt = self._load_prompt()

    def _load_prompt(self) -> str:
        file_path = Path(self.PERSONA_FILES.get(self.persona, "prompts/boss/tech_geek.txt"))
        if file_path.exists():
            return file_path.read_text(encoding="utf-8")
        return "你是一个技术面试官。"

    def _build_system_prompt(self) -> str:
        pressure_hint = f"\n\n【当前压力强度】：{self.pressure}/10\n"
        if self.pressure >= 8:
            pressure_hint += "你必须使用极具攻击性的语气，频繁打断和质疑。"
        elif self.pressure >= 5:
            pressure_hint += "保持严肃，适时追问细节。"
        else:
            pressure_hint += "保持专业但温和的面试氛围。"
        return self.base_prompt + pressure_hint

    def generate(self, history: List[Message], context: Any = None) -> Message:
        messages = [{"role": "system", "content": self._build_system_prompt()}]
        messages.extend(self._build_messages(history))

        temperature = 0.3 + (self.pressure / 10) * 0.7
        content = self._call_llm(messages, temperature=temperature, max_tokens=80)

        return Message(
            role="boss",
            content=content,
            timestamp=time.time(),
            metadata={"persona": self.persona, "pressure": self.pressure}
        )
