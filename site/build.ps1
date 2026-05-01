# FBCNB site builder — pure PowerShell, no Python or other tooling required.
# Reads ../content/*.md and generates styled HTML in this folder.
#
# Run from this folder:
#     powershell -ExecutionPolicy Bypass -File .\build.ps1

$ErrorActionPreference = "Stop"

$siteDir    = $PSScriptRoot
$contentDir = Join-Path (Split-Path -Parent $siteDir) "content"

# Load canonical JSON-LD schema (single source of truth at data/schema-jsonld.html).
# If the file is missing we still build, just without schema.
$schemaPath = Join-Path (Split-Path -Parent $siteDir) "data\schema-jsonld.html"
$schemaSnippet = ""
if (Test-Path $schemaPath) {
    $schemaSnippet = [System.IO.File]::ReadAllText($schemaPath, [System.Text.UTF8Encoding]::new($false))
}

# ---------- Per-page hero image ----------
$heroImage = @{
    "discover"        = "discoverheader.jpg"
    "god"             = "godheadercollage.jpg"
    "visit"           = "visitheader2.jpg"
    "beliefs"         = "beliefsheader.jpg"
    "staff"           = "header2.jpg"
    "connect"         = "connectheader.jpg"
    "children"        = "chhdrpara.png"
    "students"        = "studentpageheader2024.jpg"
    "adults"          = "adultsheader.jpg"
    # seniors      — no banner on live site
    # youngadults  — no banner on live site
    "grow"            = "growheader.jpg"
    # sermons      — no banner on live site
    # blog         — no banner on live site
    "resources"       = "resourcesheader.jpg"
    "serve"           = "servechurchheader.jpg"
    "serve-church"    = "servechurchheader.jpg"
    "serve-community" = "communityheader.jpg"
    "serve-world"     = "worldheader.jpg"
    "give"            = "header2.jpg"
    "kidsacademy"     = "childrenheader.jpg"
    # discoverfirst — no banner on live site
    "griefshare"      = "griefshareheader1600x600.jpg"
    "smallgroups"     = "gary-and-sally-small-group.jpg"
    "christmas"       = "christmas-webpage-header-2024.png"
    "elders"          = "fbnbbrandgreen1600x600-01.jpg"
    "building"        = "fbnbbrandgreen1600x600-01.jpg"
    "forms"           = "fbnbbrandgreen1600x600-01.jpg"
    "events"          = "fbnbbrandgreen1600x600-01.jpg"
    "athletics"       = "fbnbbrandgreen1600x600-01.jpg"
    # sermon-praise — no banner on live site (single-sermon detail uses sticky white header)
}

$heroLabel = @{
    "discover"        = "DISCOVER"
    "god"             = "GOD"
    "visit"           = "VISIT"
    "beliefs"         = "BELIEFS"
    "staff"           = "STAFF"
    "connect"         = "CONNECT"
    "children"        = "CHILDREN"
    "students"        = "STUDENTS"
    "adults"          = "ADULTS"
    "seniors"         = "SENIORS"
    "youngadults"     = "YOUNG ADULTS"
    "grow"            = "GROW"
    "sermons"         = "SERMONS"
    "blog"            = "BLOG"
    "resources"       = "RESOURCES"
    "serve"           = "SERVE"
    "serve-church"    = "SERVE THE CHURCH"
    "serve-community" = "SERVE THE COMMUNITY"
    "serve-world"     = "SERVE THE WORLD"
    "give"            = "GIVE"
    "kidsacademy"     = "KIDS ACADEMY"
    "discoverfirst"   = "MEMBERSHIP"
    "griefshare"      = "GRIEFSHARE"
    "smallgroups"     = "SMALL GROUPS"
    "christmas"       = "CHRISTMAS"
    "elders"          = "ELDERS"
    "building"        = "FOR GENERATIONS TO COME"
    "forms"           = "FORMS"
    "events"          = "EVENTS"
    "athletics"       = "ATHLETICS"
    "sermon-praise"   = "PRAISE"
}

