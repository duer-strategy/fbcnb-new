# Removes the "Static preview clone — live site at fbcnb.org" notice band
# from every HTML page in this folder. Idempotent — re-running is safe;
# pages that already had the band stripped are reported as skipped.
#
# This is the right thing to run once the redesign is far enough along
# that the preview-clone disclaimer is no longer needed (e.g., when moving
# to a staging environment or just before going live).
#
# Run from the site folder:
#     powershell -ExecutionPolicy Bypass -File .\strip-notice.ps1

$ErrorActionPreference = "Stop"
$siteDir = $PSScriptRoot

# Match the entire <div class="notice">...</div> band on a single line.
# The clone build emits this on one line so a simple non-greedy regex is safe.
$pattern = '<div class="notice">[\s\S]*?</div>\s*'

$stripped = 0
$skipped  = 0

Get-ChildItem -Path $siteDir -Filter "*.html" | Sort-Object Name | ForEach-Object {
    $f = $_.FullName
    $content = [System.IO.File]::ReadAllText($f, [System.Text.UTF8Encoding]::new($false))

    if ($content -notmatch '<div class="notice">') {
        Write-Host "SKIP (no notice band): $($_.Name)" -ForegroundColor Yellow
        $skipped++
        return
    }

    $newContent = [regex]::Replace($content, $pattern, '', 'IgnoreCase')

    if ($newContent -eq $content) {
        Write-Host "WARN (pattern matched but no change): $($_.Name)" -ForegroundColor Red
        return
    }

    [System.IO.File]::WriteAllText($f, $newContent, [System.Text.UTF8Encoding]::new($false))
    Write-Host "STRIPPED: $($_.Name)" -ForegroundColor Green
    $stripped++
}

Write-Host ""
Write-Host "Done. $stripped stripped, $skipped already clean." -ForegroundColor Cyan
