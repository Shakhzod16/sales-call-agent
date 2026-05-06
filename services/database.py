"""PostgreSQL (Supabase) ma'lumotlar bazasi — `asyncpg` connection pool.

`call_analyses` jadvalidagi yozuvlar va `agent_stats` orqali sotuvchi statistikasi.
Postgres tomonida `refresh_agent_stats(agent_id)` chaqiriladi.

Eslatma: `MOCK_MODE` bu modulga ta'sir qilmaydi — bazaga har doim ulanadi
(AI mock faqat `transcription` / `analysis` modullarida).
"""

from __future__ import annotations

import json
import logging
from typing import Any, Optional

from config.settings import settings
from models.schemas import AnalysisResult, WebhookPayload

logger = logging.getLogger(__name__)

# Connection pool — `init_db()` chaqirilganda yaratiladi.
_pool: Optional[Any] = None

# ---------------------------------------------------------------------------
# SQL so'rovlari (Supabase / PostgreSQL)
# ---------------------------------------------------------------------------

UPSERT_RESULT_SQL = """
INSERT INTO call_analyses (
    call_id, agent_id, agent_name, audio_path, duration, customer_phone,
    transcript, score, analysis_json, stage_scores,
    status, error_message, updated_at
) VALUES (
    $1, $2, $3, $4, $5, $6,
    $7, $8, $9::jsonb, $10::jsonb,
    'done', NULL, NOW()
)
ON CONFLICT (call_id) DO UPDATE SET
    agent_id       = EXCLUDED.agent_id,
    agent_name     = COALESCE(EXCLUDED.agent_name,     call_analyses.agent_name),
    audio_path     = COALESCE(EXCLUDED.audio_path,     call_analyses.audio_path),
    duration       = COALESCE(EXCLUDED.duration,       call_analyses.duration),
    customer_phone = COALESCE(EXCLUDED.customer_phone, call_analyses.customer_phone),
    transcript     = EXCLUDED.transcript,
    score          = EXCLUDED.score,
    analysis_json  = EXCLUDED.analysis_json,
    stage_scores   = EXCLUDED.stage_scores,
    status         = 'done',
    error_message  = NULL,
    updated_at     = NOW();
"""


SAVE_ERROR_SQL = """
INSERT INTO call_analyses (call_id, agent_id, status, error_message, updated_at)
VALUES ($1, $2, 'error', $3, NOW())
ON CONFLICT (call_id) DO UPDATE SET
    agent_id      = COALESCE(EXCLUDED.agent_id, call_analyses.agent_id),
    status        = 'error',
    error_message = EXCLUDED.error_message,
    updated_at    = NOW();
"""


GET_BY_CALL_ID_SQL = """
SELECT id, call_id, agent_id, agent_name, audio_path, duration, customer_phone,
       transcript, score, analysis_json, stage_scores,
       status, error_message, created_at, updated_at
FROM call_analyses
WHERE call_id = $1;
"""


GET_AGENT_STATS_FROM_TABLE_SQL = """
SELECT agent_id, agent_name, total_calls, average_score,
       critical_errors_avg, last_call_at, updated_at
FROM agent_stats
WHERE agent_id = $1;
"""


COMPUTE_AGENT_STATS_SQL = """
SELECT
    COUNT(*)::int                                         AS total_calls,
    AVG(score)::float                                     AS average_score,
    AVG((analysis_json->>'critical_count')::int)::float   AS critical_errors_avg,
    MAX(agent_name)                                       AS agent_name,
    MAX(created_at)                                       AS last_call_at
FROM call_analyses
WHERE agent_id = $1
  AND status   = 'done'
  AND created_at >= NOW() - ($2::int * INTERVAL '1 day');
"""


RECENT_CALLS_SQL = """
SELECT call_id, agent_id, agent_name, customer_phone, duration,
       score, status, error_message, created_at, updated_at
FROM call_analyses
ORDER BY created_at DESC
LIMIT $1;
"""


DASHBOARD_TODAY_SQL = """
SELECT
    COUNT(*)::int                                                  AS today_calls,
    AVG(score)::float                                              AS average_score,
    COALESCE(SUM((analysis_json->>'critical_count')::int), 0)::int AS critical_count
FROM call_analyses
WHERE status     = 'done'
  AND created_at >= CURRENT_DATE;
"""


