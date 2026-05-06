"""FastAPI ilovasi — sotuv qo'ng'iroqlarini tahlil qiluvchi agent serveri.

Endpointlar:
    POST /webhook/new-call          — CRM dan keladigan yangi qo'ng'iroqlar
    GET  /result/{call_id}          — bitta qo'ng'iroq tahlili
    GET  /agent/{agent_id}/stats    — sotuvchi statistikasi
    POST /admin/reprocess/{call_id} — qayta tahlil (manual)
    GET  /health                    — sog'lik tekshiruvi
"""

from __future__ import annotations

import logging
import time
import uuid
from contextlib import asynccontextmanager
from typing import Any

from fastapi import (
    BackgroundTasks,
    Depends,
    FastAPI,
    HTTPException,
    Header,
    Request,
    status,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from agent.pipeline import run_analysis_pipeline
from config.settings import settings
from models.schemas import WebhookPayload
from services.database import (
    close_db,
    get_agent_stats,
    get_all_agents,
    get_analysis_by_call_id,
    get_dashboard_stats,
    get_recent_calls,
    init_db,
)

APP_VERSION = "1.0.0"


def _setup_logging() -> None:
    logging.basicConfig(
        level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
        format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


_setup_logging()
logger = logging.getLogger("sales-call-agent")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup: DB pool yaratish; Shutdown: pool yopish."""

    logger.info("Sales Call Agent ishga tushmoqda (v%s)", APP_VERSION)
    await init_db()
    logger.info("DB tayyor — server qabul qilishga tayyor")
    try:
        yield
    finally:
        logger.info("Server to'xtatilmoqda — DB pool yopilmoqda")
        await close_db()


app = FastAPI(
    title="Sales Call AI Agent",
    description="Sotuv qo'ng'iroqlarini Whisper + Claude orqali tahlil qiluvchi xizmat",
    version=APP_VERSION,
    lifespan=lifespan,
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:5174",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:5174",
        "https://sales-call-agent-git-main-shakhzod16s-projects.vercel.app",
    ],
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_logging_middleware(request: Request, call_next):
    """Har bir HTTP so'rov uchun kelish/ketish va davomiylik log qiladi."""

    request_id = uuid.uuid4().hex[:8]
    started = time.monotonic()
    logger.info(
        "→ [%s] %s %s (client=%s)",
        request_id,
        request.method,
        request.url.path,
        request.client.host if request.client else "unknown",
    )

    try:
        response = await call_next(request)
    except Exception:
        elapsed = (time.monotonic() - started) * 1000
        logger.exception(
            "← [%s] %s %s — UNHANDLED EXCEPTION (%.1fms)",
            request_id,
            request.method,
            request.url.path,
            elapsed,
        )
        raise

    elapsed = (time.monotonic() - started) * 1000
    logger.info(
        "← [%s] %s %s → %d (%.1fms)",
        request_id,
        request.method,
        request.url.path,
        response.status_code,
        elapsed,
    )
    return response


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Tutilmagan barcha xatolarni 500 bilan qaytaradi."""

    logger.exception("Tutilmagan xato: %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "status": "error",
            "detail": "Server ichida xato yuz berdi",
            "error": str(exc),
        },
    )


def verify_api_key(x_api_key: str | None = Header(default=None)) -> None:
    """X-API-Key header ni `WEBHOOK_SECRET` bilan solishtiradi."""

    if not x_api_key or x_api_key != settings.WEBHOOK_SECRET:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="X-API-Key noto'g'ri yoki yo'q",
        )


@app.get("/health", tags=["system"])
async def health() -> dict[str, str]:
    return {"status": "ok", "version": APP_VERSION}


@app.post("/webhook/new-call", tags=["webhook"])
async def new_call_webhook(
    payload: WebhookPayload,
    background_tasks: BackgroundTasks,
    _: None = Depends(verify_api_key),
) -> dict[str, str]:
    """CRM dan yangi qo'ng'iroqni qabul qiladi va background da tahlil boshlaydi."""

    logger.info(
        "Yangi qo'ng'iroq qabul qilindi: call_id=%s agent_id=%s",
        payload.call_id,
        payload.agent_id,
    )
    background_tasks.add_task(run_analysis_pipeline, payload)
    return {"status": "queued", "call_id": payload.call_id}


@app.get("/result/{call_id}", tags=["query"])
async def get_result(call_id: str) -> dict[str, Any]:
    """Bitta qo'ng'iroq tahlilini qaytaradi (yo'q bo'lsa 404)."""

    record = await get_analysis_by_call_id(call_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"call_id={call_id} topilmadi",
        )
    return record


@app.get("/agent/{agent_id}/stats", tags=["query"])
async def get_agent_statistics(agent_id: str, days: int = 30) -> dict[str, Any]:
    """Sotuvchi bo'yicha oxirgi `days` kundagi statistika."""

    if days <= 0 or days > 365:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="days 1 dan 365 gacha bo'lishi kerak",
        )
    return await get_agent_stats(agent_id, days=days)


@app.get("/calls", tags=["query"])
async def list_recent_calls(limit: int = 10) -> list[dict[str, Any]]:
    """Oxirgi qo'ng'iroqlar — Dashboard jadvali uchun."""

    if limit <= 0 or limit > 200:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="limit 1 dan 200 gacha bo'lishi kerak",
        )
    return await get_recent_calls(limit=limit)


@app.get("/dashboard/stats", tags=["query"])
async def dashboard_stats() -> dict[str, Any]:
    """Bugungi umumiy statistika — Dashboard kartochkalari uchun."""

    return await get_dashboard_stats()


@app.get("/agents", tags=["query"])
async def list_agents() -> list[dict[str, Any]]:
    """Barcha sotuvchilar bo'yicha agregat statistika."""

    return await get_all_agents()


@app.post("/admin/reprocess/{call_id}", tags=["admin"])
async def reprocess_call(
    call_id: str,
    background_tasks: BackgroundTasks,
    _: None = Depends(verify_api_key),
) -> dict[str, str]:
    """Mavjud qo'ng'iroqni qayta tahlil qiladi (DB dan ma'lumotlarni o'qiydi)."""

    record = await get_analysis_by_call_id(call_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"call_id={call_id} DB da topilmadi",
        )

    audio_path = record.get("audio_path")
    if not audio_path:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="DB yozuvida audio_path mavjud emas",
        )

    payload = WebhookPayload(
        call_id=call_id,
        agent_id=record.get("agent_id") or "unknown",
        audio_path=audio_path,
        duration=record.get("duration"),
    )

    logger.info("[%s] Reprocess so'raldi (admin)", call_id)
    background_tasks.add_task(run_analysis_pipeline, payload)
    return {"status": "queued", "call_id": call_id}
