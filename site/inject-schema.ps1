# Injects the canonical JSON-LD schema (../data/schema-jsonld.html) into every
# .html file in this folder, just before </head>. Idempotent — re-running is
# safe; pages that already have the schema are skipped.
#
# Run from the site folder:
#     powershell -ExecutionPolicy Bypass -File .\inject-schema.ps1

$ErrorActionPreference = "Stop"

$siteDir   = $PSScriptRoot
$schemaPath = Join-Path (Split-Path -Parent $siteDir) "data\schema-jsonld.html"

if (-not (Test-Path $schemaPath)) {
    Write-Host "ERROR: schema source not found at $schemaPath" -ForegroundColor Red
    exit 1
}

# Marker tells us whether a page already has the schema. Lives at the top of
# the schema snippet itself, so the marker stays in sync with the content.
$marker = "<!-- FBCNB-SCHEMA -->"

$schema = [System.IO.File]::ReadAllText($schemaPath, [System.Text.UTF8Encoding]::new($false))

$injected = 0
$skipped  = 0
$missingHead = 0

Get-ChildItem -Path $siteDir -Filter "*.html" | Sort-Object Name | ForEach-Object {
    $f = $_.FullName
    $content = [System.IO.File]::ReadAllText($f, [System.Text.UTF8Encoding]::new($false))

    if ($content.Contains($marker)) {
        Write-Host "SKIP (already injected): $($_.Name)" -ForegroundColor Yellow
        $skipped++
        return
    }

    $idx = $content.IndexOf("</head>")
    if ($idx -lt 0) {
        Write-Host "WARN (no </head>): $($_.Name)" -ForegroundColor Red
        $missingHead++
        return
    }

    # Insert schema (with a trailing newline) just before </head>
    $newContent = $content.Substring(0, $idx) + $schema + "`n" + $content.Substring($idx)
    [System.IO.File]::WriteAllText($f, $newContent, [System.Text.UTF8Encoding]::new($false))
    Write-Host "INJECTED: $($_.Name)" -ForegroundColor Green
    $injected++
}

Write-Host ""
Write-Host "Done. $injected injected, $skipped already had it, $missingHead had no </head>." -ForegroundColor Cyan