TOP_AGENT_TODAY_SQL = """
SELECT agent_id,
       MAX(agent_name)        AS agent_name,
       AVG(score)::float      AS average_score,
       COUNT(*)::int          AS calls
FROM call_analyses
WHERE status     = 'done'
  AND created_at >= CURRENT_DATE
GROUP BY agent_id
ORDER BY average_score DESC NULLS LAST
LIMIT 1;
"""


ALL_AGENTS_FROM_TABLE_SQL = """
SELECT agent_id, agent_name, total_calls, average_score,
       critical_errors_avg, last_call_at
FROM agent_stats
ORDER BY average_score DESC NULLS LAST;
"""


ALL_AGENTS_COMPUTE_SQL = """
SELECT
    agent_id,
    MAX(agent_name)                                       AS agent_name,
    COUNT(*)::int                                         AS total_calls,
    AVG(score)::float                                     AS average_score,
    AVG((analysis_json->>'critical_count')::int)::float   AS critical_errors_avg,
    MAX(created_at)                                       AS last_call_at
FROM call_analyses
WHERE status = 'done'
GROUP BY agent_id
ORDER BY average_score DESC NULLS LAST;
"""


# ---------------------------------------------------------------------------
# Pool boshqaruvi
# ---------------------------------------------------------------------------
def _needs_ssl(dsn: str) -> bool:
    """Lokal docker/localhost uchun SSL o'chiriladi; Supabase va boshqalar uchun yoqiladi."""

    lowered = dsn.lower()
    for marker in ("localhost", "127.0.0.1", "@postgres:", "@postgres/"):
        if marker in lowered:
            return False
    return True


async def init_db() -> None:
    """Connection pool yaratadi. FastAPI startup eventida bir marta chaqiriladi."""

    import asyncpg

    global _pool
    if _pool is not None:
        return

    dsn = settings.DATABASE_URL
    pool_kwargs: dict[str, Any] = {
        "dsn": dsn,
        "min_size": 1,
        "max_size": 5,
        "command_timeout": 30,
    }
    if _needs_ssl(dsn):
        pool_kwargs["ssl"] = "require"

    try:
        _pool = await asyncpg.create_pool(**pool_kwargs)
    except Exception:
        logger.exception("PostgreSQL pool yaratilmadi (DATABASE_URL ni tekshiring)")
        raise

    async with _pool.acquire() as conn:
        version = await conn.fetchval("SELECT version();")
    logger.info("PostgreSQL pool tayyor (%s)", str(version).split(",", 1)[0])


async def close_db() -> None:
    """Pool ni yopadi (shutdown da chaqirish uchun)."""

    global _pool
    if _pool is not None:
        await _pool.close()
        _pool = None
        logger.info("PostgreSQL pool yopildi")


def _get_pool() -> Any:
    if _pool is None:
        raise RuntimeError("init_db() chaqirilmagan — pool mavjud emas")
    return _pool


async def _refresh_agent_stats(conn: Any, agent_id: Optional[str]) -> None:
    if not agent_id:
        return
    try:
        await conn.execute("SELECT refresh_agent_stats($1);", agent_id)
    except Exception as exc:
        logger.warning(
            "refresh_agent_stats(%s) muvaffaqiyatsiz: %s — keyinroq qayta urinadi",
            agent_id,
            exc,
        )


# ---------------------------------------------------------------------------
# Yozuv operatsiyalari
# ---------------------------------------------------------------------------
async def save_analysis_result(
    call_id: str,
    payload: WebhookPayload,
    transcript: str,
    analysis: AnalysisResult,
) -> None:
    """Tahlil natijasini upsert qiladi va `agent_stats` ni yangilaydi."""

    pool = _get_pool()
    analysis_json = analysis.model_dump_json()
    stage_scores_json = (
        analysis.stage_scores.model_dump_json() if analysis.stage_scores else None
    )

    async with pool.acquire() as conn:
        async with conn.transaction():
            await conn.execute(
                UPSERT_RESULT_SQL,
                call_id,
                payload.agent_id,
                payload.agent_name,
                payload.audio_path,
                payload.duration,
                payload.customer_phone,
                transcript,
                analysis.score,
                analysis_json,
                stage_scores_json,
            )
            await _refresh_agent_stats(conn, payload.agent_id)

    logger.info("[%s] Tahlil natijasi DB ga saqlandi (agent=%s)", call_id, payload.agent_id)


