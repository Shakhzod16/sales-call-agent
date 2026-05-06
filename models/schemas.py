"""Pydantic modellar — webhook payload, tahlil natijasi va DB yozuvi sxemalari."""

from datetime import datetime
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field, model_validator


class WebhookPayload(BaseModel):
    """CRM dan keladigan yangi qo'ng'iroq haqida ma'lumot.

    `audio_path` yoki `transcript` dan kamida bittasi berilishi shart:
        - `audio_path` — audio fayl bo'lsa, Whisper transkriptsiya qiladi;
        - `transcript` — matn rejim, transkriptsiya bosqichi o'tkazib yuboriladi
          va to'g'ridan-to'g'ri Claude tahliliga uzatiladi (test/manual rejim).
    """

    call_id: str
    agent_id: str
    audio_path: Optional[str] = None
    transcript: Optional[str] = None
    duration: Optional[int] = None
    customer_phone: Optional[str] = None
    agent_name: Optional[str] = None
    metadata: Optional[dict] = None

    @model_validator(mode="after")
    def _require_audio_or_transcript(self) -> "WebhookPayload":
        if not self.audio_path and not (self.transcript and self.transcript.strip()):
            raise ValueError(
                "audio_path yoki transcript maydonidan kamida bittasi berilishi kerak"
            )
        return self


class IssueLevel(str, Enum):
    """Tahlilda topilgan muammo darajasi."""

    CRITICAL = "critical"
    WARNING = "warning"
    TIP = "tip"


class Issue(BaseModel):
    """Suhbatda topilgan bitta muammo / kuzatuv."""

    level: IssueLevel
    category: str
    description: str
    recommendation: str


class StageScores(BaseModel):
    """Kompaniya sotuv skripti bo'yicha 5 ta bosqich uchun ballar (0-20).

    Yig'indisi `AnalysisResult.score` (0-100) ga teng bo'lishi kerak.
    """

    greeting: int = Field(ge=0, le=20, description="Salomlashish: ism, kompaniya, sabab")
    needs_discovery: int = Field(ge=0, le=20, description="Ehtiyoj aniqlash: ≥3 savol")
    presentation: int = Field(ge=0, le=20, description="Taqdim: foyda+narx+kafolat")
    objection_handling: int = Field(ge=0, le=20, description="E'tiroz: eshit→tushun→javob")
    closing: int = Field(ge=0, le=20, description="Yopish: konkret sana kelishish")


class AnalysisResult(BaseModel):
    """Claude tahlili natijasi."""

    score: int = Field(ge=0, le=100)
    stage_scores: Optional[StageScores] = None
    confidence_level: str
    sale_probability: str
    summary: str
    issues: List[Issue] = Field(default_factory=list)
    positive_aspects: List[str] = Field(default_factory=list)
    critical_count: int = 0
    warning_count: int = 0
    tip_count: int = 0
    language_detected: str


class CallRecord(BaseModel):
    """`call_analyses` jadvaliga yozish uchun to'liq yozuv."""

    call_id: str
    agent_id: str
    audio_path: str
    duration: Optional[int] = None
    transcript: Optional[str] = None
    analysis: Optional[AnalysisResult] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    status: str = "pending"
