# FBCNB image downloader — fallback for the 15 (or however many) S3-private files
#
# Strategy: scrape the live fbcnb.org pages where each missing image appears,
# extract the cdn.monkplatform.com URL (which is signed and publicly serves
# the image), and download through that.
#
# Run AFTER download-images.ps1 has populated the public files. This script
# only fetches files that aren't already on disk.

$ErrorActionPreference = "Continue"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$scriptDir = $PSScriptRoot
$logPath   = Join-Path $scriptDir "download-fallback.log"

# Filename → list of fbcnb.org pages that reference it (in priority order)
$filenameToPages = @{
    "young-adults-title-slide.png"                        = @("https://fbcnb.org/youngadults")
    "growheader.jpg"                                      = @("https://fbcnb.org/grow/")
    "saving.png"                                          = @("https://fbcnb.org/blog/")
    "resourcesheader.jpg"                                 = @("https://fbcnb.org/resources")
    "childrenheader.jpg"                                  = @("https://fbcnb.org/children")
    "hardy.jpg"                                           = @("https://fbcnb.org/smallgroups")
    "christmas-webpage-header-2024.png"                   = @("https://fbcnb.org/christmas/")
    "christmas-sing-along-webpage-header-2024-bkgd.png"   = @("https://fbcnb.org/christmas/")
    # Other commonly-private filenames — added defensively in case more appear
    "fbnbbrandgreen1600x600-01.jpg"                       = @("https://fbcnb.org/")
    "header5.jpg"                                         = @("https://fbcnb.org/", "https://fbcnb.org/seniors")
    "childrenheader4.jpg"                                 = @("https://fbcnb.org/", "https://fbcnb.org/children")
    "studentsheader2.jpg"                                 = @("https://fbcnb.org/")
    "rotator.jpg"                                         = @("https://fbcnb.org/")
    "rotator-1.jpg"                                       = @("https://fbcnb.org/")
    "rotator-2.jpg"                                       = @("https://fbcnb.org/")
    "dsc2530.jpg"                                         = @("https://fbcnb.org/")
    "img9923.jpg"                                         = @("https://fbcnb.org/")
}

"=== fallback run started $(Get-Date -Format o) ===" | Out-File -FilePath $logPath -Encoding utf8

# Cache page HTML so we don't re-download the same page multiple times
$pageCache = @{}
function Get-Page($url) {
    if ($pageCache.ContainsKey($url)) { return $pageCache[$url] }
    try {
        $resp = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 60 -UserAgent "Mozilla/5.0 FBCNB-Cloner"
        $pageCache[$url] = $resp.Content
        Write-Host "  fetched page: $url ($($resp.Content.Length) bytes)"
        return $resp.Content
    } catch {
        Write-Host "  page fetch FAILED: $url -- $($_.Exception.Message)" -ForegroundColor Yellow
        return $null
    }
}

$ok = 0; $skip = 0; $fail = 0
foreach ($pair in $filenameToPages.GetEnumerator()) {
    $filename = $pair.Key
    $pages    = $pair.Value
    $out      = Join-Path $scriptDir $filename

    if (Test-Path $out) {
        Write-Host "SKIP (exists): $filename"
        $skip++
        continue
    }

    $cdnUrl = $null
    foreach ($pageUrl in $pages) {
        $html = Get-Page $pageUrl
        if (-not $html) { continue }
        # Match cdn.monkplatform.com URLs ending in /<filename>?...
        $pattern = "https://cdn\.monkplatform\.com/image/[^""'\s)]+/" + [regex]::Escape($filename) + "(\?[^""'\s)]*)?"
        $m = [regex]::Match($html, $pattern)
        if ($m.Success) {
            $cdnUrl = $m.Value
            Write-Host "  found CDN url for $filename on $pageUrl"
            break
        }
    }

    if (-not $cdnUrl) {
        Write-Host "FAIL: no CDN url found for $filename"
        "FAIL no-cdn-url $filename" | Out-File -FilePath $logPath -Append -Encoding utf8
        $fail++
        continue
    }

    try {
        Invoke-WebRequest -Uri $cdnUrl -OutFile $out -UseBasicParsing -TimeoutSec 60 -UserAgent "Mozilla/5.0 FBCNB-Cloner"
        $size = (Get-Item $out).Length
        Write-Host "OK ($size bytes): $filename"
        "OK $filename $size" | Out-File -FilePath $logPath -Append -Encoding utf8
        $ok++
    } catch {
        $msg = $_.Exception.Message
        Write-Host "FAIL: $filename  --  $msg" -ForegroundColor Yellow
        "FAIL download $filename $msg" | Out-File -FilePath $logPath -Append -Encoding utf8
        $fail++
    }
}

Write-Host ""
Write-Host "Done. $ok downloaded via CDN, $skip already-existed, $fail failed." -ForegroundColor Cyan
"=== fallback run finished $(Get-Date -Format o) :: $ok ok / $skip skip / $fail fail ===" | Out-File -FilePath $logPath -Append -Encoding utf8
