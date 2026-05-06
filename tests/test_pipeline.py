"""Sales Call Agent uchun async testlar.

Barcha external chaqiruvlar (Whisper, Claude, DB, CRM, Telegram) `unittest.mock`
bilan qoplanadi — testlar tarmoqsiz va realtime API kalitlarisiz ishlaydi.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from models.schemas import AnalysisResult, IssueLevel, WebhookPayload


# ---------------------------------------------------------------------------
# 1. Webhook — muvaffaqiyatli holat
# ---------------------------------------------------------------------------
def test_webhook_success(monkeypatch, mock_payload: WebhookPayload) -> None:
    """POST /webhook/new-call — to'g'ri X-API-Key bilan 'queued' qaytadi."""

    monkeypatch.setattr("main.init_db", AsyncMock())
    monkeypatch.setattr("main.close_db", AsyncMock())
    monkeypatch.setattr("main.run_analysis_pipeline", AsyncMock())

    from main import app

    with TestClient(app) as client:
        response = client.post(
            "/webhook/new-call",
            headers={"X-API-Key": "test-secret"},
            json=mock_payload.model_dump(),
        )

    assert response.status_code in (200, 202)
    body = response.json()
    assert body["status"] == "queued"
    assert body["call_id"] == mock_payload.call_id


def test_webhook_unauthorized(monkeypatch, mock_payload: WebhookPayload) -> None:
    """X-API-Key noto'g'ri bo'lsa 401 qaytishi kerak."""

    monkeypatch.setattr("main.init_db", AsyncMock())
    monkeypatch.setattr("main.close_db", AsyncMock())

    from main import app

    with TestClient(app) as client:
        response = client.post(
            "/webhook/new-call",
            headers={"X-API-Key": "wrong-secret"},
            json=mock_payload.model_dump(),
        )

    assert response.status_code == 401


# ---------------------------------------------------------------------------
# 2. Webhook — mavjud bo'lmagan audio fayl (pipeline crash bo'lmasligi)
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_webhook_missing_audio(monkeypatch) -> None:
    """Mavjud bo'lmagan audio_path — pipeline xatoni ushlasin va crash bo'lmasin."""

    save_error_mock = AsyncMock()
    update_crm_mock = AsyncMock()
    notifier_mock = AsyncMock()

    monkeypatch.setattr("agent.pipeline.save_error", save_error_mock)
    monkeypatch.setattr("agent.pipeline.update_crm_with_result", update_crm_mock)
    monkeypatch.setattr("agent.pipeline.send_error_notification", notifier_mock)

    from agent.pipeline import run_analysis_pipeline

    payload = WebhookPayload(
        call_id="missing-audio-1",
        agent_id="agent-1",
        audio_path="/tmp/this-file-does-not-exist-12345.mp3",
    )

    # Pipeline hech qanday exception ko'tarmasligi kerak
    await run_analysis_pipeline(payload)

    # Cleanup chaqiruvlari amalga oshganini tekshiramiz
    save_error_mock.assert_awaited_once()
    update_crm_mock.assert_awaited_once()
    notifier_mock.assert_awaited_once()

    # CRM ga xato bilan yuborilganini tekshiramiz
    crm_call_kwargs = update_crm_mock.await_args.kwargs
    assert crm_call_kwargs.get("error") is not None


# ---------------------------------------------------------------------------
# 3. Whisper transkriptsiya — kichik fayl + mock
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_transcription_small_file(monkeypatch, tmp_path) -> None:
    """1MB hajmli mock audio fayl + sahta Whisper javobi → matn qaytarilsin."""

    audio_file = tmp_path / "small.wav"
    audio_file.write_bytes(b"\x00" * 1024 * 1024)

    expected_text = "Bu sahta transkript matni."

    async def fake_send_to_whisper(path):
        assert path.exists()
        return expected_text

    monkeypatch.setattr(
        "services.transcription._send_to_whisper", fake_send_to_whisper
    )

    from services.transcription import transcribe_audio

    result = await transcribe_audio(str(audio_file))
    assert result == expected_text


@pytest.mark.asyncio
async def test_transcription_unsupported_format(tmp_path) -> None:
    """Qo'llab-quvvatlanmaydigan format ValueError ko'tarsin."""

    bad = tmp_path / "song.txt"
    bad.write_bytes(b"not audio")

    from services.transcription import transcribe_audio

    with pytest.raises(ValueError):
        await transcribe_audio(str(bad))


@pytest.mark.asyncio
async def test_transcription_missing_file() -> None:
    """Mavjud bo'lmagan fayl — FileNotFoundError."""

    from services.transcription import transcribe_audio

    with pytest.raises(FileNotFoundError):
        await transcribe_audio("/tmp/nonexistent-audio-9999.mp3")


# ---------------------------------------------------------------------------
# 4. Claude tahlil parsing
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_analysis_parsing(
    monkeypatch, mock_transcript: str, claude_json_response: str
) -> None:
    """Mock Claude javobi → AnalysisResult to'g'ri parse bo'lsin."""

    fake_block = MagicMock()
    fake_block.text = claude_json_response

    fake_message = MagicMock()
    fake_message.content = [fake_block]

    fake_client = MagicMock()
    fake_client.messages.create = AsyncMock(return_value=fake_message)

    monkeypatch.setattr("services.analysis._get_client", lambda: fake_client)

    from services.analysis import analyze_transcript

    result = await analyze_transcript(
        transcript=mock_transcript,
        call_id="parse-test-1",
        agent_id="agent-007",
        duration=180,
    )

    assert isinstance(result, AnalysisResult)
    assert isinstance(result.score, int)
    assert result.score == 82
    assert len(result.issues) == 2
    assert len(result.positive_aspects) == 2
    assert result.language_detected == "uz"

    # Counts issues ro'yxatidan qayta hisoblangan
    assert result.critical_count == 1
    assert result.tip_count == 1
    assert result.warning_count == 0

    # Tekshiruv: critical issue mavjud
    levels = {issue.level for issue in result.issues}
    assert IssueLevel.CRITICAL in levels


