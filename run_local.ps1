# =====================================================================
# run_local.ps1 — MOCK_MODE=true: faqat AI mock; Supabase/CRM/Telegram haqiqiy (localhost CRM).
# =====================================================================

# UTF-8 chiqishi uchun (Windows konsolida emoji print xato bermasligi uchun)
$env:PYTHONIOENCODING = "utf-8"
try { chcp 65001 | Out-Null } catch {}
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

# MOCK_MODE=true — faqat Whisper/Claude mock; baza va integratsiyalar haqiqiy.
$env:MOCK_MODE = "true"
$env:WEBHOOK_SECRET = "test-secret-123"

# Settings() uchun majburiy o'zgaruvchilar (.env yoki quyidagilar orqali)
$env:ANTHROPIC_API_KEY = "mock"
$env:OPENAI_API_KEY = "mock"
$env:TELEGRAM_BOT_TOKEN = "mock"
$env:TELEGRAM_CHAT_ID = "mock"
$env:CRM_API_URL = "http://localhost:9999"
$env:CRM_API_KEY = "mock"

if (-not $env:LOG_LEVEL)    { $env:LOG_LEVEL    = "INFO" }

Write-Host ""
Write-Host "🚀 Sales Call Agent — AI mock, baza Supabase" -ForegroundColor Cyan
Write-Host "────────────────────────────────────"
Write-Host "📍 Webhook:   http://localhost:8000/webhook/new-call"
Write-Host "📍 Health:    http://localhost:8000/health"
Write-Host "📍 Swagger:   http://localhost:8000/docs"
Write-Host "   (.env da DATABASE_URL ni tekshiring)"
Write-Host "🔑 X-API-Key: test-secret-123" -ForegroundColor Yellow
Write-Host "────────────────────────────────────"
Write-Host ""

uvicorn main:app --host 0.0.0.0 --port 8000 --reload
