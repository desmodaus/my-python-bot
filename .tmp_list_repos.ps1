param([string]$Token)
$Env:GITHUB_TOKEN = $Token
$ErrorActionPreference = 'Stop'
$repos = Invoke-RestMethod -Headers @{ Authorization = "token $Env:GITHUB_TOKEN" } -Uri 'https://api.github.com/user/repos'
$repos | Select-Object name, full_name, private | ConvertTo-Json
