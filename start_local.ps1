# Quick Start Script for Fragment Auction Bot
# Запускает Flask, ngrok вручную и Telegram bot

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "FRAGMENT AUCTION BOT - QUICK START" -ForegroundColor Yellow
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

# Останавливаем старые процессы
Write-Host "[1/4] Stopping old processes..." -ForegroundColor Green
taskkill /F /IM python.exe 2>$null | Out-Null
taskkill /F /IM ngrok.exe 2>$null | Out-Null
Start-Sleep -Seconds 1

# Запускаем Flask
Write-Host "[2/4] Starting Flask server..." -ForegroundColor Green
$flaskJob = Start-Job -ScriptBlock {
    Set-Location "C:\Users\artem\Desktop\333"
    & "C:\Users\artem\Desktop\333\.venv\Scripts\python.exe" "pyton\webapp_server.py"
}
Start-Sleep -Seconds 3

# Проверяем Flask
try {
    $response = Invoke-WebRequest -Uri "http://127.0.0.1:8081/order_confirmation.html" -Method Head -TimeoutSec 5 -ErrorAction Stop
    Write-Host "   ✓ Flask is running on http://127.0.0.1:8081" -ForegroundColor Cyan
} catch {
    Write-Host "   ✗ Flask failed to start!" -ForegroundColor Red
    Write-Host "   Check Flask logs above" -ForegroundColor Yellow
    Stop-Job $flaskJob
    exit 1
}

# Запускаем ngrok
Write-Host "[3/4] Starting ngrok tunnel..." -ForegroundColor Green
Write-Host "   Opening ngrok in new window..." -ForegroundColor Yellow
$ngrokProcess = Start-Process -FilePath "c:\Users\artem\Desktop\333\ngrok_v3\ngrok.exe" -ArgumentList "http", "8081" -PassThru -WindowStyle Normal

Start-Sleep -Seconds 5

# Получаем ngrok URL через API
try {
    $ngrokApi = Invoke-RestMethod -Uri "http://127.0.0.1:4040/api/tunnels" -TimeoutSec 5
    $publicUrl = $ngrokApi.tunnels[0].public_url
    if ($publicUrl -notlike "https://*") {
        $publicUrl = $publicUrl -replace "http://", "https://"
    }
    $webappUrl = "$publicUrl/order_confirmation.html"
    Write-Host "   ✓ Tunnel: $webappUrl" -ForegroundColor Cyan
    
    # Обновляем .env
    $envPath = "C:\Users\artem\Desktop\333\.env"
    $envContent = Get-Content $envPath -Raw
    $envContent = $envContent -replace "WEBAPP_URL=.*", "WEBAPP_URL=$webappUrl"
    Set-Content -Path $envPath -Value $envContent -NoNewline
    Write-Host "   ✓ .env updated" -ForegroundColor Cyan
} catch {
    Write-Host "   ✗ Could not get ngrok URL from API" -ForegroundColor Red
    Write-Host "   Please copy URL manually from ngrok window" -ForegroundColor Yellow
    Read-Host "Press Enter to continue"
}

# Запускаем бота
Write-Host "[4/4] Starting Telegram bot..." -ForegroundColor Green
$botJob = Start-Job -ScriptBlock {
    Set-Location "C:\Users\artem\Desktop\333"
    & "C:\Users\artem\Desktop\333\.venv\Scripts\python.exe" "pyton\bot_with_db.py"
}
Start-Sleep -Seconds 3

Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "✓ ALL SERVICES RUNNING!" -ForegroundColor Green
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Flask:  http://127.0.0.1:8081" -ForegroundColor White
Write-Host "Ngrok:  Check window for public URL" -ForegroundColor White
Write-Host "Bot:    Ready to accept commands" -ForegroundColor White
Write-Host ""
Write-Host "Test command in Telegram:" -ForegroundColor Yellow
Write-Host "  /ordertelegrem_bot hwzf 4000 200" -ForegroundColor Cyan
Write-Host ""
Write-Host "Press CTRL+C to stop all services" -ForegroundColor Red
Write-Host ""

# Мониторинг
try {
    while ($true) {
        Start-Sleep -Seconds 5
        
        if ($flaskJob.State -ne "Running") {
            Write-Host "[!] Flask stopped!" -ForegroundColor Red
            break
        }
        
        if ($botJob.State -ne "Running") {
            Write-Host "[!] Bot stopped!" -ForegroundColor Red
            break
        }
        
        if ($ngrokProcess.HasExited) {
            Write-Host "[!] ngrok stopped!" -ForegroundColor Red
            break
        }
    }
} catch {
    Write-Host ""
    Write-Host "[+] Shutting down..." -ForegroundColor Yellow
} finally {
    # Cleanup
    Stop-Job $flaskJob -ErrorAction SilentlyContinue
    Remove-Job $flaskJob -ErrorAction SilentlyContinue
    Stop-Job $botJob -ErrorAction SilentlyContinue
    Remove-Job $botJob -ErrorAction SilentlyContinue
    Stop-Process -Id $ngrokProcess.Id -Force -ErrorAction SilentlyContinue
    taskkill /F /IM python.exe 2>$null | Out-Null
    taskkill /F /IM ngrok.exe 2>$null | Out-Null
    Write-Host "[+] Done." -ForegroundColor Green
}