# Staff data (for the special staff page)
$staffData = @(
    @{ name = "Dr. Brad H. McLean"; role = "Pastor";                              img = "brad-5.jpg";          email = "pastor@fbcnb.org" }
    @{ name = "James Passman";      role = "Worship Pastor";                      img = "jamesp800.jpg";       email = "james@fbcnb.org" }
    @{ name = "Deryl Duer";         role = "Student Ministry Director";           img = "deryl800.jpg";        email = "deryl@fbcnb.org" }
    @{ name = "Roy Daves";          role = "Pastoral Care Director";              img = "roy-cube.jpg";        email = "roy@fbcnb.org" }
    @{ name = "Lesli Pearson";      role = "First Baptist Kids Academy Director"; img = "lesli-cube.jpg";      email = "lesli@fbcnb.org" }
    @{ name = "Amy Busse";          role = "Preschool Director";                  img = "amy-b-1.jpg";         email = "amy@fbcnb.org" }
    @{ name = "Nikki Henderson";    role = "Office Director";                     img = "nikki-new.png";       email = "nikki@fbcnb.org" }
    @{ name = "Kryssi Ajcip";       role = "Office Assistant";                    img = "ka800.jpg";           email = "kryssi@fbcnb.org" }
    @{ name = "L.J. Husemann";      role = "Facility Director";                   img = "lj800.jpg";           email = "lj@fbcnb.org" }
    @{ name = "Steve Williamson";   role = "Consultant";                          img = "steve-williamson.jpg";email = "steve@fbcnb.org" }
    @{ name = "Daniel Pearson";     role = "Technical Director";                  img = "daniel-p.jpg";        email = "techdirector@fbcnb.org" }
)

# ---------- Header (transparent over hero, shows on every page) ----------
$logoSvg = @'
<svg class="brand-icon" viewBox="0 0 40 40" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
  <rect x="3"  y="2"  width="14" height="14" fill="currentColor"/>
  <rect x="23" y="2"  width="14" height="14" fill="currentColor"/>
  <rect x="3"  y="22" width="14" height="14" fill="currentColor"/>
  <rect x="23" y="22" width="14" height="14" fill="currentColor"/>
  <rect x="18" y="14" width="4"  height="12" fill="currentColor"/>
</svg>
'@

$headerHtml = @"
<header class="site-header over-hero">
  <div class="inner">
    <a class="brand-mark" href="index.html">
      $logoSvg
      <span class="brand-text">FIRST BAPTIST<span class="sub">NEW BRAUNFELS</span></span>
    </a>
    <nav class="site-nav">
      <a href="discover.html">DISCOVER</a>
      <a href="connect.html">CONNECT</a>
      <a href="grow.html">GROW</a>
      <a href="serve.html">SERVE</a>
      <a href="kidsacademy.html">KIDS ACADEMY</a>
      <span class="search-icon" aria-hidden="true"></span>
      <!-- FBCNB-HAMBURGER -->
      <button class="hamburger" type="button" aria-label="Menu" aria-expanded="false" onclick="var h=this.closest('.site-header'); h.classList.toggle('menu-open'); this.setAttribute('aria-expanded', h.classList.contains('menu-open'));">
        <span></span><span></span><span></span>
      </button>
    </nav>
  </div>
</header>
"@

$footerHtml = @'
<!-- FBCNB-NEWSLETTER -->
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

<footer class="site-footer">
  <div class="ftr-cta">
    <a class="btn-ghost" href="events.html">Events</a>
    <a class="btn-ghost" href="give.html">Giving</a>
  </div>
  <div class="ftr-cols">
    <div>
      <h4>First Baptist Church</h4>
      230 S Guenther Ave<br/>
      New Braunfels, Texas 78130<br/>
      830-625-9124<br/>
      <a href="mailto:firstbaptist@fbcnb.org">firstbaptist@fbcnb.org</a>
    </div>
    <div>
      <h4>Sunday Mornings</h4>
      9:30 &amp; 11:00 - Worship<br/>
      9:30 - Small Groups
    </div>
    <div>
      <h4>Connect</h4>
      Facebook &middot; Instagram &middot; YouTube<br/>
      <a href="connect.html">Connect Card</a><br/>
      <a href="forms.html">Prayer Request</a>
    </div>
  </div>
  <div class="copyright">
    Static preview rebuilt from fbcnb.org content. Original site &copy; First Baptist Church New Braunfels.
  </div>
