"""Loyiha sozlamalari.

`.env` faylidan o'qiladi va butun loyiha bo'ylab `settings` singleton orqali
ishlatiladi.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Ilova konfiguratsiyasi (environment variable lar)."""

    ANTHROPIC_API_KEY: str
    OPENAI_API_KEY: str

    TELEGRAM_BOT_TOKEN: str
    TELEGRAM_CHAT_ID: str

    # DATABASE_URL default — Supabase session pooler; `.env` dagi qiymat ustun turadi.
    DATABASE_URL: str = (
        "postgresql://postgres.csrfhqlkqmbxwlbblnra:gnbHIVdk5htuFHvg@"
        "aws-1-ap-southeast-1.pooler.supabase.com:5432/postgres"
    )
    REDIS_URL: str = "redis://localhost:6379"

    CRM_API_URL: str
    CRM_API_KEY: str

    WEBHOOK_SECRET: str

    WHISPER_LANGUAGE: str = "uz"
    MAX_AUDIO_SIZE_MB: int = 100
    LOG_LEVEL: str = "INFO"

    # Mock rejim — faqat transcription va analysis modullarida: haqiqiy API
    # chaqirilmaydi. Baza (Supabase), CRM va Telegram har doim sozlangan
    # manzilarga murojaat qiladi.
    MOCK_MODE: bool = False

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


settings = Settings()
