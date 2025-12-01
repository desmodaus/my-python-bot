# Start the local WebApp server and print next steps for ngrok and bot.
# Usage: run this PowerShell script in repository root after activating virtualenv.

$here = Split-Path -Parent $MyInvocation.MyCommand.Path
Write-Host "Starting local WebApp server (pyton/webapp_server.py) on port 8081..." -ForegroundColor Cyan
cd "$here\pyton"
Start-Process -NoNewWindow -FilePath $env:PYTHON -ArgumentList "webapp_server.py" -WorkingDirectory "$here\pyton"
Start-Sleep -Seconds 1
Write-Host "WebApp server started (or starting)." -ForegroundColor Green
Write-Host "Next steps:" -ForegroundColor Yellow
Write-Host "1) In another terminal run: ngrok http 8081" -ForegroundColor White
Write-Host "2) Copy HTTPS URL from ngrok and set WEBAPP_URL to <ngrok_url>/order_confirmation.html" -ForegroundColor White
Write-Host "   Example: $env:WEBAPP_URL = 'https://abcd-1234.ngrok-free.app/order_confirmation.html'" -ForegroundColor White
Write-Host "3) Set TELEGRAM_BOT_TOKEN and run the bot: python ..\pyton\bot_with_db.py" -ForegroundColor White
Write-Host "OR: run everything (server + ngrok tunnel + bot) automatically:" -ForegroundColor White
Write-Host "    python pyton/run_with_ngrok.py  # reads .env or env vars for TELEGRAM_BOT_TOKEN and optional NGROK_AUTHTOKEN" -ForegroundColor White
Write-Host "If you want me to automate ngrok startup too, tell me and I'll add an optional Python helper using pyngrok." -ForegroundColor Gray
