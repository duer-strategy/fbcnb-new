# FBCNB image downloader
# Usage (from anywhere):
#   powershell -ExecutionPolicy Bypass -File "C:\Users\Owner\OneDrive\Desktop\FBCNB\FBCNB.org-website\images\download-images.ps1"
# Or from inside the images folder:
#   .\download-images.ps1
#
# Resolves all paths relative to this script's location, so cwd doesn't matter.
# Reads ..\data\images-manifest.json and downloads each image into this folder.
# Writes a log to download.log so you can see what happened.

$ErrorActionPreference = "Continue"

# Force TLS 1.2 — older PowerShell defaults can fail on AWS S3
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

# Resolve paths relative to this script, not the caller's cwd
$scriptDir   = $PSScriptRoot
$manifestPath = Join-Path $scriptDir "..\data\images-manifest.json"
$logPath     = Join-Path $scriptDir "download.log"

Write-Host "Script dir : $scriptDir"
Write-Host "Manifest   : $manifestPath"
Write-Host "Log        : $logPath"
Write-Host ""

if (-not (Test-Path $manifestPath)) {
    Write-Host "ERROR: manifest not found at $manifestPath" -ForegroundColor Red
    exit 1
}

"=== run started $(Get-Date -Format o) ===" | Out-File -FilePath $logPath -Encoding utf8

$manifest = Get-Content -Raw $manifestPath | ConvertFrom-Json
$total = $manifest.images.Count
Write-Host "Found $total entries in manifest`n"

$ok = 0; $skip = 0; $fail = 0
$i = 0
foreach ($img in $manifest.images) {
    $i++
    $out = Join-Path $scriptDir $img.filename
    if (Test-Path $out) {
        Write-Host "[$i/$total] SKIP (exists): $($img.filename)"
        "SKIP $($img.filename)" | Out-File -FilePath $logPath -Append -Encoding utf8
        $skip++
        continue
    }
    try {
        Invoke-WebRequest -Uri $img.url -OutFile $out -UseBasicParsing -TimeoutSec 60 -UserAgent "Mozilla/5.0 FBCNB-Cloner"
        $size = (Get-Item $out).Length
        Write-Host "[$i/$total] OK ($size bytes): $($img.filename)"
        "OK $($img.filename) $size" | Out-File -FilePath $logPath -Append -Encoding utf8
        $ok++
    } catch {
        $msg = $_.Exception.Message
        Write-Host "[$i/$total] FAIL: $($img.filename)  --  $msg" -ForegroundColor Yellow
        "FAIL $($img.filename) $msg" | Out-File -FilePath $logPath -Append -Encoding utf8
        $fail++
    }
}

Write-Host ""
Write-Host "Done. $ok downloaded, $skip already-existed, $fail failed (of $total total)." -ForegroundColor Cyan
"=== run finished $(Get-Date -Format o) :: $ok ok / $skip skip / $fail fail ===" | Out-File -FilePath $logPath -Append -Encoding utf8
