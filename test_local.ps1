# =====================================================================
# test_local.ps1 — Mock rejimda ishlayotgan agent ga test webhook yuborish.
# Avval boshqa terminalda `./run_local.ps1` ishga tushirilgan bo'lsin.
# =====================================================================

$BaseUrl = if ($env:BASE_URL) { $env:BASE_URL } else { "http://localhost:8000" }
$Secret  = if ($env:WEBHOOK_SECRET) { $env:WEBHOOK_SECRET } else { "test-secret-123" }
$CallId  = if ($env:CALL_ID) { $env:CALL_ID } else { "test-001" }

$body = @{
    call_id        = $CallId
    agent_id       = "agent-sardor"
    audio_path     = "/tmp/test_call.mp3"
    duration       = 245
    agent_name     = "Sardor Karimov"
    customer_phone = "+998901234567"
} | ConvertTo-Json

Write-Host ""
Write-Host "🧪 Test webhook yuborilmoqda → $BaseUrl/webhook/new-call" -ForegroundColor Cyan
Write-Host ""

$webhookResp = Invoke-RestMethod -Method Post `
    -Uri "$BaseUrl/webhook/new-call" `
    -Headers @{ "Content-Type" = "application/json"; "X-API-Key" = $Secret } `
    -Body $body
$webhookResp | ConvertTo-Json -Depth 5

Write-Host ""
Write-Host "⏳ 5 soniya kutilmoqda (pipeline ishlayapti)..." -ForegroundColor Yellow
Start-Sleep -Seconds 5

Write-Host ""
Write-Host "📊 Natija tekshirilmoqda → GET $BaseUrl/result/$CallId" -ForegroundColor Cyan
Write-Host ""
try {
    $result = Invoke-RestMethod -Method Get -Uri "$BaseUrl/result/$CallId"
    $result | ConvertTo-Json -Depth 8
} catch {
    Write-Host "Natija olishda xato: $_" -ForegroundColor Red
}

Write-Host ""
Write-Host "📈 Sotuvchi statistikasi → GET $BaseUrl/agent/agent-sardor/stats" -ForegroundColor Cyan
Write-Host ""
try {
    $stats = Invoke-RestMethod -Method Get -Uri "$BaseUrl/agent/agent-sardor/stats"
    $stats | ConvertTo-Json -Depth 5
} catch {
    Write-Host "Stat olishda xato: $_" -ForegroundColor Red
}

Write-Host ""
Write-Host "✅ Test tugadi" -ForegroundColor Green