# ---------------------------------------------------------------------------
# 5. Score 0-100 oralig'i
# ---------------------------------------------------------------------------
def test_analysis_score_range() -> None:
    """AnalysisResult.score 0..100 oralig'idan tashqarida bo'lsa rad etilsin."""

    base_kwargs = dict(
        confidence_level="high",
        sale_probability="medium",
        summary="test",
        issues=[],
        positive_aspects=[],
        critical_count=0,
        warning_count=0,
        tip_count=0,
        language_detected="uz",
    )

    for valid_score in (0, 50, 100):
        result = AnalysisResult(score=valid_score, **base_kwargs)
        assert 0 <= result.score <= 100

    for invalid_score in (-1, 101, 200):
        with pytest.raises(ValidationError):
            AnalysisResult(score=invalid_score, **base_kwargs)


# ---------------------------------------------------------------------------
# 6. To'liq pipeline — barcha external chaqiruvlar mock qilingan
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_full_pipeline_mock(
    monkeypatch,
    mock_payload: WebhookPayload,
    mock_transcript: str,
    mock_analysis: AnalysisResult,
) -> None:
    """Barcha bosqichlar mock + pipeline to'liq tugashi va har bir bosqich chaqirilishi."""

    transcribe_mock = AsyncMock(return_value=mock_transcript)
    analyze_mock = AsyncMock(return_value=mock_analysis)
    save_db_mock = AsyncMock()
    crm_mock = AsyncMock()
    notify_mock = AsyncMock()

    monkeypatch.setattr("agent.pipeline.transcribe_audio", transcribe_mock)
    monkeypatch.setattr("agent.pipeline.analyze_transcript", analyze_mock)
    monkeypatch.setattr("agent.pipeline.save_analysis_result", save_db_mock)
    monkeypatch.setattr("agent.pipeline.update_crm_with_result", crm_mock)
    monkeypatch.setattr("agent.pipeline.send_notification", notify_mock)

    # Cleanup chaqirilmasligi kerak (xato yo'q)
    save_error_mock = AsyncMock()
    error_notify_mock = AsyncMock()
    monkeypatch.setattr("agent.pipeline.save_error", save_error_mock)
    monkeypatch.setattr(
        "agent.pipeline.send_error_notification", error_notify_mock
    )

    from agent.pipeline import run_analysis_pipeline

    await run_analysis_pipeline(mock_payload)

    # Asosiy oqim chaqiriqlari
    transcribe_mock.assert_awaited_once_with(mock_payload.audio_path)
    analyze_mock.assert_awaited_once()
    save_db_mock.assert_awaited_once()
    crm_mock.assert_awaited_once()
    notify_mock.assert_awaited_once()

    # CRM ga error=None bilan (muvaffaqiyatli holat) yuborilgan
    crm_kwargs = crm_mock.await_args.kwargs
    crm_args = crm_mock.await_args.args
    assert (crm_kwargs.get("error") is None) and (
        len(crm_args) >= 2 and crm_args[1] is mock_analysis
    )

    # Cleanup chaqirilmaganini tekshiramiz — xato yo'q
    save_error_mock.assert_not_awaited()
    error_notify_mock.assert_not_awaited()


@pytest.mark.asyncio
async def test_pipeline_short_transcript_skips(
    monkeypatch, mock_payload: WebhookPayload
) -> None:
    """30 belgidan qisqa transkript bo'lsa — qolgan bosqichlar o'tkazib yuboriladi."""

    monkeypatch.setattr(
        "agent.pipeline.transcribe_audio", AsyncMock(return_value="qisqa")
    )

    analyze_mock = AsyncMock()
    save_db_mock = AsyncMock()
    crm_mock = AsyncMock()
    notify_mock = AsyncMock()
    save_error_mock = AsyncMock()
    error_notify_mock = AsyncMock()

    monkeypatch.setattr("agent.pipeline.analyze_transcript", analyze_mock)
    monkeypatch.setattr("agent.pipeline.save_analysis_result", save_db_mock)
    monkeypatch.setattr("agent.pipeline.update_crm_with_result", crm_mock)
    monkeypatch.setattr("agent.pipeline.send_notification", notify_mock)
    monkeypatch.setattr("agent.pipeline.save_error", save_error_mock)
    monkeypatch.setattr(
        "agent.pipeline.send_error_notification", error_notify_mock
    )

    from agent.pipeline import run_analysis_pipeline

    await run_analysis_pipeline(mock_payload)

    # Hech qaysi keyingi bosqich va cleanup chaqirilmagan
    analyze_mock.assert_not_awaited()
    save_db_mock.assert_not_awaited()
    crm_mock.assert_not_awaited()
    notify_mock.assert_not_awaited()
    save_error_mock.assert_not_awaited()
    error_notify_mock.assert_not_awaited()
