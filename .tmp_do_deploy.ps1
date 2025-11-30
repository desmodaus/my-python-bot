param(
    [string]$Token,
    [string]$RepoName = 'fragment-order-webapp',
    [string]$SourceFile = 'pyton/order_confirmation.html'
)
$ErrorActionPreference = 'Stop'
$Env:GITHUB_TOKEN = $Token
# get login
$user = Invoke-RestMethod -Headers @{ Authorization = "token $Env:GITHUB_TOKEN" } -Uri 'https://api.github.com/user'
$owner = $user.login
Write-Output "Owner: $owner"
# create repo
$body = @{ name = $RepoName; private = $false; description = 'Fragment order confirmation WebApp (auto-uploaded)'; auto_init = $false } | ConvertTo-Json
try {
    $create = Invoke-RestMethod -Headers @{ Authorization = "token $Env:GITHUB_TOKEN" } -Uri 'https://api.github.com/user/repos' -Method Post -ContentType 'application/json' -Body $body
    Write-Output "Created repo: $($create.full_name)"
} catch {
    # If repo exists, continue
    Write-Warning "Could not create repo (it might already exist) - attempting to continue. Error: $_"
}
# Read and encode file
if (-Not (Test-Path $SourceFile)) { Write-Error "File not found: $SourceFile"; exit 2 }
$bytes = [System.IO.File]::ReadAllBytes($SourceFile)
$contentB64 = [System.Convert]::ToBase64String($bytes)
# Upload file to main branch
$path = [System.IO.Path]::GetFileName($SourceFile)
$uri = "https://api.github.com/repos/$owner/$RepoName/contents/$path"
$body = @{ message = "Add $path"; content = $contentB64; branch = 'main' } | ConvertTo-Json
$upload = Invoke-RestMethod -Headers @{ Authorization = "token $Env:GITHUB_TOKEN" } -Uri $uri -Method Put -ContentType 'application/json' -Body $body
if ($upload.commit -and $upload.commit.sha) { $sha = $upload.commit.sha } else { Write-Error "Failed to upload file"; exit 3 }
Write-Output "Uploaded $path (commit $sha)"
# Create gh-pages branch pointing to same commit
$refUri = "https://api.github.com/repos/$owner/$RepoName/git/refs"
$refBody = @{ ref = 'refs/heads/gh-pages'; sha = $sha } | ConvertTo-Json
try {
    $refCreate = Invoke-RestMethod -Headers @{ Authorization = "token $Env:GITHUB_TOKEN" } -Uri $refUri -Method Post -ContentType 'application/json' -Body $refBody
    Write-Output "Created branch gh-pages"
} catch {
    Write-Warning "Could not create gh-pages ref (might already exist): $_"
}
# Done — output Pages URL
$pagesUrl = "https://$owner.github.io/$RepoName/$path"
Write-Output "PAGES_URL:$pagesUrl"