</footer>

<!-- FBCNB-MOBILEBAR -->
<nav class="mobile-action-bar" aria-label="Mobile quick actions">
  <a href="plan-your-visit.html">Plan a Visit</a>
  <a href="sermons.html">Watch</a>
  <a href="give.html">Give</a>
</nav>

<!-- FBCNB-MOBILE-JS -->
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
'@

$noticeHtml = '<div class="notice">Static preview clone &mdash; live site at <a href="https://fbcnb.org" target="_blank" rel="noopener">fbcnb.org</a></div>'

# ---------- Markdown -> HTML ----------
function Convert-MarkdownToHtml {
    param([string]$md)

    # Strip our front-matter (URL/Title lines we added in scraping)
    $md = [regex]::Replace($md, '(?m)^\*\*URL:\*\*[^\r\n]*\r?\n', '')
    $md = [regex]::Replace($md, '(?m)^\*\*Title:\*\*[^\r\n]*\r?\n', '')
    # Drop the leading H1 (becomes the hero label)
    $md = [regex]::Replace($md, '(?m)^#\s+.+\r?\n', '', 1)

    $lines = $md -split "`r?`n"
    $out = New-Object System.Collections.Generic.List[string]
    $inUl = $false
    $inOl = $false
    $inBQ = $false
    $paraBuf = New-Object System.Collections.Generic.List[string]

    function Render-Inline([string]$t) {
        $t = $t -replace '\*\*([^\*]+)\*\*', '<strong>$1</strong>'
        $t = [regex]::Replace($t, '(?<![\*\w])\*([^\*\r\n]+)\*(?!\w)', '<em>$1</em>')
        $t = [regex]::Replace($t, '`([^`]+)`', '<code>$1</code>')
        $t = [regex]::Replace($t, '\[([^\]]+)\]\(([^)]+)\)', '<a href="$2">$1</a>')
        return $t
    }

    function Flush-Paragraph {
        if ($paraBuf.Count -gt 0) {
            $text = ($paraBuf -join ' ').Trim()
            if ($text) { $out.Add("<p>" + (Render-Inline $text) + "</p>") }
            $paraBuf.Clear()
        }
    }

    function Close-Lists {
        if ($script:inUl) { $out.Add('</ul>'); $script:inUl = $false }
        if ($script:inOl) { $out.Add('</ol>'); $script:inOl = $false }
    }

    function Close-Quote {
        if ($script:inBQ) { $out.Add('</blockquote>'); $script:inBQ = $false }
    }

    $script:inUl = $false
    $script:inOl = $false
    $script:inBQ = $false

    foreach ($raw in $lines) {
        $line = $raw.TrimEnd()

        if ([string]::IsNullOrWhiteSpace($line)) {
            Flush-Paragraph; Close-Lists; Close-Quote
            continue
        }

        # Horizontal rule
        if ($line -match '^[\-\*_]{3,}\s*$') {
            Flush-Paragraph; Close-Lists; Close-Quote
            $out.Add('<hr/>')
            continue
        }

        # Headings ## ### ####
        if ($line -match '^(#{2,4})\s+(.+)$') {
            Flush-Paragraph; Close-Lists; Close-Quote
            $level = $matches[1].Length
            $txt = Render-Inline $matches[2]
            $out.Add("<h$level>$txt</h$level>")
            continue
        }

        # Blockquote
        if ($line.TrimStart().StartsWith('>')) {
            Flush-Paragraph; Close-Lists
            if (-not $script:inBQ) { $out.Add('<blockquote>'); $script:inBQ = $true }
            $content = $line -replace '^\s*>\s?', ''
            $out.Add("<p>" + (Render-Inline $content) + "</p>")
            continue
        }

        # Unordered list
        if ($line -match '^\s*[\-\*]\s+(.+)$') {
            Flush-Paragraph; Close-Quote
            if ($script:inOl) { $out.Add('</ol>'); $script:inOl = $false }
            if (-not $script:inUl) { $out.Add('<ul>'); $script:inUl = $true }
            $out.Add("<li>" + (Render-Inline $matches[1]) + "</li>")
            continue
        }

        # Ordered list
        if ($line -match '^\s*\d+\.\s+(.+)$') {
            Flush-Paragraph; Close-Quote
            if ($script:inUl) { $out.Add('</ul>'); $script:inUl = $false }
            if (-not $script:inOl) { $out.Add('<ol>'); $script:inOl = $true }
            $out.Add("<li>" + (Render-Inline $matches[1]) + "</li>")
            continue
        }

        Close-Lists; Close-Quote
        $paraBuf.Add($line)
    }
    Flush-Paragraph; Close-Lists; Close-Quote

    return ($out -join "`n")
}

