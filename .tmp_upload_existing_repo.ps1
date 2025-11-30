param(
    [string]$Token,
    [string]$Owner = "desmodaus",
    [string]$Repo = "bodmec-full-replica",
    [string]$SourceFile = "pyton/order_confirmation.html"
)
$ErrorActionPreference = "Stop"
$Env:GITHUB_TOKEN = $Token
# Ensure source exists
if (-not (Test-Path $SourceFile)) { Write-Error "Source file not found: $SourceFile"; exit 2 }
# Get repo info
$repoUri = "https://api.github.com/repos/$Owner/$Repo"
try {
    $repo = Invoke-RestMethod -Headers @{ Authorization = "token $Env:GITHUB_TOKEN" } -Uri $repoUri -Method Get
} catch {
    Write-Error "Failed to get repo info: $_"; exit 3
}
$defaultBranch = $repo.default_branch
if ([string]::IsNullOrEmpty($defaultBranch)) {
    Write-Output "Repo has no default branch (empty repo) — will use 'main' as target branch"
}
$targetBranch = if ([string]::IsNullOrEmpty($defaultBranch)) { 'main' } else { $defaultBranch }
Write-Output "Repo found: $($repo.full_name) - default branch: $defaultBranch"
# Read and encode file
$bytes = [System.IO.File]::ReadAllBytes($SourceFile)
$contentB64 = [System.Convert]::ToBase64String($bytes)
$path = [System.IO.Path]::GetFileName($SourceFile)
# Try to create/update file in default branch
$contentsUri = "https://api.github.com/repos/$Owner/$Repo/contents/$path"
$putBody = @{ message = "Add $path (deployed via assistant)"; content = $contentB64; branch = $targetBranch } | ConvertTo-Json
try {
    $resp = Invoke-RestMethod -Headers @{ Authorization = "token $Env:GITHUB_TOKEN" } -Uri $contentsUri -Method Put -ContentType 'application/json' -Body $putBody
    Write-Output "Uploaded $path to branch $defaultBranch - commit: $($resp.commit.sha)"
    $commitSha = $resp.commit.sha
} catch {
    Write-Warning "Upload failed - maybe branch doesn't exist or insufficient permission: $_"
    # Try to create a commit from scratch (for empty repo)
    # Get an empty tree base if possible
    try {
        # create blob
        $blob = Invoke-RestMethod -Headers @{ Authorization = "token $Env:GITHUB_TOKEN" } -Uri "https://api.github.com/repos/$Owner/$Repo/git/blobs" -Method Post -ContentType "application/json" -Body (@{ content = $contentB64; encoding = "base64" } | ConvertTo-Json)
        $blob_sha = $blob.sha
        if (-not [string]::IsNullOrEmpty($defaultBranch)) {
            # get reference of default branch
            $ref = Invoke-RestMethod -Headers @{ Authorization = "token $Env:GITHUB_TOKEN" } -Uri "https://api.github.com/repos/$Owner/$Repo/git/refs/heads/$defaultBranch" -Method Get
            $treeBase = Invoke-RestMethod -Headers @{ Authorization = "token $Env:GITHUB_TOKEN" } -Uri "https://api.github.com/repos/$Owner/$Repo/git/trees/$($ref.object.sha)" -Method Get
            $newTree = @{ tree = @(@{ path = $path; mode = "100644"; type = "blob"; sha = $blob_sha }) ; base_tree = $treeBase.sha } | ConvertTo-Json
            $treeResp = Invoke-RestMethod -Headers @{ Authorization = "token $Env:GITHUB_TOKEN" } -Uri "https://api.github.com/repos/$Owner/$Repo/git/trees" -Method Post -ContentType "application/json" -Body $newTree
            $commitObj = @{ message = "Add $path"; tree = $treeResp.sha; parents = @($ref.object.sha) } | ConvertTo-Json
            $commitResp = Invoke-RestMethod -Headers @{ Authorization = "token $Env:GITHUB_TOKEN" } -Uri "https://api.github.com/repos/$Owner/$Repo/git/commits" -Method Post -ContentType "application/json" -Body $commitObj
            # update ref
            $updateRefBody = @{ sha = $commitResp.sha } | ConvertTo-Json
            Invoke-RestMethod -Headers @{ Authorization = "token $Env:GITHUB_TOKEN" } -Uri "https://api.github.com/repos/$Owner/$Repo/git/refs/heads/$defaultBranch" -Method Patch -ContentType "application/json" -Body $updateRefBody
            Write-Output "Uploaded $path via git DB API - commit: $($commitResp.sha)"
            $commitSha = $commitResp.sha
        } else {
            # Empty repo path: create a tree+commit with no parents and create initial branch
            $newTree = @{ tree = @(@{ path = $path; mode = "100644"; type = "blob"; sha = $blob_sha }) } | ConvertTo-Json
            $treeResp = Invoke-RestMethod -Headers @{ Authorization = "token $Env:GITHUB_TOKEN" } -Uri "https://api.github.com/repos/$Owner/$Repo/git/trees" -Method Post -ContentType "application/json" -Body $newTree
            $commitObj = @{ message = "Initial commit: add $path"; tree = $treeResp.sha; parents = @() } | ConvertTo-Json
            $commitResp = Invoke-RestMethod -Headers @{ Authorization = "token $Env:GITHUB_TOKEN" } -Uri "https://api.github.com/repos/$Owner/$Repo/git/commits" -Method Post -ContentType "application/json" -Body $commitObj
            # create ref for target branch
            Invoke-RestMethod -Headers @{ Authorization = "token $Env:GITHUB_TOKEN" } -Uri "https://api.github.com/repos/$Owner/$Repo/git/refs" -Method Post -ContentType "application/json" -Body (@{ ref = "refs/heads/$targetBranch"; sha = $commitResp.sha } | ConvertTo-Json)
            Write-Output "Created initial branch $targetBranch with commit $($commitResp.sha)"
            $commitSha = $commitResp.sha
        }
        $newTree = @{ tree = @(@{ path = $path; mode = "100644"; type = "blob"; sha = $blob_sha }) ; base_tree = $treeBase.sha } | ConvertTo-Json
        $treeResp = Invoke-RestMethod -Headers @{ Authorization = "token $Env:GITHUB_TOKEN" } -Uri "https://api.github.com/repos/$Owner/$Repo/git/trees" -Method Post -ContentType "application/json" -Body $newTree
        $commitObj = @{ message = "Add $path"; tree = $treeResp.sha; parents = @($ref.object.sha) } | ConvertTo-Json
        $commitResp = Invoke-RestMethod -Headers @{ Authorization = "token $Env:GITHUB_TOKEN" } -Uri "https://api.github.com/repos/$Owner/$Repo/git/commits" -Method Post -ContentType "application/json" -Body $commitObj
        # update ref
        $updateRefBody = @{ sha = $commitResp.sha } | ConvertTo-Json
        Invoke-RestMethod -Headers @{ Authorization = "token $Env:GITHUB_TOKEN" } -Uri "https://api.github.com/repos/$Owner/$Repo/git/refs/heads/$defaultBranch" -Method Patch -ContentType "application/json" -Body $updateRefBody
        Write-Output "Uploaded $path via git DB API - commit: $($commitResp.sha)"
        $commitSha = $commitResp.sha
    } catch {
        Write-Error "Secondary upload attempt failed: $_"; exit 4
    }
}
# Create gh-pages branch pointing to the commitSha
$refUri = "https://api.github.com/repos/$Owner/$Repo/git/refs"
try {
    $createRef = Invoke-RestMethod -Headers @{ Authorization = "token $Env:GITHUB_TOKEN" } -Uri $refUri -Method Post -ContentType "application/json" -Body (@{ ref = "refs/heads/gh-pages"; sha = $commitSha } | ConvertTo-Json)
    Write-Output "Created gh-pages branch (sha $commitSha)"
} catch {
    Write-Warning "Could not create gh-pages branch - it may already exist: $_"
}
# Try to enable Pages source to gh-pages (new Pages API)
try {
    $pagesBody = @{ source = @{ branch = "gh-pages"; path = "/" } } | ConvertTo-Json
    $pagesResp = Invoke-RestMethod -Headers @{ Authorization = "token $Env:GITHUB_TOKEN" } -Uri "https://api.github.com/repos/$Owner/$Repo/pages" -Method Post -ContentType "application/json" -Body $pagesBody -ErrorAction Stop
    Write-Output "Pages created: $($pagesResp.html_url)"
} catch {
    Write-Warning "Could not enable Pages via API (it might already be enabled or permissions insufficient): $_"
}
# Output final expected public URL
$pagesUrl = "https://$Owner.github.io/$Repo/$path"
Write-Output "PAGES_URL:$pagesUrl"
