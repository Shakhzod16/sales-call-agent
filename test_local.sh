#!/usr/bin/env bash
# =====================================================================
# test_local.sh — Mock rejimda ishlayotgan agent ga test webhook yuborish
# va natijani tekshirish.
# Shart: avval `./run_local.sh` boshqa terminalda ishga tushirilgan bo'lsin.
# =====================================================================

set -euo pipefail

BASE_URL="${BASE_URL:-http://localhost:8000}"
SECRET="${WEBHOOK_SECRET:-test-secret-123}"
CALL_ID="${CALL_ID:-test-001}"

echo ""
echo "🧪 Test webhook yuborilmoqda → $BASE_URL/webhook/new-call"
echo ""

curl -sS -X POST "$BASE_URL/webhook/new-call" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $SECRET" \
  -d "{
    \"call_id\": \"$CALL_ID\",
    \"agent_id\": \"agent-sardor\",
    \"audio_path\": \"/tmp/test_call.mp3\",
    \"duration\": 245,
    \"agent_name\": \"Sardor Karimov\",
    \"customer_phone\": \"+998901234567\"
  }" | python -m json.tool

echo ""
echo "⏳ 5 soniya kutilmoqda (pipeline ishlayapti)..."
sleep 5

echo ""
echo "📊 Natija tekshirilmoqda → GET $BASE_URL/result/$CALL_ID"
echo ""
curl -sS "$BASE_URL/result/$CALL_ID" | python -m json.tool

echo ""
echo "📈 Sotuvchi statistikasi → GET $BASE_URL/agent/agent-sardor/stats"
echo ""
curl -sS "$BASE_URL/agent/agent-sardor/stats" | python -m json.tool

echo ""
echo "✅ Test tugadi"
