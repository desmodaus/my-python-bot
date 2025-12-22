# Скрипт для остановки бота Fragment
Write-Host "Остановка бота Fragment..." -ForegroundColor Red
Write-Host ""

Write-Host "Останавливаем Python процессы..." -ForegroundColor Yellow
Get-Process python -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "*\.venv\*" } | Stop-Process -Force

Write-Host "Останавливаем фоновые задачи..." -ForegroundColor Yellow
Get-Job | Stop-Job -ErrorAction SilentlyContinue
Get-Job | Remove-Job -Force -ErrorAction SilentlyContinue

Start-Sleep -Seconds 1

Write-Host ""
Write-Host "Бот полностью остановлен!" -ForegroundColor Green
Write-Host ""
Write-Host "Для повторного запуска используйте: .\start_bot.ps1" -ForegroundColor Cyan
Write-Host ""
