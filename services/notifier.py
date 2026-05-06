"""Telegram orqali menejerga bildirishnoma yuborish xizmati.

`python-telegram-bot` v21 ishlatadi. Markdown formatlash bilan xabar yuboradi.
Notifier xatolari pipeline ni to'xtatmaydi — barcha funksiyalar try/except
bilan o'ralgan.
"""

from __future__ import annotations

import logging
from typing import Iterable, Optional

from telegram import Bot
from telegram.constants import ParseMode
from telegram.error import TelegramError

from config.settings import settings
from models.schemas import AnalysisResult, IssueLevel, WebhookPayload

logger = logging.getLogger(__name__)

TELEGRAM_MAX_MESSAGE_LENGTH = 4096

_bot: Optional[Bot] = None


def _get_bot() -> Bot:
    """Bot ni lazy yaratadi va qayta ishlatadi."""

    global _bot
    if _bot is None:
        _bot = Bot(token=settings.TELEGRAM_BOT_TOKEN)
    return _bot


def _escape_markdown(text: str) -> str:
    """Telegram Markdown V1 uchun maxsus belgilarni ekranlash."""

    if not text:
        return ""
    for ch in ("_", "*", "`", "["):
        text = text.replace(ch, f"\\{ch}")
    return text


def _truncate(text: str, limit: int = TELEGRAM_MAX_MESSAGE_LENGTH) -> str:
    """Telegram limitiga sig'maydigan matnni qisqartiradi."""

    if len(text) <= limit:
        return text
    return text[: limit - 20] + "\n\n... (qisqartirildi)"


async def _send(text: str) -> None:
    """Markdown rejimida xabar yuboradi. Xatolarda log yozadi, exception ko'tarmaydi."""

    try:
        bot = _get_bot()
        await bot.send_message(
            chat_id=settings.TELEGRAM_CHAT_ID,
            text=_truncate(text),
            parse_mode=ParseMode.MARKDOWN,
            disable_web_page_preview=True,
        )
    except TelegramError as exc:
        logger.error("Telegram xato (TelegramError): %s", exc)
    except Exception:
        logger.exception("Telegram xabar yuborishda kutilmagan xato")

async def send_notification(
    payload: WebhookPayload,
    analysis: AnalysisResult,
    elapsed_seconds: float,
) -> None:
    """Tahlil tayyor bo'lganda menejerga formatlanagan xabar yuboradi."""

    seller = _escape_markdown(payload.agent_name or payload.agent_id)
    customer = _escape_markdown(payload.customer_phone or "Noma'lum")
    duration = payload.duration if payload.duration is not None else 0
    summary_safe = _escape_markdown(analysis.summary)

    positive_block = _format_positive_aspects(analysis.positive_aspects)
    critical_block = _format_issues_by_level(analysis, IssueLevel.CRITICAL)
    tips_block = _format_issues_by_level(analysis, IssueLevel.TIP)

    crm_link = (
        f"{settings.CRM_API_URL.rstrip('/')}/calls/{payload.call_id}"
    )

    text = (
        f"📞 *Qo'ng'iroq tahlili tayyor*\n"
        f"\n"
        f"👤 Sotuvchi: {seller}\n"
        f"📱 Mijoz: {customer}\n"
        f"⏱ Davomiylik: {duration} soniya\n"
        f"⚡ Tahlil vaqti: {elapsed_seconds:.1f}s\n"
        f"\n"
        f"📊 *Natija: {analysis.score}/100*\n"
        f"🎯 Sotish ehtimoli: {_escape_markdown(analysis.sale_probability)}\n"
        f"\n"
        f"📝 _{summary_safe}_\n"
        f"\n"
        f"✅ Yaxshi tomonlar:\n{positive_block}\n"
        f"\n"
        f"⚠️ Jiddiy xatolar ({analysis.critical_count} ta):\n{critical_block}\n"
        f"\n"
        f"💡 Tavsiyalar ({analysis.tip_count} ta):\n{tips_block}\n"
        f"\n"
        f"🔗 CRM da ko'rish: {crm_link}"
    )

    await _send(text)


async def send_error_notification(
    call_id: str,
    agent_id: str,
    error_message: str,
) -> None:
    """Pipeline xatosi haqida menejerga xabar yuboradi."""

    text = (
        f"❌ *Tahlil amalga oshmadi*\n"
        f"\n"
        f"🆔 Call ID: `{call_id}`\n"
        f"👤 Sotuvchi: {_escape_markdown(agent_id)}\n"
        f"\n"
        f"💬 Xato:\n```\n{error_message}\n```"
    )
    await _send(text)


async def send_daily_summary(stats_list: Iterable[dict]) -> None:
    """Kunlik xulosa: barcha sotuvchilar bo'yicha qisqa statistika."""

    rows = list(stats_list)

    if not rows:
        await _send("📊 *Kunlik hisobot*\n\nBugun tahlil qilingan qo'ng'iroqlar yo'q.")
        return

    lines = ["📊 *Kunlik hisobot — sotuvchilar bo'yicha*", ""]
    for stats in rows:
        agent = _escape_markdown(str(stats.get("agent_id", "—")))
        total = stats.get("total_calls", 0)
        avg_score = stats.get("average_score")
        crit_avg = stats.get("critical_errors_avg")

        avg_score_text = f"{avg_score:.1f}" if isinstance(avg_score, (int, float)) else "—"
        crit_avg_text = f"{crit_avg:.2f}" if isinstance(crit_avg, (int, float)) else "—"

        lines.append(
            f"👤 *{agent}* — qo'ng'iroqlar: {total}, "
            f"o'rtacha: {avg_score_text}/100, "
            f"jiddiy xatolar (o'rt.): {crit_avg_text}"
        )

    await _send("\n".join(lines))


def _format_positive_aspects(aspects: list[str]) -> str:
    if not aspects:
        return "_yo'q_"
    return "\n".join(f"  • {_escape_markdown(item)}" for item in aspects)


def _format_issues_by_level(
    analysis: AnalysisResult, level: IssueLevel
) -> str:
    """`category: description` shaklida tegishli darajadagi issuelar ro'yxati."""

    filtered = [issue for issue in analysis.issues if issue.level == level]
    if not filtered:
        return "_yo'q_"

    return "\n".join(
        f"  • {_escape_markdown(issue.category)}: {_escape_markdown(issue.description)}"
        for issue in filtered
    )
