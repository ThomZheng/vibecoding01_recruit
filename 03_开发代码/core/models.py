from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Any, List, Optional


class BossPersona(str, Enum):
    TECH_GEEK = "tech_geek"
    BUSINESS_PRAGMATIC = "business_pragmatic"
    PRESSURE_TESTER = "pressure_tester"


class MaskLevel(str, Enum):
    HONEST = "honest"
    MODERATE = "moderate"
    EXPERT = "expert"


class ArenaState(str, Enum):
    IDLE = "idle"
    CONFIGURED = "configured"
    FIGHTING = "fighting"
    JUDGING = "judging"
    FINISHED = "finished"
    ERROR = "error"


@dataclass
class Message:
    role: str
    content: str
    timestamp: float = 0.0
    metadata: Optional[Dict[str, Any]] = None


@dataclass
class DuelConfig:
    boss_persona: BossPersona = BossPersona.TECH_GEEK
    pressure_level: int = 5
    mask_level: MaskLevel = MaskLevel.HONEST
    resume_text: str = ""
    max_rounds: int = 5


@dataclass
class JudgeResult:
    match_score: int = 0
    consistency_score: int = 0
    honesty_score: int = 0
    red_flags: List[str] = field(default_factory=list)
    analysis: Optional[str] = None


@dataclass
class DuelResult:
    config: DuelConfig = field(default_factory=DuelConfig)
    messages: List[Message] = field(default_factory=list)
    judge_result: Optional[JudgeResult] = None
    duration_seconds: float = 0.0
    total_tokens: int = 0
