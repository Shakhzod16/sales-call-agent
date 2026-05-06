"""Test fixtures va sozlamalar.

MUHIM: barcha environment variablelar BU YERDA, har qanday app importidan
oldin belgilanishi kerak. Aks holda `config.settings.Settings()` instantsiyasi
xato bilan tushadi.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

# Loyiha ildizini sys.path ga qo'shamiz — testlardan `from main import app` ishlasin
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# Settings load bo'lmasdan oldin sahta env qiymatlar.
# To'g'ridan-to'g'ri tayinlash (setdefault EMAS) — tashqi shell envi tashqaridan
# `MOCK_MODE=true` yoki boshqa qiymatlarni o'rnatgan bo'lsa testlar deterministik
# bo'lib qolishi uchun. Unit testlar real kod yo'lini tekshiradi (mock funksiyalar
# emas) — shuning uchun bu yerda MOCK_MODE majburan "false" qilinadi.
os.environ["MOCK_MODE"] = "false"
os.environ["ANTHROPIC_API_KEY"] = "test-anthropic-key"
os.environ["OPENAI_API_KEY"] = "test-openai-key"
os.environ["TELEGRAM_BOT_TOKEN"] = "test-bot-token"
os.environ["TELEGRAM_CHAT_ID"] = "0"
os.environ["DATABASE_URL"] = "postgresql://test:test@localhost:5432/testdb"
os.environ["REDIS_URL"] = "redis://localhost:6379/0"
os.environ["CRM_API_URL"] = "http://crm.test"
os.environ["CRM_API_KEY"] = "test-crm-key"
os.environ["WEBHOOK_SECRET"] = "test-secret"
os.environ["WHISPER_LANGUAGE"] = "uz"
os.environ["MAX_AUDIO_SIZE_MB"] = "100"
os.environ["LOG_LEVEL"] = "WARNING"

import pytest  # noqa: E402

from models.schemas import (  # noqa: E402
    AnalysisResult,
    Issue,
    IssueLevel,
    WebhookPayload,
)


@pytest.fixture
def mock_transcript() -> str:
    """Namunaviy o'zbek tilidagi sotuv suhbati matni."""

    return (
        "Sotuvchi: Assalomu alaykum, men 'AlphaShop' kompaniyasidan Bekzod. "
        "Sizga yangi mahsulotlarimiz haqida qisqacha aytib o'tsam maylimi? "
        "Mijoz: Ha, eshitaman. "
        "Sotuvchi: Bizda yangi modelli noutbuklar paydo bo'ldi, narxi 8 million so'mdan boshlanadi. "
        "Mijoz: Qimmatroq emasmi? "
        "Sotuvchi: Sifatiga qarasangiz, bu narx juda maqbul. Kelishishimiz mumkin. "
        "Mijoz: Yaxshi, men o'ylab ko'raman. "
        "Sotuvchi: Albatta, ertaga qayta qo'ng'iroq qilaman. Rahmat, hayrli kun!"
    )


@pytest.fixture
def mock_payload() -> WebhookPayload:
    """Namunaviy webhook payload."""

    return WebhookPayload(
        call_id="test-call-123",
        agent_id="agent-007",
        audio_path="/tmp/test-audio.mp3",
        duration=180,
        customer_phone="+998901234567",
        agent_name="Bekzod Aliyev",
        metadata={"source": "test"},
    )


@pytest.fixture
def mock_analysis() -> AnalysisResult:
    """Namunaviy AnalysisResult — to'liq to'ldirilgan."""

    return AnalysisResult(
        score=78,
        confidence_level="high",
        sale_probability="medium",
        summary="Sotuvchi mahsulotni yaxshi taqdim etdi, lekin e'tirozni to'liq ishlay olmadi.",
        issues=[
            Issue(
                level=IssueLevel.CRITICAL,
                category="E'tirozlarni ishlash",
                description="Mijozning narx haqidagi e'tirozini etarlicha asoslay olmadi.",
                recommendation="Mahsulotning afzalliklari va ROI ni aniq raqamlar bilan ko'rsating.",
            ),
            Issue(
                level=IssueLevel.WARNING,
                category="Mijoz ehtiyojini aniqlash",
                description="Aniqlovchi savollar yetarli emas edi.",
                recommendation="Avval mijozning ehtiyojini batafsil so'rang.",
            ),
            Issue(
                level=IssueLevel.TIP,
                category="Umumiy professional ton",
                description="Tezroq gapirildi.",
                recommendation="Sekinroq va tushunarli gapirish tavsiya etiladi.",
            ),
        ],
        positive_aspects=[
            "Aniq salomlashish va o'zini tanishtirish",
            "Mahsulotni tushunarli taqdim etish",
        ],
        critical_count=1,
        warning_count=1,
        tip_count=1,
        language_detected="uz",
    )


@pytest.fixture
def claude_json_response() -> str:
    """Claude qaytaradigan JSON namuna (markdown blok bilan)."""

    return """```json
{
  "score": 82,
  "confidence_level": "high",
  "sale_probability": "high",
  "summary": "Yaxshi suhbat — sotuvchi mijozni qiziqtira oldi.",
  "issues": [
    {
      "level": "critical",
      "category": "Xulosa va keyingi qadam",
      "description": "Aniq sana belgilanmadi.",
      "recommendation": "Keyingi aloqa kuni va vaqtini aniq belgilang."
    },
    {
      "level": "tip",
      "category": "Narx muhokamasi",
      "description": "Chegirma haqida aytmadi.",
      "recommendation": "Mavjud chegirmalar haqida ma'lumot bering."
    }
  ],
  "positive_aspects": [
    "Yaxshi salomlashish",
    "Mahsulotni aniq taqdim etdi"
  ],
  "critical_count": 1,
  "warning_count": 0,
  "tip_count": 1,
  "language_detected": "uz"
}
```"""
