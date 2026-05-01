# FBCNB image downloader - final pass
#
# 1. Reads manifest, lists what's still missing in this folder
# 2. Crawls all known fbcnb.org pages once, builds filename -> cdn.monkplatform.com URL map
# 3. Downloads each missing file via the CDN URL
# 4. Reports any file that can't be reconstructed (likely retired from the live site)

$ErrorActionPreference = "Continue"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$scriptDir    = $PSScriptRoot
$manifestPath = Join-Path $scriptDir "..\data\images-manifest.json"
$logPath      = Join-Path $scriptDir "download-final.log"

if (-not (Test-Path $manifestPath)) {
    Write-Host "ERROR: manifest not found at $manifestPath" -ForegroundColor Red
    exit 1
}

"=== final run started $(Get-Date -Format o) ===" | Out-File -FilePath $logPath -Encoding utf8

# ----- Step 1: figure out what's still missing -----
$manifest = Get-Content -Raw $manifestPath | ConvertFrom-Json
$missing = @()
foreach ($img in $manifest.images) {
    $out = Join-Path $scriptDir $img.filename
    if (-not (Test-Path $out)) { $missing += $img.filename }
}
Write-Host ""
Write-Host "Missing $($missing.Count) of $($manifest.images.Count) files." -ForegroundColor Cyan
foreach ($m in $missing) { Write-Host "  - $m" }
Write-Host ""

if ($missing.Count -eq 0) {
    Write-Host "Nothing to do - all files present." -ForegroundColor Green
    exit 0
}

# ----- Step 2: crawl every known page, build filename -> cdn url map -----
$pages = @(
    "https://fbcnb.org/",
    "https://fbcnb.org/discover/",
    "https://fbcnb.org/god",
    "https://fbcnb.org/visit",
    "https://fbcnb.org/beliefs",
    "https://fbcnb.org/staff",
    "https://fbcnb.org/connect/",
    "https://fbcnb.org/children",
    "https://fbcnb.org/students",
    "https://fbcnb.org/adults",
    "https://fbcnb.org/seniors",
    "https://fbcnb.org/youngadults",
    "https://fbcnb.org/grow/",
    "https://fbcnb.org/grow/sermons/",
    "https://fbcnb.org/blog/",
    "https://fbcnb.org/serve/",
    "https://fbcnb.org/serve/church/",
    "https://fbcnb.org/serve/community/",
    "https://fbcnb.org/serve/world/",
    "https://fbcnb.org/give",
    "https://fbcnb.org/resources",
    "https://fbcnb.org/kidsacademy",
    "https://fbcnb.org/discoverfirst",
    "https://fbcnb.org/griefshare",
    "https://fbcnb.org/smallgroups",
    "https://fbcnb.org/christmas/",
    "https://fbcnb.org/elders/",
    "https://fbcnb.org/building/",
    "https://fbcnb.org/forms/",
    "https://fbcnb.org/sermon/praise/"
)

# Single-quoted regex pattern (no PS interpolation, no escape headaches).
# Captures: group 1 = filename, group 2 = optional querystring.
$cdnPattern = 'https://cdn\.monkplatform\.com/image/[A-Za-z0-9+/=_\-%]+/([A-Za-z0-9._\-]+\.(?:jpg|jpeg|png|gif|svg|webp))(\?[^"''\s)]*)?'

$cdnUrlsByFilename = @{}

Write-Host "Crawling $($pages.Count) pages to collect CDN URLs..." -ForegroundColor Cyan
foreach ($pageUrl in $pages) {
    try {
        $resp = Invoke-WebRequest -Uri $pageUrl -UseBasicParsing -TimeoutSec 60 -UserAgent "Mozilla/5.0 FBCNB-Cloner"
        $html = $resp.Content
        $cdnMatches = [regex]::Matches($html, $cdnPattern)
        $found = 0
        foreach ($m in $cdnMatches) {
            $name = $m.Groups[1].Value
            if (-not $cdnUrlsByFilename.ContainsKey($name)) {
                $cdnUrlsByFilename[$name] = $m.Value
                $found++
            }
        }
        Write-Host ("  {0}  -- {1} urls ({2} new)" -f $pageUrl, $cdnMatches.Count, $found)
    } catch {
        Write-Host ("  {0}  -- FAIL: {1}" -f $pageUrl, $_.Exception.Message) -ForegroundColor Yellow
    }
}
Write-Host ""
Write-Host "Collected CDN urls for $($cdnUrlsByFilename.Count) unique filenames." -ForegroundColor Cyan
Write-Host ""

# ----- Step 3: download each missing file via its CDN url (one retry on transient failures) -----
$ok = 0
$fail = 0
$stillMissing = @()
foreach ($filename in $missing) {
    $out = Join-Path $scriptDir $filename
    if (-not $cdnUrlsByFilename.ContainsKey($filename)) {
        Write-Host "MISSING: $filename - no CDN url found on any crawled page (likely retired from live site)" -ForegroundColor Yellow
        "MISSING $filename no-cdn-url" | Out-File -FilePath $logPath -Append -Encoding utf8
        $stillMissing += $filename
        $fail++
        continue
    }
    $cdnUrl = $cdnUrlsByFilename[$filename]
    $attempts = 0
    $success = $false
    while ($attempts -lt 2 -and -not $success) {
        $attempts++
        try {
            Invoke-WebRequest -Uri $cdnUrl -OutFile $out -UseBasicParsing -TimeoutSec 90 -UserAgent "Mozilla/5.0 FBCNB-Cloner"
            $size = (Get-Item $out).Length
            Write-Host "OK ($size bytes): $filename" -ForegroundColor Green
            "OK $filename $size attempt=$attempts" | Out-File -FilePath $logPath -Append -Encoding utf8
            $ok++
            $success = $true
        } catch {
            $msg = $_.Exception.Message
            if ($attempts -lt 2) {
                Write-Host "  retry $filename (attempt $attempts failed: $msg)" -ForegroundColor DarkYellow
                Start-Sleep -Seconds 2
            } else {
                Write-Host "FAIL: $filename  --  $msg" -ForegroundColor Yellow
                "FAIL $filename $msg" | Out-File -FilePath $logPath -Append -Encoding utf8
                $stillMissing += $filename
                $fail++
            }
        }
    }
}

Write-Host ""
Write-Host "================================================================" -ForegroundColor Cyan
Write-Host (" Final: {0} recovered via CDN, {1} still missing." -f $ok, $fail) -ForegroundColor Cyan
Write-Host "================================================================" -ForegroundColor Cyan
if ($stillMissing.Count -gt 0) {
    Write-Host "Still missing:" -ForegroundColor Yellow
    foreach ($f in $stillMissing) { Write-Host "  - $f" }
    Write-Host ""
    Write-Host "These were referenced when the site was first cloned but appear to have been removed from the live site since. They can be safely dropped from the rebuild plan."
}
"=== final run finished $(Get-Date -Format o) :: $ok ok / $fail fail ===" | Out-File -FilePath $logPath -Append -Encoding utf8
