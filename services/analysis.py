"""Claude orqali sotuv qo'ng'iroqlarini tahlil qilish xizmati."""

from __future__ import annotations

import json
import logging
import re
from typing import Optional

import asyncio

from anthropic import APIError, AsyncAnthropic
from pydantic import ValidationError

from config.settings import settings
from models.schemas import AnalysisResult, Issue, IssueLevel, StageScores

logger = logging.getLogger(__name__)

CLAUDE_MODEL = "claude-sonnet-4-20250514"
MAX_TOKENS = 2000
MAX_PARSE_RETRIES = 3

# Kompaniya sotuv skripti — qo'ng'iroqlarni baholashning yagona o'lchovi.
# Har bir bosqich 0-20 ball oladi, jami yig'indisi 0-100 (= AnalysisResult.score).
SALES_SCRIPT = """Kompaniya sotuv skripti:
1. Salomlashish: ism, kompaniya, qo'ng'iroq sababi
2. Ehtiyoj aniqlash: kamida 3 ta savol
3. Taqdim etish: foyda + narx + kafolat
4. E'tiroz ishlash: eshit → tushun → javob ber
5. Yopish: konkret sana kelishish

Faqat shu 5 bosqich asosida baholang.
Har bosqichni alohida ball bering (0-20)."""

# Stage key (JSON) → o'zbek nomi (UI/log uchun)
SALES_STAGES: dict[str, str] = {
    "greeting": "Salomlashish",
    "needs_discovery": "Ehtiyoj aniqlash",
    "presentation": "Taqdim etish",
    "objection_handling": "E'tiroz ishlash",
    "closing": "Yopish",
}

SYSTEM_PROMPT = (
    "Siz professional sotuv trener va qo'ng'iroq sifatini baholash mutaxassisidasiz.\n"
    "Sotuvchi va mijoz suhbatini tahlil qilib, xatolar, zaif tomonlar va tavsiyalar berasiz.\n\n"
    f"{SALES_SCRIPT}\n\n"
    "Qoidalar:\n"
    "- Har bir bosqichni alohida 0-20 ball bilan baholang (`stage_scores` obyekti).\n"
    "- Umumiy `score` = beshta bosqich ballarining yig'indisi (0-100).\n"
    "- Bosqich umuman bajarilmagan bo'lsa — 0; mukammal bajarilgan bo'lsa — 20.\n"
    "- Topgan har bir muammoni mos `category` (bosqich nomi) bilan `issues` ga qo'shing.\n"
    "- Xato darajasi: `critical` (jiddiy buzilish), `warning` (zaif joy), `tip` (yaxshilash).\n\n"
    "FAQAT JSON formatida javob bering. Boshqa hech narsa yozmang."
)

JSON_SCHEMA_HINT = """{
  "score": 0-100 oralig'idagi butun son (= 5 ta stage_score yig'indisi),
  "stage_scores": {
    "greeting": 0-20,
    "needs_discovery": 0-20,
    "presentation": 0-20,
    "objection_handling": 0-20,
    "closing": 0-20
  },
  "confidence_level": "high" | "medium" | "low",
  "sale_probability": "high" | "medium" | "low",
  "summary": "qisqa xulosa o'zbek tilida",
  "issues": [
    {
      "level": "critical" | "warning" | "tip",
      "category": "Salomlashish | Ehtiyoj aniqlash | Taqdim etish | E'tiroz ishlash | Yopish",
      "description": "muammoning batafsil tavsifi",
      "recommendation": "amaliy tavsiya"
    }
  ],
  "positive_aspects": ["yaxshi tomon 1", "yaxshi tomon 2"],
  "critical_count": 0,
  "warning_count": 0,
  "tip_count": 0,
  "language_detected": "uz" | "ru" | "en"
}"""


_client: Optional[AsyncAnthropic] = None


def _get_client() -> AsyncAnthropic:
    """`AsyncAnthropic` ni lazy ravishda yaratadi va qayta ishlatadi."""

    global _client
    if _client is None:
        _client = AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
    return _client


