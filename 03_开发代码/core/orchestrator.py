import time
from typing import Callable, Optional

from agents.boss import BossAgent
from agents.candidate import CandidateAgent
from agents.judge import JudgeAgent
from core.models import ArenaState, DuelConfig, DuelResult, Message
from core.state import add_message, transition_state
from llm.openai_client import OpenAIClient


class DuelOrchestrator:
    def __init__(self, config: DuelConfig, llm_client: Optional[OpenAIClient] = None):
        self.config = config
        self.llm = llm_client or OpenAIClient()
        self.boss = BossAgent(self.llm, persona=config.boss_persona.value, pressure=config.pressure_level)
        self.candidate = CandidateAgent(self.llm, mask_level=config.mask_level.value, resume=config.resume_text)
        self.judge = JudgeAgent(self.llm)
        self.messages: list[Message] = []
        self.start_time: float = 0.0
        self.total_tokens: int = 0

    def run_duel(self, on_round_complete: Optional[Callable[[Message, Message], None]] = None) -> DuelResult:
        self.start_time = time.time()
        self.messages = []

        for round_num in range(self.config.max_rounds):
            boss_msg = self.boss.generate(self.messages)
            self.messages.append(boss_msg)

            candidate_msg = self.candidate.generate(self.messages)
            self.messages.append(candidate_msg)

            if on_round_complete:
                on_round_complete(boss_msg, candidate_msg)

        judge_result = self.judge.generate(self.messages, context={"resume": self.config.resume_text})

        return DuelResult(
            config=self.config,
            messages=self.messages,
            judge_result=judge_result,
            duration_seconds=time.time() - self.start_time,
            total_tokens=self.total_tokens,
        )

    def run_round(self) -> tuple[Message, Message]:
        boss_msg = self.boss.generate(self.messages)
        self.messages.append(boss_msg)

        candidate_msg = self.candidate.generate(self.messages)
        self.messages.append(candidate_msg)

        return boss_msg, candidate_msg

    def run_judge(self) -> DuelResult:
        judge_result = self.judge.generate(self.messages, context={"resume": self.config.resume_text})

        return DuelResult(
            config=self.config,
            messages=self.messages,
            judge_result=judge_result,
            duration_seconds=time.time() - self.start_time if self.start_time else 0,
            total_tokens=self.total_tokens,
        )
