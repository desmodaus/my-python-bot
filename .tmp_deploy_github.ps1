# Temp deploy script (keeps token only inside process)
param(
    [string]$Token
)
$ErrorActionPreference = 'Stop'
$Env:GITHUB_TOKEN = $Token
try {
    $user = Invoke-RestMethod -Headers @{ Authorization = "token $Env:GITHUB_TOKEN" } -Uri 'https://api.github.com/user'
    Write-Output "GOT_LOGIN:$($user.login)"
} catch {
    Write-Error "Failed to query GitHub user: $_"
    exit 2
}
