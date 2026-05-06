"""Asosiy tahlil pipeline — webhook payload dan boshlab to'liq oqim.

Bosqichlar (har biri o'z try/except da):
    1. transcribe_audio
    2. analyze_transcript
    3. save_analysis_result (DB)
    4. update_crm_with_result (CRM)
    5. send_notification (Telegram)

Bir bosqich xato bersa keyingilari ishlamaydi, lekin cleanup (DB error,
CRM error, Telegram error xabari) har doim chaqiriladi. Pipeline hech qachon
exception ko'tarmaydi — background task xavfsiz tugashi uchun.
"""

from __future__ import annotations

import logging
import time
from typing import Optional

from models.schemas import AnalysisResult, WebhookPayload
from services.analysis import analyze_transcript
from services.crm_client import update_crm_with_result
from services.database import save_analysis_result, save_error
from services.notifier import send_error_notification, send_notification
from services.transcription import transcribe_audio

logger = logging.getLogger(__name__)

MIN_TRANSCRIPT_LENGTH = 30


async def run_analysis_pipeline(payload: WebhookPayload) -> None:
    """Bitta qo'ng'iroqni boshidan oxirigacha tahlil qiladi.

    Background task sifatida chaqirilishi uchun mo'ljallangan — hech qanday
    exception ko'tarmaydi, barcha xatolar log/cleanup orqali boshqariladi.
    """

    call_id = payload.call_id
    started_at = time.monotonic()
    current_step = "boshlangich"

    transcript: Optional[str] = None
    analysis: Optional[AnalysisResult] = None

    try:
        logger.info("[%s] Pipeline boshlandi (agent_id=%s)", call_id, payload.agent_id)

        # 1. Transkriptsiya — agar payload da tayyor matn bo'lsa, o'tkazib yuboramiz
        current_step = "transcribe"
        if payload.transcript and payload.transcript.strip():
            transcript = payload.transcript.strip()
            logger.info(
                "[%s] Bosqich 1: matn rejim (transcript berilgan, %d belgi) — "
                "Whisper o'tkazib yuborildi",
                call_id,
                len(transcript),
            )
        else:
            logger.info(
                "[%s] Bosqich 1: audio transkriptsiya — %s", call_id, payload.audio_path
            )
            try:
                transcript = await transcribe_audio(payload.audio_path)
            except Exception as exc:
                raise PipelineStepError(current_step, exc) from exc

        if not transcript or len(transcript.strip()) < MIN_TRANSCRIPT_LENGTH:
            length = len(transcript.strip()) if transcript else 0
            logger.warning(
                "[%s] Transkript juda qisqa (%d belgi < %d) — pipeline to'xtatildi",
                call_id,
                length,
                MIN_TRANSCRIPT_LENGTH,
            )
            return

        logger.info("[%s] Transkript tayyor: %d belgi", call_id, len(transcript))

        # 2. Claude tahlili
        current_step = "analyze"
        logger.info("[%s] Bosqich 2: Claude tahlili", call_id)
        try:
            analysis = await analyze_transcript(
                transcript=transcript,
                call_id=call_id,
                agent_id=payload.agent_id,
                duration=payload.duration,
            )
        except Exception as exc:
            raise PipelineStepError(current_step, exc) from exc

        # 3. DB ga saqlash
        current_step = "save_db"
        logger.info("[%s] Bosqich 3: DB ga saqlash", call_id)
        try:
            await save_analysis_result(call_id, payload, transcript, analysis)
        except Exception as exc:
            raise PipelineStepError(current_step, exc) from exc

        # 4. CRM ga yuborish
        current_step = "update_crm"
        logger.info("[%s] Bosqich 4: CRM ga natija yuborish", call_id)
        try:
            await update_crm_with_result(call_id, analysis)
        except Exception as exc:
            raise PipelineStepError(current_step, exc) from exc

        # 5. Telegram bildirishnoma
        current_step = "notify"
        elapsed = time.monotonic() - started_at
        logger.info("[%s] Bosqich 5: Telegram bildirishnoma", call_id)
        try:
            await send_notification(payload, analysis, elapsed_seconds=elapsed)
        except Exception as exc:
            raise PipelineStepError(current_step, exc) from exc

        total = time.monotonic() - started_at
        logger.info(
            "[%s] Pipeline yakunlandi: score=%d, jami vaqt=%.2fs",
            call_id,
            analysis.score,
            total,
        )

    except PipelineStepError as step_error:
        await _handle_failure(payload, step_error.step, step_error.original)
    except Exception as exc:
        await _handle_failure(payload, current_step, exc)


class PipelineStepError(Exception):
    """Qaysi bosqichda xato bo'lganini saqlash uchun ichki xato turi."""

    def __init__(self, step: str, original: BaseException) -> None:
        super().__init__(f"Pipeline xatosi bosqichda '{step}': {original}")
        self.step = step
        self.original = original


async def _handle_failure(
    payload: WebhookPayload,
    step: str,
    error: BaseException,
) -> None:
    """Pipeline xatosini cleanup qiladi: DB, CRM, Telegram ga xato yozadi.

    Cleanup ichidagi har bir chaqiriq alohida try/except bilan o'ralgan —
    bittasi yiqilsa keyingilar ishlashda davom etadi.
    """

    call_id = payload.call_id
    error_text = f"[{step}] {error}"

    logger.error("[%s] Pipeline xato bilan tugadi: %s", call_id, error_text)

    try:
        await save_error(call_id, error_text, agent_id=payload.agent_id)
    except Exception:
        logger.exception("[%s] Cleanup: save_error muvaffaqiyatsiz", call_id)

    try:
        await update_crm_with_result(call_id, None, error=error_text)
    except Exception:
        logger.exception("[%s] Cleanup: CRM ga xato yozish muvaffaqiyatsiz", call_id)

    try:
        await send_error_notification(call_id, payload.agent_id, error_text)
    except Exception:
        logger.exception("[%s] Cleanup: Telegram xato xabari muvaffaqiyatsiz", call_id)