async def mock_analyze(
    transcript: str,
    call_id: str,
    agent_id: str,
    duration: Optional[int],
) -> AnalysisResult:
    """Real Claude o'rniga 1 soniya kutib namuna tahlil qaytaradi.

    `MOCK_MODE=true` bo'lganda chaqiriladi. Natijada past ball (42/100) bilan
    realistik ko'rinishdagi xato va tavsiyalar qaytaradi.
    """

    logger.info(
        "[%s][MOCK] Tahlil simulyatsiyasi (agent=%s, duration=%s, transcript=%d belgi)",
        call_id,
        agent_id,
        duration,
        len(transcript),
    )
    await asyncio.sleep(1)

    # 5 bosqich uchun ballar — yig'indisi 42 (umumiy `score` ga teng)
    stage_scores = StageScores(
        greeting=14,           # ism + kompaniya bor, sabab to'liq aytilmagan
        needs_discovery=4,     # 1 ta yuzaki savol — 3 dan kam
        presentation=10,       # narx aytildi, foyda va kafolat yo'q
        objection_handling=4,  # e'tiroz keldi, sotuvchi javob bermadi
        closing=10,            # "qayta qo'ng'iroq" dedi, lekin konkret sana yo'q
    )
    total_score = (
        stage_scores.greeting
        + stage_scores.needs_discovery
        + stage_scores.presentation
        + stage_scores.objection_handling
        + stage_scores.closing
    )

    return AnalysisResult(
        score=total_score,
        stage_scores=stage_scores,
        confidence_level="O'rta",
        sale_probability="Past",
        summary=(
            "Sotuvchi mijoz bilan suhbatni juda tez yakunladi. Ehtiyojni "
            "aniqlamadi (1 ta savol), e'tirozni ishlamadi va konkret sana "
            "kelishmadi. Asosiy zaif joylar: ehtiyoj aniqlash va e'tiroz ishlash."
        ),
        language_detected="uz",
        positive_aspects=[
            "O'zini va kompaniyasini tanishtirishdi",
            "Mijoz bilan hurmatli ohangda gaplashdi",
        ],
        issues=[
            Issue(
                level=IssueLevel.CRITICAL,
                category="Ehtiyoj aniqlash",
                description=(
                    "Sotuvchi mijozga atigi 1 ta savol berdi — skript 3 ta savol "
                    "talab qiladi. Mijoz nima xohlashini bilmay mahsulotni taqdim etdi."
                ),
                recommendation=(
                    "Har doim avval 3-5 ta savol bering: 'Hozir qanday "
                    "muammongiz bor?', 'Bu mahsulotdan nima kutasiz?', "
                    "'Byudjetingiz qanday?'"
                ),
            ),
            Issue(
                level=IssueLevel.CRITICAL,
                category="E'tiroz ishlash",
                description=(
                    "Mijoz 'qimmat' dedi — sotuvchi 'eshit → tushun → javob ber' "
                    "ketma-ketligini umuman bajarmadi, darrov boshqa mavzuga o'tdi."
                ),
                recommendation=(
                    "E'tiroz eshitilganda: 'Sizni tushunaman, narx muhim. Nima bilan "
                    "taqqoslyapsiz?' deb avval eshiting va tushunganingizni "
                    "ko'rsating, keyin javob bering."
                ),
            ),
            Issue(
                level=IssueLevel.WARNING,
                category="Yopish",
                description=(
                    "Suhbat 'o'ylab ko'raman' bilan tugadi — konkret sana va "
                    "vaqt kelishilmadi."
                ),
                recommendation=(
                    "'Ertaga soat 14:00 da qayta qo'ng'iroq qilsam maylimi?' "
                    "kabi konkret taklifni bering."
                ),
            ),
            Issue(
                level=IssueLevel.TIP,
                category="Taqdim etish",
                description=(
                    "Mahsulot faqat narxi bilan taqdim etildi — foyda va "
                    "kafolat to'g'risida ma'lumot berilmadi."
                ),
                recommendation=(
                    "Narxdan oldin: 'Bu mahsulot sizga oyiga 200 ming tejaydi' "
                    "(foyda) va '12 oy kafolat' (kafolat) ni qo'shing."
                ),
            ),
        ],
        critical_count=2,
        warning_count=1,
        tip_count=1,
    )