# ---------- Per-page renderers ----------
function Get-HeroHtml([string]$slug, [string]$title) {
    if (-not $heroImage.ContainsKey($slug)) { return "" }
    $img = $heroImage[$slug]
    $label = if ($heroLabel.ContainsKey($slug)) { $heroLabel[$slug] } else { $title.ToUpper() }
    $bg = "background-image: url(`"../images/$img`");"
    return @"
<section class="hero" style="$bg">
  <div class="hero-inner">
    <h1>$label</h1>
  </div>
</section>
"@
}

function Get-StaffGridHtml {
    $cards = New-Object System.Collections.Generic.List[string]
    foreach ($s in $staffData) {
        $cards.Add(@"
<div class="staff-card">
  <img src="../images/$($s.img)" alt="$($s.name)" />
  <div class="name">$($s.name)</div>
  <div class="role">$($s.role)</div>
  <div class="role"><a href="mailto:$($s.email)">$($s.email)</a></div>
</div>
"@)
    }
    return '<div class="staff-grid">' + ($cards -join "`n") + '</div>'
}

function Get-PageTitleFromMd([string]$md) {
    $m = [regex]::Match($md, '(?m)^#\s+(.+)$')
    if ($m.Success) { return $m.Groups[1].Value.Trim() }
    return "First Baptist Church New Braunfels"
}

function Build-Page([string]$slug, [string]$title, [string]$heroHtml, [string]$bodyHtml) {
    $page = @"
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>$title | FBCNB</title>
<link rel="stylesheet" href="style.css" />
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap" rel="stylesheet" />
$schemaSnippet
</head>
<body>
$headerHtml
$heroHtml
$noticeHtml
$bodyHtml
$footerHtml
</body>
</html>
"@
    return $page
}

# ---------- Main loop ----------
$mdFiles = Get-ChildItem -Path $contentDir -Filter "*.md" | Sort-Object Name
Write-Host "Found $($mdFiles.Count) markdown files`n" -ForegroundColor Cyan

foreach ($md in $mdFiles) {
    $slug = [System.IO.Path]::GetFileNameWithoutExtension($md.Name)
    $mdText = Get-Content -Raw -Path $md.FullName -Encoding UTF8
    $title = Get-PageTitleFromMd $mdText

    # Phase 3 redesigned pages — leave alone so we don't clobber the W03–W06 work.
    # Add new redesigned pages to this list as they ship.
    $redesigned = @(
        "index", "discover", "connect", "grow", "serve", "kidsacademy",      # original hand-authored
        "plan-your-visit",                                                   # W02 funnel
        "sermons", "sermon-praise",                                          # W04 archive + W05 detail
        "children", "students", "youngadults", "adults", "seniors",          # W03 audience pages
        "beliefs",                                                           # W06 doctrinal accordion
        "styleguide"                                                         # internal reference page
    )
    if ($redesigned -contains $slug) {
        Write-Host "  skip $slug.html (redesigned / hand-authored)" -ForegroundColor Yellow
        continue
    }

    $heroHtml = Get-HeroHtml -slug $slug -title $title
    if ($slug -eq "staff") {
        $body = "<article>" + (Get-StaffGridHtml) + "</article>"
    } else {
        $body = "<article>" + (Convert-MarkdownToHtml $mdText) + "</article>"
    }

    $page = Build-Page -slug $slug -title $title -heroHtml $heroHtml -bodyHtml $body
    $outPath = Join-Path $siteDir "$slug.html"
    Set-Content -Path $outPath -Value $page -Encoding UTF8
    Write-Host "  wrote $slug.html" -ForegroundColor Green
}

Write-Host "`nDone. Refresh index.html in your browser." -ForegroundColor Cyan
