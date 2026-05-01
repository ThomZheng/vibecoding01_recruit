import time
from abc import ABC, abstractmethod
from typing import Any, Dict, List

from core.models import Message
from llm.client import LLMClient


class BaseAgent(ABC):
    def __init__(self, llm_client: LLMClient, model: str = None):
        self.llm = llm_client
        self.model = model

    @abstractmethod
    def generate(self, history: List[Message], context: Any = None) -> Message:
        pass

    def _build_messages(self, history: List[Message]) -> List[Dict[str, str]]:
        return [
            {"role": msg.role if msg.role in ("user", "assistant", "system") else "user", "content": msg.content}
            for msg in history
        ]

    def _call_llm(self, messages: List[Dict[str, str]], temperature: float = 0.7, max_tokens: int = 150, **kwargs) -> str:
        response = self.llm.chat_completion(
            messages=messages,
            model=self.model,
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs
        )
        return response.content