async def analyze_transcript(
    transcript: str,
    call_id: str,
    agent_id: str,
    duration: Optional[int],
) -> AnalysisResult:
    """Transkriptni Claude orqali tahlil qiladi va `AnalysisResult` qaytaradi.

    `settings.MOCK_MODE=True` bo'lsa Claude API chaqirilmaydi va sahta natija
    qaytariladi. JSON parse yoki validatsiya xatosida `MAX_PARSE_RETRIES`
    marta yangi so'rov yuborib qayta urinadi (har safar yangi javob keladi).
    """

    if settings.MOCK_MODE:
        return await mock_analyze(transcript, call_id, agent_id, duration)

    user_prompt = _build_user_prompt(transcript, agent_id, duration)
    client = _get_client()

    last_error: Optional[BaseException] = None

    for attempt in range(1, MAX_PARSE_RETRIES + 1):
        try:
            raw = await _request_claude(client, user_prompt)
            data = _extract_json(raw)
            analysis = AnalysisResult(**data)
            result = _recount_issue_levels(analysis)
            logger.info(
                "[%s] Tahlil tayyor: score=%d, issues=%d, urinish=%d",
                call_id,
                result.score,
                len(result.issues),
                attempt,
            )
            return result
        except (json.JSONDecodeError, ValidationError, ValueError) as exc:
            last_error = exc
            logger.error(
                "[%s] Tahlil natijasi parse qilinmadi (urinish %d/%d): %s",
                call_id,
                attempt,
                MAX_PARSE_RETRIES,
                exc,
            )
        except APIError as exc:
            last_error = exc
            logger.error(
                "[%s] Claude API xatosi (urinish %d/%d): %s",
                call_id,
                attempt,
                MAX_PARSE_RETRIES,
                exc,
            )
        except Exception as exc:
            last_error = exc
            logger.exception(
                "[%s] Kutilmagan tahlil xatosi (urinish %d/%d)",
                call_id,
                attempt,
                MAX_PARSE_RETRIES,
            )

    msg = (
        f"[{call_id}] Tahlil muvaffaqiyatsiz: "
        f"{MAX_PARSE_RETRIES} ta urinishdan keyin natija olinmadi ({last_error})"
    )
    logger.error(msg)
    raise RuntimeError(msg) from last_error


def _build_user_prompt(
    transcript: str, agent_id: str, duration: Optional[int]
) -> str:
    """Claude uchun user prompt — transcript, davomiylik va agent_id bilan.

    Sotuv bosqichlari va baholash mezonlari `SYSTEM_PROMPT` ichida belgilangan.
    """

    duration_text = f"{duration} soniya" if duration is not None else "noma'lum"

    return (
        f"Quyidagi sotuv qo'ng'irog'ini kompaniya sotuv skripti bo'yicha tahlil qiling.\n\n"
        f"Sotuvchi ID: {agent_id}\n"
        f"Davomiylik: {duration_text}\n\n"
        f"Eslatma: 5 ta bosqichning har birini 0-20 ball bilan baholang. "
        f"Topilgan muammolarning `category` maydonida bosqich nomi (Salomlashish, "
        f"Ehtiyoj aniqlash, Taqdim etish, E'tiroz ishlash, Yopish) bo'lishi shart.\n\n"
        f"Javobni FAQAT quyidagi JSON formatida bering:\n{JSON_SCHEMA_HINT}\n\n"
        f"=== SUHBAT MATNI ===\n{transcript}\n=== TUGADI ==="
    )


async def _request_claude(client: AsyncAnthropic, user_prompt: str) -> str:
    """Claude ga so'rov yuboradi va matn javobini qaytaradi."""

    message = await client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=MAX_TOKENS,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_prompt}],
    )

    parts: list[str] = []
    for block in message.content:
        text = getattr(block, "text", None)
        if isinstance(text, str):
            parts.append(text)

    if not parts:
        raise ValueError("Claude javobida matn bloki yo'q")

    return "".join(parts).strip()


_JSON_OBJECT_PATTERN = re.compile(r"\{.*\}", re.DOTALL)


def _extract_json(raw: str) -> dict:
    """Claude javobidan JSON obyektini ajratib oladi.

    ```json ... ``` kod bloklari avtomatik tozalanadi; agar matn ichida boshqa
    so'zlar bo'lsa, eng tashqi `{...}` bloki olinadi.
    """

    text = raw.strip()

    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
        text = text.strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = _JSON_OBJECT_PATTERN.search(text)
        if not match:
            raise
        return json.loads(match.group(0))


def _recount_issue_levels(analysis: AnalysisResult) -> AnalysisResult:
    """`issues` ro'yxati asosida critical/warning/tip countlarni qayta hisoblaydi.

    Modelga ishonmasdan, count larni har doim haqiqiy ro'yxatdan olamiz —
    shu tariqa noto'g'ri qiymatlardan himoyalanamiz.
    """

    critical = sum(1 for i in analysis.issues if i.level == IssueLevel.CRITICAL)
    warning = sum(1 for i in analysis.issues if i.level == IssueLevel.WARNING)
    tip = sum(1 for i in analysis.issues if i.level == IssueLevel.TIP)

    return analysis.model_copy(
        update={
            "critical_count": critical,
            "warning_count": warning,
            "tip_count": tip,
        }
    )
