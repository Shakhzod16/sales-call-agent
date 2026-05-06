#!/usr/bin/env bash
# =====================================================================
# run_local.sh — MOCK_MODE=true: faqat AI mock; Supabase/CRM/Telegram haqiqiy.
# =====================================================================

set -euo pipefail

export PYTHONIOENCODING=utf-8
export LANG="${LANG:-en_US.UTF-8}"

export MOCK_MODE=true
export WEBHOOK_SECRET=test-secret-123

export ANTHROPIC_API_KEY=mock
export OPENAI_API_KEY=mock
export TELEGRAM_BOT_TOKEN=mock
export TELEGRAM_CHAT_ID=mock
export CRM_API_URL=http://localhost:9999
export CRM_API_KEY=mock

export LOG_LEVEL="${LOG_LEVEL:-INFO}"

echo ""
echo "🚀 Sales Call Agent — AI mock, baza Supabase"
echo "────────────────────────────────────"
echo "📍 Webhook:   http://localhost:8000/webhook/new-call"
echo "📍 Health:    http://localhost:8000/health"
echo "📍 Swagger:   http://localhost:8000/docs"
echo "🔑 X-API-Key: test-secret-123"
echo "   (.env da DATABASE_URL ni tekshiring)"
echo "────────────────────────────────────"
echo ""

exec uvicorn main:app --host 0.0.0.0 --port 8000 --reload
