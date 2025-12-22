# Скрипт для запуска бота Fragment
Write-Host "Запуск бота Fragment..." -ForegroundColor Cyan
Write-Host ""

Set-Location "C:\Users\artem\Desktop\333"

Write-Host "Останавливаем старые процессы..." -ForegroundColor Yellow
Get-Process python -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "*\.venv\*" } | Stop-Process -Force
Start-Sleep -Seconds 1

Get-Job | Remove-Job -Force -ErrorAction SilentlyContinue

Write-Host "Старые процессы остановлены" -ForegroundColor Green
Write-Host ""

Write-Host "Запуск Flask сервера..." -ForegroundColor Cyan
Start-Job -Name FlaskJob -ScriptBlock { 
    Set-Location 'C:\Users\artem\Desktop\333\pyton'
    & 'C:/Users/artem/Desktop/333/.venv/Scripts/python.exe' webapp_server.py 
} | Out-Null

Start-Sleep -Seconds 2

Write-Host "Запуск Telegram бота..." -ForegroundColor Cyan
Start-Job -Name BotJob -ScriptBlock { 
    Set-Location 'C:\Users\artem\Desktop\333\pyton'
    & 'C:/Users/artem/Desktop/333/.venv/Scripts/python.exe' bot_with_db.py 
} | Out-Null

Start-Sleep -Seconds 3

Write-Host ""
Write-Host "Бот успешно запущен!" -ForegroundColor Green
Write-Host ""
Write-Host "Статус задач:" -ForegroundColor Cyan
Get-Job | Where-Object { $_.State -eq 'Running' } | Format-Table -AutoSize

Write-Host ""
Write-Host "Информация:" -ForegroundColor Yellow
Write-Host "  - Бот: @frarment_bot" -ForegroundColor White
Write-Host "  - Владелец: Adelia (@w545w)" -ForegroundColor White
Write-Host "  - Группа уведомлений: Chat ID: -5010459238" -ForegroundColor White
Write-Host "  - WebApp: https://gablelike-modesta-disarmingly.ngrok-free.dev" -ForegroundColor White
Write-Host ""
Write-Host "Полезные команды:" -ForegroundColor Yellow
Write-Host "  - Проверить логи Flask:  Receive-Job -Name FlaskJob -Keep" -ForegroundColor White
Write-Host "  - Проверить логи бота:   Receive-Job -Name BotJob -Keep" -ForegroundColor White
Write-Host "  - Остановить бота:       .\stop_bot.ps1" -ForegroundColor White
Write-Host ""
