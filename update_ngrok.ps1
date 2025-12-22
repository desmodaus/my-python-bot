# Downloads and installs latest ngrok v3 for Windows x86_64 into .\ngrok_latest
# Then updates WEBAPP_URL placeholder if running.
# Usage: PowerShell:
#  PS> .\update_ngrok.ps1

$ErrorActionPreference = 'Stop'
$destDir = Join-Path $PSScriptRoot 'ngrok_latest'
if (-not (Test-Path $destDir)) { New-Item -ItemType Directory -Path $destDir | Out-Null }

Write-Host 'Fetching latest ngrok release info...' -ForegroundColor Cyan
$zipUrl = 'https://bin.equinox.io/c/4VmDzA7iaHb/ngrok-v3-stable-windows-amd64.zip'
$zipFile = Join-Path $destDir 'ngrok.zip'
Invoke-WebRequest -Uri $zipUrl -OutFile $zipFile
Write-Host 'Downloaded ngrok zip.' -ForegroundColor Green

Write-Host 'Extracting (using Expand-Archive)...' -ForegroundColor Cyan
Expand-Archive -Path $zipFile -DestinationPath $destDir -Force
Remove-Item $zipFile -Force

$ngrokExe = Join-Path $destDir 'ngrok.exe'
if (-not (Test-Path $ngrokExe)) { Write-Error 'ngrok.exe not found after extraction.' }

Write-Host "Installed latest ngrok at $ngrokExe" -ForegroundColor Green
Write-Host 'Version check:' -ForegroundColor Yellow
& $ngrokExe version

Write-Host 'You can now run:' -ForegroundColor Cyan
Write-Host "`n$ngrokExe http 8081" -ForegroundColor White
Write-Host 'If you have an authtoken run:' -ForegroundColor Yellow
Write-Host "$ngrokExe config add-authtoken <YOUR_AUTHTOKEN>" -ForegroundColor White
Write-Host 'After tunnel starts copy HTTPS URL and update .env WEBAPP_URL.' -ForegroundColor Yellow
