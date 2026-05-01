# Adds the newsletter signup band immediately before <footer class="site-footer"> on
# every HTML page in this folder. Idempotent — re-running is safe; pages that
# already have the band are skipped.
#
# Run from the site folder:
#     powershell -ExecutionPolicy Bypass -File .\inject-newsletter.ps1

$ErrorActionPreference = "Stop"
$siteDir = $PSScriptRoot
$marker  = "<!-- FBCNB-NEWSLETTER -->"

$newsletterHtml = @"
$marker
<section class="newsletter-band" aria-label="Newsletter signup">
  <div class="newsletter-inner">
    <h2>Stay in the loop</h2>
    <p class="lede">A short weekly note on this Sunday's sermon and what's coming up.</p>
    <form class="newsletter-form" action="mailto:firstbaptist@fbcnb.org" method="post" enctype="text/plain">
      <label>
        <span class="visually-hidden">Email address</span>
        <input type="email" name="email" placeholder="you@example.com" required />
      </label>
      <button type="submit">Subscribe</button>
    </form>
    <p class="newsletter-fineprint">We'll only email about church updates. Unsubscribe anytime.</p>
  </div>
</section>
"@

$injected = 0
$skipped  = 0
$noFooter = 0
$pages    = @()

Get-ChildItem -Path $siteDir -Filter "*.html" | Sort-Object Name | ForEach-Object {
    $f = $_.FullName
    $content = [System.IO.File]::ReadAllText($f, [System.Text.UTF8Encoding]::new($false))

    if ($content.Contains($marker)) {
        Write-Host "SKIP (already has newsletter): $($_.Name)" -ForegroundColor Yellow
        $skipped++
        return
    }

    # Insert before <footer class="site-footer">
    $needle = '<footer class="site-footer">'
    $idx = $content.IndexOf($needle)
    if ($idx -lt 0) {
        Write-Host "WARN (no site-footer): $($_.Name)" -ForegroundColor Red
        $noFooter++
        return
    }

    $newContent = $content.Substring(0, $idx) + $newsletterHtml + "`n" + $content.Substring($idx)
    [System.IO.File]::WriteAllText($f, $newContent, [System.Text.UTF8Encoding]::new($false))
    Write-Host "INJECTED: $($_.Name)" -ForegroundColor Green
    $injected++
    $pages += $_.Name
}

Write-Host ""
Write-Host "Done. $injected injected, $skipped already had it, $noFooter had no <footer>." -ForegroundColor Cyan
