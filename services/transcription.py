"""OpenAI Whisper orqali audio fayllarni matnga o'girish xizmati.

Katta fayllar (>24MB) `pydub` yordamida 10 daqiqalik bo'laklarga bo'linadi va
`asyncio.gather` bilan parallel yuboriladi. Vaqtinchalik bo'laklar `/tmp/`
papkasida saqlanadi va so'rovdan keyin o'chiriladi.
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from pathlib import Path
from typing import List, Optional

import httpx

from config.settings import settings

logger = logging.getLogger(__name__)

WHISPER_API_URL = "https://api.openai.com/v1/audio/transcriptions"
WHISPER_MODEL = "whisper-1"
WHISPER_TIMEOUT_SECONDS = 180

SUPPORTED_FORMATS = {".mp3", ".mp4", ".wav", ".m4a", ".ogg", ".webm", ".flac"}

CHUNK_SIZE_THRESHOLD_BYTES = 24 * 1024 * 1024
CHUNK_DURATION_MS = 10 * 60 * 1000

MAX_RETRIES = 3
RETRY_DELAY_SECONDS = 5

TMP_DIR = Path("/tmp")


async def mock_transcribe(audio_path: str) -> str:
    """Real Whisper o'rniga 2 soniya kutib namuna transkript qaytaradi.

    `MOCK_MODE=true` bo'lganda ishlatiladi. Audio fayl mavjud bo'lmasligi
    mumkin — tekshirilmaydi.
    """

    logger.info("[MOCK] Transkriptsiya simulyatsiyasi: %s", audio_path)
    await asyncio.sleep(2)
    return (
        "Sotuvchi: Assalomu alaykum, ismim Sardor, Texno Market kompaniyasidan "
        "qo'ng'iroq qilyapman. "
        "Mijoz: Ha, eshityapman. "
        "Sotuvchi: Sizga bizning yangi mahsulotimiz haqida aytib bermoqchiman. "
        "Mijoz: Narxi qancha? "
        "Sotuvchi: 500 ming so'm. "
        "Mijoz: Qimmat ekan, boshqa joyda arzonroq bor. "
        "Sotuvchi: Ha, lekin sifatli. "
        "Mijoz: O'ylab ko'raman. "
        "Sotuvchi: Xo'p, xayr."
    )


async def transcribe_audio(audio_path: str) -> str:
    """Audio faylni Whisper API orqali matnga o'giradi.

    `settings.MOCK_MODE=True` bo'lsa fayl tekshirilmaydi va sahta transkript
    qaytariladi.

    Args:
        audio_path: Lokal audio fayl yo'li.

    Returns:
        Transkripsiya qilingan matn (verbose_json javobining `text` maydoni).

    Raises:
        FileNotFoundError: Fayl mavjud bo'lmasa (mock rejimda emas).
        ValueError: Format qo'llab-quvvatlanmasa.
        RuntimeError: Whisper API barcha urinishlardan keyin xato bersa.
    """

    if settings.MOCK_MODE:
        return await mock_transcribe(audio_path)

    path = Path(audio_path)

    if not path.exists():
        msg = f"Audio fayl topilmadi: {audio_path}"
        logger.error(msg)
        raise FileNotFoundError(msg)

    suffix = path.suffix.lower()
    if suffix not in SUPPORTED_FORMATS:
        msg = (
            f"Qo'llab-quvvatlanmaydigan format: {suffix}. "
            f"Ruxsat etilganlar: {sorted(SUPPORTED_FORMATS)}"
        )
        logger.error(msg)
        raise ValueError(msg)

    file_size = path.stat().st_size
    logger.info(
        "Transkriptsiya boshlandi: %s (%.2f MB)",
        path.name,
        file_size / (1024 * 1024),
    )

    if file_size <= CHUNK_SIZE_THRESHOLD_BYTES:
        text = await _transcribe_single_file(path)
    else:
        logger.info(
            "Fayl 24MB dan katta (%.2f MB) — bo'laklarga bo'linadi",
            file_size / (1024 * 1024),
        )
        text = await _transcribe_in_chunks(path)

    logger.info(
        "Transkriptsiya yakunlandi: %s (matn uzunligi: %d belgi)",
        path.name,
        len(text),
    )
    return text


async def _transcribe_in_chunks(path: Path) -> str:
    """Faylni bo'laklarga bo'lib parallel transkriptsiya qiladi va birlashtiradi."""

    chunk_paths = await asyncio.to_thread(_split_audio_to_chunks, path)
    logger.info("Fayl %d ta bo'lakka bo'lindi: %s", len(chunk_paths), path.name)

    try:
        tasks = [_transcribe_single_file(chunk) for chunk in chunk_paths]
        chunk_texts = await asyncio.gather(*tasks)
    finally:
        for chunk in chunk_paths:
            try:
                chunk.unlink(missing_ok=True)
            except OSError as exc:
                logger.warning(
                    "Vaqtinchalik fayl o'chirilmadi: %s (%s)", chunk, exc
                )

    return " ".join(part.strip() for part in chunk_texts if part).strip()


def _split_audio_to_chunks(path: Path) -> List[Path]:
    """`pydub` bilan audio ni 10 daqiqalik bo'laklarga bo'lib `/tmp/` ga yozadi.

    Bloklovchi operatsiya — async kontekstda `asyncio.to_thread` bilan
    chaqirilishi kerak. `pydub` lazy import qilinadi — modul Python 3.13 da
    ishlatish uchun `audioop` ga bog'liq, va u faqat shu yerda kerak bo'ladi.
    """

    from pydub import AudioSegment

    TMP_DIR.mkdir(parents=True, exist_ok=True)

    audio = AudioSegment.from_file(str(path))
    base_name = f"{path.stem}_{uuid.uuid4().hex}"
    chunk_paths: List[Path] = []

    for index, start_ms in enumerate(range(0, len(audio), CHUNK_DURATION_MS)):
        chunk = audio[start_ms : start_ms + CHUNK_DURATION_MS]
        chunk_path = TMP_DIR / f"{base_name}_part{index:03d}.mp3"
        chunk.export(str(chunk_path), format="mp3")
        chunk_paths.append(chunk_path)

    return chunk_paths


async def _transcribe_single_file(path: Path) -> str:
    """Bitta faylni Whisper API ga yuboradi.

    `MAX_RETRIES` marta urinadi, har safar `RETRY_DELAY_SECONDS` soniya kutadi.
    """

    last_error: Optional[BaseException] = None

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            return await _send_to_whisper(path)
        except httpx.HTTPError as exc:
            last_error = exc
            logger.error(
                "Whisper API xatosi (urinish %d/%d) %s: %s",
                attempt,
                MAX_RETRIES,
                path.name,
                exc,
            )
        except Exception as exc:
            last_error = exc
            logger.exception(
                "Kutilmagan transkriptsiya xatosi (urinish %d/%d) %s",
                attempt,
                MAX_RETRIES,
                path.name,
            )

        if attempt < MAX_RETRIES:
            await asyncio.sleep(RETRY_DELAY_SECONDS)

    msg = f"Transkriptsiya muvaffaqiyatsiz tugadi: {path.name} ({last_error})"
    logger.error(msg)
    raise RuntimeError(msg) from last_error


async def _send_to_whisper(path: Path) -> str:
    """Whisper API ga bitta so'rov yuboradi va `text` maydonini qaytaradi."""

    headers = {"Authorization": f"Bearer {settings.OPENAI_API_KEY}"}
    data = {
        "model": WHISPER_MODEL,
        "language": settings.WHISPER_LANGUAGE,
        "response_format": "verbose_json",
    }

    file_bytes = await asyncio.to_thread(path.read_bytes)
    files = {"file": (path.name, file_bytes, "application/octet-stream")}

    async with httpx.AsyncClient(timeout=WHISPER_TIMEOUT_SECONDS) as client:
        response = await client.post(
            WHISPER_API_URL,
            headers=headers,
            data=data,
            files=files,
        )
        response.raise_for_status()
        payload = response.json()

    text = payload.get("text")
    if not isinstance(text, str):
        raise RuntimeError(
            f"Whisper javobida `text` maydoni topilmadi: {payload!r}"
        )
    return text
