<#
.SYNOPSIS
  Build the deploy folder and push the FBCNB rebuild to GitHub.

.DESCRIPTION
  Idempotent. Run it the first time to set everything up;
  re-run after every change to publish updates.

  Six phases:
    1. Verify tools (git, python)
    2. Run deploy.py to refresh docs/
    3. git init (if not already)
    4. Configure / verify the origin remote
    5. Stage + commit changes (skips silently if nothing changed)
    6. Push to origin main (with -u on first push)

.PARAMETER Message
  Commit message. Defaults to "Update site (yyyy-MM-dd HH:mm)".

.EXAMPLE
  .\push-to-github.ps1
  .\push-to-github.ps1 -Message "Refactor sermons archive page"
#>

param(
    [string]$Message = ""
)

$ErrorActionPreference = "Stop"

# ─── Config ──────────────────────────────────────────────
$REPO_URL   = "https://github.com/duer-strategy/fbcnb-new.git"
$PAGES_URL  = "https://duer-strategy.github.io/fbcnb-new/"
$USER_EMAIL = "duer47@gmail.com"
$USER_NAME  = "Deryl Duer"
$ROOT       = $PSScriptRoot

if (-not $Message) {
    $Message = "Update site ({0})" -f (Get-Date -Format "yyyy-MM-dd HH:mm")
}

Write-Host ""
Write-Host "FBCNB.org → GitHub Pipeline" -ForegroundColor Cyan
Write-Host "===========================" -ForegroundColor Cyan
Write-Host "Repo URL : $REPO_URL"
Write-Host "Pages URL: $PAGES_URL"
Write-Host "Root     : $ROOT"
Write-Host "Message  : $Message"
Write-Host ""

# ─── Phase 1 — Verify tools ──────────────────────────────
Write-Host "[1/6] Verifying tools..." -ForegroundColor Yellow
foreach ($tool in @("git", "python")) {
    if (-not (Get-Command $tool -ErrorAction SilentlyContinue)) {
        Write-Host "  ERROR: '$tool' not on PATH." -ForegroundColor Red
        if ($tool -eq "git") { Write-Host "  Install: https://git-scm.com/download/win" }
        exit 1
    }
}
Write-Host "      git and python OK" -ForegroundColor Green

# ─── Phase 2 — Refresh docs/ via deploy.py ───────────────
Write-Host ""
Write-Host "[2/6] Assembling docs/ for GitHub Pages..." -ForegroundColor Yellow
$deploy = Join-Path $ROOT "site\deploy.py"
if (-not (Test-Path $deploy)) {
    Write-Host "  ERROR: $deploy not found." -ForegroundColor Red
    exit 1
}
Push-Location (Join-Path $ROOT "site")
try {
    & python deploy.py
    if ($LASTEXITCODE -ne 0) {
        Write-Host "  ERROR: deploy.py exited with code $LASTEXITCODE" -ForegroundColor Red
        exit $LASTEXITCODE
    }
} finally {
    Pop-Location
}

# ─── Phase 3 — git init (idempotent) ─────────────────────
Set-Location $ROOT
Write-Host ""
Write-Host "[3/6] Verifying git repo..." -ForegroundColor Yellow
if (-not (Test-Path (Join-Path $ROOT ".git"))) {
    Write-Host "      .git not found — initializing..."
    & git init -b main | Out-Null
    if ($LASTEXITCODE -ne 0) { Write-Host "  ERROR: git init failed" -ForegroundColor Red; exit 1 }
    & git config user.email $USER_EMAIL
    & git config user.name $USER_NAME
    Write-Host "      Initialized, configured user $USER_NAME ($USER_EMAIL)" -ForegroundColor Green
} else {
    Write-Host "      Existing repo found" -ForegroundColor Green
}

# ─── Phase 4 — Verify origin remote ──────────────────────
Write-Host ""
Write-Host "[4/6] Verifying remote..." -ForegroundColor Yellow
$existingRemote = (& git remote get-url origin 2>$null)
$existingExitCode = $LASTEXITCODE
if ($existingExitCode -ne 0) {
    Write-Host "      Adding origin → $REPO_URL"
    & git remote add origin $REPO_URL
    if ($LASTEXITCODE -ne 0) { Write-Host "  ERROR: git remote add failed" -ForegroundColor Red; exit 1 }
} elseif ($existingRemote -ne $REPO_URL) {
    Write-Host "      Updating origin: $existingRemote → $REPO_URL"
    & git remote set-url origin $REPO_URL
    if ($LASTEXITCODE -ne 0) { Write-Host "  ERROR: git remote set-url failed" -ForegroundColor Red; exit 1 }
} else {
    Write-Host "      origin already correct" -ForegroundColor Green
}

# ─── Phase 5 — Stage + commit ────────────────────────────
Write-Host ""
Write-Host "[5/6] Staging changes..." -ForegroundColor Yellow
& git add -A
if ($LASTEXITCODE -ne 0) { Write-Host "  ERROR: git add failed" -ForegroundColor Red; exit 1 }

$stagedFiles = & git diff --cached --name-only
if (-not $stagedFiles) {
    Write-Host "      Nothing to commit — working tree matches HEAD" -ForegroundColor Green
} else {
    $count = ($stagedFiles | Measure-Object).Count
    Write-Host "      $count file(s) staged"
    if ($count -le 20) {
        $stagedFiles | ForEach-Object { Write-Host "        $_" -ForegroundColor DarkGray }
    } else {
        $stagedFiles | Select-Object -First 10 | ForEach-Object { Write-Host "        $_" -ForegroundColor DarkGray }
        Write-Host ("        ... and {0} more" -f ($count - 10)) -ForegroundColor DarkGray
    }
    Write-Host "      Committing: $Message"
    & git commit -m $Message | Out-Null
    if ($LASTEXITCODE -ne 0) { Write-Host "  ERROR: git commit failed" -ForegroundColor Red; exit 1 }
}

# ─── Phase 6 — Push ──────────────────────────────────────
Write-Host ""
Write-Host "[6/6] Pushing to GitHub..." -ForegroundColor Yellow

# Check if upstream is set; if not, this is the first push
$null = & git rev-parse --abbrev-ref --symbolic-full-name "@{u}" 2>$null
$hasUpstream = ($LASTEXITCODE -eq 0)

if (-not $hasUpstream) {
    Write-Host "      First push — setting upstream"
    & git push -u origin main
} else {
    & git push
}

if ($LASTEXITCODE -ne 0) {
    Write-Host ""
    Write-Host "Push failed. Common causes:" -ForegroundColor Red
    Write-Host "  - First-time auth: GitHub may have opened a browser tab — complete the login and retry"
    Write-Host "  - Repo doesn't exist yet: create it at https://github.com/new"
    Write-Host "    Repository name: fbcnb-new (under owner duer-strategy)"
    Write-Host "    Do NOT initialize with README, .gitignore, or license"
    Write-Host "  - Diverged history: try 'git pull --rebase origin main' then re-run"
    exit 1
}

Write-Host ""
Write-Host "Pushed successfully" -ForegroundColor Green
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Cyan
Write-Host "  1. If first time, enable GitHub Pages:"
Write-Host "       https://github.com/duer-strategy/fbcnb-new/settings/pages"
Write-Host "       Source: Deploy from branch → main / /docs → Save"
Write-Host "  2. Wait 1-2 minutes for the build, then open:"
Write-Host "       $PAGES_URL"
Write-Host ""
