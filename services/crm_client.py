"""CRM bilan ikki tomonlama integratsiya.

- `update_crm_with_result` — tahlil natijasini CRM ga qaytarib yozadi.
- `get_pending_calls`     — tahlil qilinmagan qo'ng'iroqlarni o'qiydi
  (agent restart dan keyin o'tkazib yuborilganlarni qayta ishlash uchun).

Har ikkalasi `httpx.AsyncClient` (timeout=30) va eksponensial backoff bilan
ishlaydi: 2s, 4s, 8s.
"""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable, List, Optional, TypeVar

import httpx

from config.settings import settings
from models.schemas import AnalysisResult, IssueLevel

logger = logging.getLogger(__name__)

CRM_TIMEOUT_SECONDS = 30
MAX_RETRIES = 3
RETRY_DELAYS_SECONDS = (2, 4, 8)
PENDING_LIMIT = 50

T = TypeVar("T")


async def update_crm_with_result(
    call_id: str,
    analysis: Optional[AnalysisResult],
    error: Optional[str] = None,
) -> None:
    """CRM ga tahlil natijasini (yoki xato xabarini) yuboradi.

    Args:
        call_id: CRM tomonidagi qo'ng'iroq identifikatori.
        analysis: Muvaffaqiyatli tahlil natijasi (xato bo'lsa `None`).
        error: Xato xabari (muvaffaqiyatda `None`).
    """

    body = _build_body(analysis, error)
    url = f"{settings.CRM_API_URL.rstrip('/')}/api/calls/{call_id}/analysis"
    headers = {
        "Authorization": f"Bearer {settings.CRM_API_KEY}",
        "Content-Type": "application/json",
    }

    async def _post(client: httpx.AsyncClient) -> httpx.Response:
        response = await client.post(url, headers=headers, json=body)
        response.raise_for_status()
        return response

    await _with_retry(
        _post,
        operation=f"CRM update [{call_id}] status={body['status']}",
    )
    logger.info("[%s] CRM ga natija yuborildi (status=%s)", call_id, body["status"])


async def get_pending_calls() -> List[dict[str, Any]]:
    """CRM dan tahlil qilinmagan qo'ng'iroqlar ro'yxatini oladi.

    Agent restart bo'lganda o'tkazib yuborilgan webhooklarni qayta ishlash uchun.
    """

    url = f"{settings.CRM_API_URL.rstrip('/')}/api/calls"
    headers = {"Authorization": f"Bearer {settings.CRM_API_KEY}"}
    params = {"status": "pending", "limit": PENDING_LIMIT}

    async def _get(client: httpx.AsyncClient) -> httpx.Response:
        response = await client.get(url, headers=headers, params=params)
        response.raise_for_status()
        return response

    response = await _with_retry(_get, operation="CRM get_pending_calls")
    payload = response.json()

    if isinstance(payload, list):
        calls = payload
    elif isinstance(payload, dict):
        calls = payload.get("data") or payload.get("calls") or []
    else:
        calls = []

    logger.info("CRM dan %d ta pending qo'ng'iroq olindi", len(calls))
    return calls


def _build_body(
    analysis: Optional[AnalysisResult], error: Optional[str]
) -> dict[str, Any]:
    """Muvaffaqiyat / xato holatiga qarab yuboriladigan JSON body ni quradi."""

    analyzed_at = datetime.now(timezone.utc).isoformat()

    if error is not None or analysis is None:
        return {
            "status": "analysis_failed",
            "error": error or "noma'lum xato",
            "analyzed_at": analyzed_at,
        }

    critical_issues = [
        issue.model_dump()
        for issue in analysis.issues
        if issue.level == IssueLevel.CRITICAL
    ]
    all_issues = [issue.model_dump() for issue in analysis.issues]

    return {
        "status": "analyzed",
        "score": analysis.score,
        "sale_probability": analysis.sale_probability,
        "summary": analysis.summary,
        "critical_issues": critical_issues,
        "all_issues": all_issues,
        "positive_aspects": analysis.positive_aspects,
        "analyzed_at": analyzed_at,
    }


async def _with_retry(
    func: Callable[[httpx.AsyncClient], Awaitable[T]],
    *,
    operation: str,
) -> T:
    """`MAX_RETRIES` marta urinib chaqiruvni bajaradi (eksponensial backoff: 2s, 4s, 8s).

    Har urinishda yangi `AsyncClient` ochiladi — connection pool muammolaridan
    himoyalanish uchun.
    """

    last_error: Optional[BaseException] = None

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            async with httpx.AsyncClient(timeout=CRM_TIMEOUT_SECONDS) as client:
                return await func(client)
        except httpx.HTTPStatusError as exc:
            last_error = exc
            logger.error(
                "%s — HTTP %d (urinish %d/%d): %s",
                operation,
                exc.response.status_code,
                attempt,
                MAX_RETRIES,
                exc.response.text[:200],
            )
        except httpx.HTTPError as exc:
            last_error = exc
            logger.error(
                "%s — tarmoq xatosi (urinish %d/%d): %s",
                operation,
                attempt,
                MAX_RETRIES,
                exc,
            )
        except Exception as exc:
            last_error = exc
            logger.exception(
                "%s — kutilmagan xato (urinish %d/%d)",
                operation,
                attempt,
                MAX_RETRIES,
            )

        if attempt < MAX_RETRIES:
            delay = RETRY_DELAYS_SECONDS[attempt - 1]
            await asyncio.sleep(delay)

    msg = f"{operation} muvaffaqiyatsiz tugadi: {last_error}"
    logger.error(msg)
    raise RuntimeError(msg) from last_error
