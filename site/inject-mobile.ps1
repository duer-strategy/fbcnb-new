# Adds the mobile hamburger button to the site-nav and the bottom-fixed
# mobile action bar to every HTML page in this folder. Idempotent — re-running
# is safe; pages that already have the elements are skipped per-element.
#
# Run from the site folder:
#     powershell -ExecutionPolicy Bypass -File .\inject-mobile.ps1

$ErrorActionPreference = "Stop"
$siteDir = $PSScriptRoot

# Markers used to detect already-injected content (idempotency).
$hamMarker = "<!-- FBCNB-HAMBURGER -->"
$barMarker = "<!-- FBCNB-MOBILEBAR -->"
$jsMarker  = "<!-- FBCNB-MOBILE-JS -->"

$hamburgerHtml = @"
$hamMarker
<button class="hamburger" type="button" aria-label="Menu" aria-expanded="false" onclick="var h=this.closest('.site-header'); h.classList.toggle('menu-open'); this.setAttribute('aria-expanded', h.classList.contains('menu-open'));">
  <span></span><span></span><span></span>
</button>
"@

$mobileBarHtml = @"
$barMarker
<nav class="mobile-action-bar" aria-label="Mobile quick actions">
  <a href="plan-your-visit.html">Plan a Visit</a>
  <a href="sermons.html">Watch</a>
  <a href="give.html">Give</a>
</nav>
"@

# Tiny script that closes the menu when a nav link is tapped (good UX on mobile)
$mobileJs = @"
$jsMarker
<script>
(function() {
  document.querySelectorAll('.site-nav a').forEach(function(a) {
    a.addEventListener('click', function() {
      var h = a.closest('.site-header');
      if (h) h.classList.remove('menu-open');
    });
  });
})();
</script>
"@

$count = @{ ham = 0; bar = 0; js = 0; skipped = 0 }

Get-ChildItem -Path $siteDir -Filter "*.html" | Sort-Object Name | ForEach-Object {
    $f = $_.FullName
    $content = [System.IO.File]::ReadAllText($f, [System.Text.UTF8Encoding]::new($false))
    $original = $content
    $msgs = @()

    # 1) Hamburger button — insert just before the closing </nav> of .site-nav
    if (-not $content.Contains($hamMarker)) {
        # Find the closing </nav> that follows class="site-nav"
        $rx = [regex]'(<nav\s+class="site-nav"[^>]*>[\s\S]*?)</nav>'
        $m = $rx.Match($content)
        if ($m.Success) {
            $replacement = $m.Groups[1].Value + $hamburgerHtml + "`n</nav>"
            $content = $rx.Replace($content, [System.Text.RegularExpressions.Regex]::Escape($replacement).Replace('\$', '$'), 1)
            # Safer approach: do a string replace using the matched value
            $content = $original.Replace($m.Value, $m.Groups[1].Value + $hamburgerHtml + "`n</nav>")
            $count.ham++
            $msgs += "ham"
        } else {
            $msgs += "no-nav"
        }
    }

    # 2) Mobile action bar — insert just before </body>
    if (-not $content.Contains($barMarker)) {
        $idx = $content.LastIndexOf("</body>")
        if ($idx -ge 0) {
            $content = $content.Substring(0, $idx) + $mobileBarHtml + "`n" + $content.Substring($idx)
            $count.bar++
            $msgs += "bar"
        }
    }

    # 3) Menu-close JS — insert just before </body> too (after the bar)
    if (-not $content.Contains($jsMarker)) {
        $idx = $content.LastIndexOf("</body>")
        if ($idx -ge 0) {
            $content = $content.Substring(0, $idx) + $mobileJs + "`n" + $content.Substring($idx)
            $count.js++
            $msgs += "js"
        }
    }

    if ($content -ne $original) {
        [System.IO.File]::WriteAllText($f, $content, [System.Text.UTF8Encoding]::new($false))
        Write-Host "INJECTED ($($msgs -join ',')): $($_.Name)" -ForegroundColor Green
    } else {
        Write-Host "SKIP (already mobile-ready): $($_.Name)" -ForegroundColor Yellow
        $count.skipped++
    }
}

Write-Host ""
Write-Host "Done. hamburgers: $($count.ham), action-bars: $($count.bar), js-blocks: $($count.js), fully-skipped: $($count.skipped)" -ForegroundColor Cyan
