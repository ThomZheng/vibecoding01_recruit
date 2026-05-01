from typing import Dict, List, Optional

from openai import OpenAI

from config import Config
from llm.client import LLMClient, LLMResponse


class OpenAIClient(LLMClient):
    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        self.client = OpenAI(
            api_key=api_key or Config.OPENAI_API_KEY,
            base_url=base_url or Config.OPENAI_BASE_URL,
        )

    def chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 150,
        **kwargs
    ) -> LLMResponse:
        response = self.client.chat.completions.create(
            model=model or Config.DEFAULT_MODEL,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs
        )

        return LLMResponse(
            content=response.choices[0].message.content or "",
            usage={
                "prompt_tokens": response.usage.prompt_tokens if response.usage else 0,
                "completion_tokens": response.usage.completion_tokens if response.usage else 0,
            },
            model=response.model,
            finish_reason=response.choices[0].finish_reason or "",
        )
