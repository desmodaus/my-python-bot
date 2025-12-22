# Скрипт для проверки статуса бота
Write-Host "Проверка статуса бота Fragment..." -ForegroundColor Cyan
Write-Host ""

$pythonProcesses = Get-Process python -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "*\.venv\*" }
if ($pythonProcesses) {
    Write-Host "Python процессы запущены:" -ForegroundColor Green
    $pythonProcesses | Format-Table Id, ProcessName, CPU, @{Name="Memory(MB)";Expression={[math]::Round($_.WorkingSet/1MB,2)}} -AutoSize
} else {
    Write-Host "Python процессы не найдены" -ForegroundColor Red
}

Write-Host ""

$jobs = Get-Job -ErrorAction SilentlyContinue
if ($jobs) {
    Write-Host "Фоновые задачи:" -ForegroundColor Cyan
    $jobs | Format-Table Id, Name, State, HasMoreData -AutoSize
    
    Write-Host ""
    Write-Host "Последние логи Flask:" -ForegroundColor Yellow
    Receive-Job -Name FlaskJob -Keep -ErrorAction SilentlyContinue | Select-Object -Last 10
    
    Write-Host ""
    Write-Host "Последние логи бота:" -ForegroundColor Yellow
    Receive-Job -Name BotJob -Keep -ErrorAction SilentlyContinue | Select-Object -Last 10
} else {
    Write-Host "Фоновые задачи не найдены" -ForegroundColor Red
}

Write-Host ""
Write-Host "Для остановки бота: .\stop_bot.ps1" -ForegroundColor Cyan
Write-Host "Для запуска бота: .\start_bot.ps1" -ForegroundColor Cyan
Write-Host ""
