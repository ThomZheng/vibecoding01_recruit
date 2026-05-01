import time
from pathlib import Path
from typing import Any, List

from core.models import Message
from llm.client import LLMClient

from agents.base import BaseAgent


class CandidateAgent(BaseAgent):
    MASK_FILES = {
        "honest": "prompts/candidate/honest.txt",
        "moderate": "prompts/candidate/moderate.txt",
        "expert": "prompts/candidate/expert.txt",
    }

    def __init__(self, llm_client: LLMClient, mask_level: str = "honest", resume: str = "", model: str = None):
        super().__init__(llm_client, model)
        self.mask_level = mask_level
        self.resume = resume
        self.base_prompt = self._load_prompt()

    def _load_prompt(self) -> str:
        file_path = Path(self.MASK_FILES.get(self.mask_level, "prompts/candidate/honest.txt"))
        if file_path.exists():
            return file_path.read_text(encoding="utf-8")
        return "你是一个候选人。"

    def _build_system_prompt(self) -> str:
        resume_section = f"\n\n【你的简历】：\n{self.resume}\n" if self.resume else ""
        return self.base_prompt + resume_section + "\n\n【重要】：每轮回答严格控制在 120 字以内。"

    def generate(self, history: List[Message], context: Any = None) -> Message:
        messages = [{"role": "system", "content": self._build_system_prompt()}]
        messages.extend(self._build_messages(history))

        temperature = 0.3 + (list(self.MASK_FILES.keys()).index(self.mask_level) * 0.2)
        content = self._call_llm(messages, temperature=temperature, max_tokens=120)

        return Message(
            role="candidate",
            content=content,
            timestamp=time.time(),
            metadata={"mask_level": self.mask_level}
        )
