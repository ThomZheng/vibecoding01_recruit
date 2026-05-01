import os
from pathlib import Path

from dotenv import load_dotenv

# 加载环境变量
env_path = Path(__file__).parent / ".env"
load_dotenv(dotenv_path=env_path)


class Config:
    """全局配置"""

    # LLM 配置
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
    OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    DEFAULT_MODEL = os.getenv("DEFAULT_MODEL", "gpt-4o-mini")

    # 可选：其他 LLM 厂商
    ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
    DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY", "")
    OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "")

    # Agent 配置
    BOSS_MAX_TOKENS = 80
    CANDIDATE_MAX_TOKENS = 100
    JUDGE_MAX_TOKENS = 500

    # 对决配置
    MAX_ROUNDS = 5
    MESSAGES_PER_ROUND = 2

    # LLM 调用约束
    LLM_TIMEOUT = 30
    LLM_MAX_RETRIES = 3

    # 路径配置
    BASE_DIR = Path(__file__).parent
    PROMPTS_DIR = BASE_DIR / "prompts"

    @classmethod
    def validate(cls) -> list[str]:
        """校验必要配置是否完整"""
        errors = []
        if not cls.OPENAI_API_KEY or cls.OPENAI_API_KEY == "sk-your-openai-api-key-here":
            errors.append("OPENAI_API_KEY 未配置，请在 .env 文件中设置")
        return errors