async def save_error(call_id: str, error_message: str, agent_id: Optional[str] = None) -> None:
    """Pipeline xatosini `status='error'` va `error_message` bilan yozadi."""

    pool = _get_pool()
    async with pool.acquire() as conn:
        async with conn.transaction():
            await conn.execute(SAVE_ERROR_SQL, call_id, agent_id, error_message)
            await _refresh_agent_stats(conn, agent_id)
    logger.error("[%s] DB ga xato yozildi: %s", call_id, error_message)


# ---------------------------------------------------------------------------
# O'qish operatsiyalari
# ---------------------------------------------------------------------------
def _parse_jsonb(value: Any) -> Any:
    if value is None or not isinstance(value, str):
        return value
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return value


async def get_analysis_by_call_id(call_id: str) -> Optional[dict[str, Any]]:
    """`call_id` bo'yicha yozuvni o'qib dict qaytaradi (yo'q bo'lsa `None`)."""

    pool = _get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(GET_BY_CALL_ID_SQL, call_id)

    if row is None:
        return None

    record = dict(row)
    record["analysis_json"] = _parse_jsonb(record.get("analysis_json"))
    record["stage_scores"] = _parse_jsonb(record.get("stage_scores"))
    return record


async def get_agent_stats(agent_id: str, days: int = 30) -> dict[str, Any]:
    """Sotuvchi statistikasi — avval `agent_stats`, bo'sh bo'lsa `call_analyses` fallback."""

    pool = _get_pool()
    async with pool.acquire() as conn:
        agg = await conn.fetchrow(GET_AGENT_STATS_FROM_TABLE_SQL, agent_id)
        if agg is not None and (agg["total_calls"] or 0) > 0:
            return {
                "agent_id": agg["agent_id"],
                "agent_name": agg["agent_name"],
                "days": days,
                "total_calls": int(agg["total_calls"] or 0),
                "average_score": (
                    float(agg["average_score"]) if agg["average_score"] is not None else None
                ),
                "critical_errors_avg": (
                    float(agg["critical_errors_avg"])
                    if agg["critical_errors_avg"] is not None
                    else None
                ),
                "last_call_at": agg["last_call_at"],
                "source": "agent_stats",
            }

        row = await conn.fetchrow(COMPUTE_AGENT_STATS_SQL, agent_id, days)

    return {
        "agent_id": agent_id,
        "agent_name": row["agent_name"] if row else None,
        "days": days,
        "total_calls": int(row["total_calls"] or 0) if row else 0,
        "average_score": (
            float(row["average_score"]) if row and row["average_score"] is not None else None
        ),
        "critical_errors_avg": (
            float(row["critical_errors_avg"])
            if row and row["critical_errors_avg"] is not None
            else None
        ),
        "last_call_at": row["last_call_at"] if row else None,
        "source": "computed",
    }


async def get_recent_calls(limit: int = 10) -> list[dict[str, Any]]:
    """Oxirgi `limit` ta qo'ng'iroq (yangi-eski tartib)."""

    pool = _get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(RECENT_CALLS_SQL, limit)
    return [dict(row) for row in rows]


async def get_dashboard_stats() -> dict[str, Any]:
    """Bugungi qisqa statistika."""

    pool = _get_pool()
    async with pool.acquire() as conn:
        summary = await conn.fetchrow(DASHBOARD_TODAY_SQL)
        top = await conn.fetchrow(TOP_AGENT_TODAY_SQL)

    return {
        "today_calls": int(summary["today_calls"] or 0),
        "average_score": (
            float(summary["average_score"]) if summary["average_score"] is not None else None
        ),
        "critical_count": int(summary["critical_count"] or 0),
        "top_agent": (
            {
                "agent_id": top["agent_id"],
                "agent_name": top["agent_name"],
                "average_score": float(top["average_score"]),
                "calls": int(top["calls"]),
            }
            if top
            else None
        ),
    }


async def get_all_agents() -> list[dict[str, Any]]:
    """Barcha sotuvchilar bo'yicha agregat statistika."""

    pool = _get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(ALL_AGENTS_FROM_TABLE_SQL)
        if not rows:
            rows = await conn.fetch(ALL_AGENTS_COMPUTE_SQL)
    return [dict(row) for row in rows]
