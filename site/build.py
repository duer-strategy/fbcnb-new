#!/usr/bin/env python3
"""
Build a static FBCNB-styled HTML site from the captured markdown content.

Pure stdlib — no pip installs required. Run from this folder:

    python build.py

Outputs 32 HTML pages + style.css next to this file.
"""

import json
import re
import sys
from datetime import datetime
from pathlib import Path

# ---------- Paths ----------
HERE    = Path(__file__).resolve().parent
ROOT    = HERE.parent
CONTENT = ROOT / "content"
SITE    = HERE

# Canonical JSON-LD schema (single source of truth at data/schema-jsonld.html).
# If the file is missing we still build, just without schema.
_schema_path = ROOT / "data" / "schema-jsonld.html"
SCHEMA_SNIPPET = _schema_path.read_text(encoding="utf-8") if _schema_path.exists() else ""

# ---------- Top-bar nav (mirrors live FBCNB.org) ----------
TOP_NAV = [
    ("DISCOVER",      "discover.html"),
    ("CONNECT",       "connect.html"),
    ("GROW",          "grow.html"),
    ("SERVE",         "serve.html"),
    ("KIDS ACADEMY",  "kidsacademy.html"),
]

# ---------- Per-page hero image ----------
HERO_IMAGE = {
    "discover":         "discoverheader.jpg",
    "god":              "godheadercollage.jpg",
    "visit":            "visitheader2.jpg",
    "beliefs":          "beliefsheader.jpg",
    "staff":            "header2.jpg",
    "connect":          "connectheader.jpg",
    "children":         "chhdrpara.png",
    "students":         "studentpageheader2024.jpg",
    "adults":           "adultsheader.jpg",
    # seniors      — no banner on live site
    # youngadults  — no banner on live site
    "grow":             "growheader.jpg",
    # sermons      — no banner on live site
    # blog         — no banner on live site
    "resources":        "resourcesheader.jpg",
    "serve":            "servechurchheader.jpg",
    "serve-church":     "servechurchheader.jpg",
    "serve-community":  "communityheader.jpg",
    "serve-world":      "worldheader.jpg",
    "give":             "header2.jpg",
    "kidsacademy":      "childrenheader.jpg",
    # discoverfirst — no banner on live site
    "griefshare":       "griefshareheader1600x600.jpg",
    "smallgroups":      "gary-and-sally-small-group.jpg",
    "christmas":        "christmas-webpage-header-2024.png",
    "elders":           "fbnbbrandgreen1600x600-01.jpg",
    "building":         "fbnbbrandgreen1600x600-01.jpg",
    "forms":            "fbnbbrandgreen1600x600-01.jpg",
    "events":           "fbnbbrandgreen1600x600-01.jpg",
    "athletics":        "fbnbbrandgreen1600x600-01.jpg",
    # sermon-praise — no banner on live site
}

HERO_LABEL = {
    "discoverfirst":    "MEMBERSHIP",
    "sermon-praise":    "PRAISE",
    "serve-church":     "SERVE THE CHURCH",
    "serve-community":  "SERVE THE COMMUNITY",
    "serve-world":      "SERVE THE WORLD",
    "youngadults":      "YOUNG ADULTS",
    "kidsacademy":      "KIDS ACADEMY",
    "smallgroups":      "SMALL GROUPS",
    "discover":         "DISCOVER",
    "god":              "GOD",
    "visit":            "VISIT",
    "beliefs":          "BELIEFS",
    "staff":            "STAFF",
    "connect":          "CONNECT",
    "children":         "CHILDREN",
    "students":         "STUDENTS",
    "adults":           "ADULTS",
    "seniors":          "SENIORS",
    "grow":             "GROW",
    "sermons":          "SERMONS",
    "blog":             "BLOG",
    "resources":        "RESOURCES",
    "serve":            "SERVE",
    "give":             "GIVE",
    "griefshare":       "GRIEFSHARE",
    "christmas":        "CHRISTMAS",
    "elders":           "ELDERS",
    "building":         "FOR GENERATIONS TO COME",
    "forms":            "FORMS",
    "events":           "EVENTS",
    "athletics":        "ATHLETICS",
}

HOMEPAGE_ROTATOR = ["rotator.jpg", "rotator-1.jpg", "rotator-2.jpg", "dsc2530.jpg", "img9923.jpg"]

HOMEPAGE_TILES = [
    ("gary-and-sally-small-group.jpg", "Small Groups", "smallgroups.html"),
    ("chhdrpara.png",                  "Children",     "children.html"),
    ("studentpageheader2024.jpg",      "Students",     "students.html"),
]

STAFF = [
    ("Dr. Brad H. McLean", "Pastor",                             "brad-5.jpg",          "pastor@fbcnb.org"),
    ("James Passman",      "Worship Pastor",                     "jamesp800.jpg",       "james@fbcnb.org"),
    ("Deryl Duer",         "Student Ministry Director",          "deryl800.jpg",        "deryl@fbcnb.org"),
    ("Roy Daves",          "Pastoral Care Director",             "roy-cube.jpg",        "roy@fbcnb.org"),
    ("Lesli Pearson",      "First Baptist Kids Academy Director","lesli-cube.jpg",      "lesli@fbcnb.org"),
    ("Amy Busse",          "Preschool Director",                 "amy-b-1.jpg",         "amy@fbcnb.org"),
    ("Nikki Henderson",    "Office Director",                    "nikki-new.png",       "nikki@fbcnb.org"),
    ("Kryssi Ajcip",       "Office Assistant",                   "ka800.jpg",           "kryssi@fbcnb.org"),
    ("L.J. Husemann",      "Facility Director",                  "lj800.jpg",           "lj@fbcnb.org"),
    ("Steve Williamson",   "Consultant",                         "steve-williamson.jpg","steve@fbcnb.org"),
    ("Daniel Pearson",     "Technical Director",                 "daniel-p.jpg",        "techdirector@fbcnb.org"),
]

# ---------- Tiny markdown -> HTML converter (no deps) ----------
def md2html(md: str) -> str:
    """Minimal markdown subset: headings, paragraphs, lists, blockquotes,
    bold, italic, links, hr, code spans. Sufficient for our content."""

    # Strip our front-matter lines
    md = re.sub(r"^\*\*URL:\*\*[^\n]*\n", "", md, flags=re.MULTILINE)
    md = re.sub(r"^\*\*Title:\*\*[^\n]*\n", "", md, flags=re.MULTILINE)

    # First H1 -> drop (becomes hero label)
    md = re.sub(r"^#\s+.+\n", "", md, count=1)

    out_lines: list[str] = []
    in_ul = in_ol = False
    in_blockquote = False

    def close_lists():
        nonlocal in_ul, in_ol
        if in_ul: out_lines.append("</ul>"); in_ul = False
        if in_ol: out_lines.append("</ol>"); in_ol = False

    def close_quote():
        nonlocal in_blockquote
        if in_blockquote: out_lines.append("</blockquote>"); in_blockquote = False

    def render_inline(t: str) -> str:
        # Escape angle brackets that aren't part of allowed HTML (we don't allow any inline HTML)
        # Keep simple: escape & first
        t = t.replace("&", "&amp;")
        # Don't escape angle brackets — markdown allows raw HTML; our content is safe.
        # Bold **x**
        t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
        # Italic *x* (lazy: avoids matching across lines)
        t = re.sub(r"(?<![\*\w])\*([^*\n]+)\*(?!\w)", r"<em>\1</em>", t)
        # Inline code `x`
        t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
        # Links [text](url)
        t = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', t)
        return t

    paragraph_buf: list[str] = []
    def flush_paragraph():
        if paragraph_buf:
            text = " ".join(paragraph_buf).strip()
            if text:
                out_lines.append(f"<p>{render_inline(text)}</p>")
            paragraph_buf.clear()

    for raw in md.splitlines():
        line = raw.rstrip()

        # blank line — flush paragraph & close blocks
        if not line.strip():
            flush_paragraph()
            close_lists()
            close_quote()
            continue

        # Horizontal rule
        if re.match(r"^[\-*_]{3,}\s*$", line):
            flush_paragraph(); close_lists(); close_quote()
            out_lines.append("<hr/>")
            continue

        # Headings (## / ### / ####)
        m = re.match(r"^(#{2,4})\s+(.+)$", line)
        if m:
            flush_paragraph(); close_lists(); close_quote()
            level = len(m.group(1))
            out_lines.append(f"<h{level}>{render_inline(m.group(2))}</h{level}>")
            continue

        # Blockquote
        if line.lstrip().startswith(">"):
            flush_paragraph(); close_lists()
            if not in_blockquote:
                out_lines.append("<blockquote>")
                in_blockquote = True
            content = re.sub(r"^\s*>\s?", "", line)
            out_lines.append(f"<p>{render_inline(content)}</p>")
            continue

        # Unordered list
        m = re.match(r"^\s*[\-\*]\s+(.+)$", line)
        if m:
            flush_paragraph(); close_quote()
            if in_ol:
                out_lines.append("</ol>"); in_ol = False
            if not in_ul:
                out_lines.append("<ul>"); in_ul = True
            out_lines.append(f"<li>{render_inline(m.group(1))}</li>")
            continue

        # Ordered list
        m = re.match(r"^\s*\d+\.\s+(.+)$", line)
        if m:
            flush_paragraph(); close_quote()
            if in_ul:
                out_lines.append("</ul>"); in_ul = False
            if not in_ol:
                out_lines.append("<ol>"); in_ol = True
            out_lines.append(f"<li>{render_inline(m.group(1))}</li>")
            continue

        # Otherwise — paragraph line
        close_lists(); close_quote()
        paragraph_buf.append(line)

    flush_paragraph(); close_lists(); close_quote()
    return "\n".join(out_lines)

# ---------- Header / Footer / Logo ----------
LOGO_SVG = """<svg class="brand-icon" viewBox="0 0 40 40" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
  <rect x="3"  y="2"  width="14" height="14" fill="currentColor"/>
  <rect x="23" y="2"  width="14" height="14" fill="currentColor"/>
  <rect x="3"  y="22" width="14" height="14" fill="currentColor"/>
  <rect x="23" y="22" width="14" height="14" fill="currentColor"/>
  <rect x="18" y="14" width="4"  height="12" fill="currentColor"/>
</svg>"""

def header_html(over_hero: bool) -> str:
    nav_links = "\n      ".join(f'<a href="{href}">{label}</a>' for label, href in TOP_NAV)
    cls = "site-header over-hero" if over_hero else "site-header"
    return f"""<header class="{cls}">
  <div class="inner">
    <a class="brand-mark" href="index.html">
      {LOGO_SVG}
      <span class="brand-text">FIRST BAPTIST<span class="sub">NEW BRAUNFELS</span></span>
    </a>
    <nav class="site-nav">
      {nav_links}
      <span class="search-icon" aria-hidden="true"></span>
      <!-- FBCNB-HAMBURGER -->
      <button class="hamburger" type="button" aria-label="Menu" aria-expanded="false" onclick="var h=this.closest('.site-header'); h.classList.toggle('menu-open'); this.setAttribute('aria-expanded', h.classList.contains('menu-open'));">
        <span></span><span></span><span></span>
      </button>
    </nav>
  </div>
</header>"""

FOOTER_HTML = """<!-- FBCNB-NEWSLETTER -->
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
</script>"""

# ---------- Hero builders ----------
def hero_for_page(slug: str, title: str) -> str:
    img = HERO_IMAGE.get(slug)
    label = HERO_LABEL.get(slug, title.upper())
    if not img:
        return ""
    bg = f'background-image: url("../images/{img}");'
    return f"""<section class="hero" style="{bg}">
  <div class="hero-inner">
    <h1>{label}</h1>
  </div>
</section>"""

def homepage_hero() -> str:
    slides = "\n  ".join(
        f'<div class="rotator-slide{" active" if i == 0 else ""}" style="background-image: url(\'../images/{img}\')"></div>'
        for i, img in enumerate(HOMEPAGE_ROTATOR)
    )
    dots = "".join(
        f'<button class="dot{" active" if i == 0 else ""}" data-slide="{i}" aria-label="Slide {i+1}"></button>'
        for i in range(len(HOMEPAGE_ROTATOR))
    )
    return f"""<section class="rotator">
  {slides}
  <div class="rotator-overlay">
    <h1 class="hero-tagline rotator-h1">Leading People to Jesus.</h1>
    <div class="hero-cta">
      <a class="btn-ghost" href="discover.html">I'm New</a>
      <a class="btn-ghost" href="sermons.html">Watch Online</a>
    </div>
  </div>
  <div class="rotator-dots">{dots}</div>
</section>
<script>
(function() {{
  var slides = document.querySelectorAll('.rotator-slide');
  var dots = document.querySelectorAll('.rotator-dots .dot');
  if (!slides.length) return;
  var i = 0;
  function go(n) {{
    slides[i].classList.remove('active');
    dots[i].classList.remove('active');
    i = (n + slides.length) % slides.length;
    slides[i].classList.add('active');
    dots[i].classList.add('active');
  }}
  setInterval(function() {{ go(i + 1); }}, 5000);
  dots.forEach(function(d, idx) {{ d.addEventListener('click', function() {{ go(idx); }}); }});
}})();
</script>"""

# ---------- Custom page bodies ----------
def staff_grid_html() -> str:
    cards = []
    for name, role, img, email in STAFF:
        cards.append(f"""<div class="staff-card">
  <img src="../images/{img}" alt="{name}" />
  <div class="name">{name}</div>
  <div class="role">{role}</div>
  <div class="role"><a href="mailto:{email}">{email}</a></div>
</div>""")
    return '<div class="staff-grid">\n' + "\n".join(cards) + '\n</div>'

def homepage_body_html() -> str:
    tiles = "\n  ".join(
        f'<a class="tile" href="{href}" style="background-image: url(\'../images/{img}\')"><span>{label}</span></a>'
        for img, label, href in HOMEPAGE_TILES
    )
    return f"""<section class="band band-light">
  <article>
    <h2>Our purpose: To glorify God.</h2>
    <p>Our purpose guides all we do at First Baptist New Braunfels. We believe that we bring glory to God through being a shining light for the Gospel in our region and around the world.</p>
    <h2 style="margin-top:48px;">Our mission: Lead people to Jesus.</h2>
    <p>There is a beautiful simplicity in this statement.</p>
    <p><em>All people need Jesus. Jesus isn't for some and not for others. Jesus is the only name under heaven that has been given among men by which we must be saved.</em> (Acts 4:12, NASB)</p>
    <p>We're glad you're here! Please let us know how we can minister to you and help you connect with God and others.</p>
    <p style="text-align:center; margin-top:32px;">
      <a class="btn-outline" href="god.html" style="margin-right:10px;">Discover God</a>
      <a class="btn-outline" href="connect.html">Contact Us</a>
    </p>
  </article>
</section>

<section class="band band-sage">
  <div class="eyebrow">Latest Sermon</div>
  <h2 class="feature">Praise</h2>
  <p style="font-family:var(--serif); font-size:18px; margin:0 0 24px;">Isaiah 42:10-13 &nbsp;|&nbsp; Dr. Brad H. McLean &nbsp;|&nbsp; January 18, 2026</p>
  <div style="display:flex; gap:14px; justify-content:center;">
    <a class="btn-solid" href="sermon-praise.html">Listen Now</a>
    <a class="btn-solid" href="sermons.html">All Sermons</a>
  </div>
</section>

<section class="tile-row">
  {tiles}
</section>"""

# ---------- Page template ----------
PAGE_TPL = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>{title} | FBCNB</title>
<link rel="stylesheet" href="style.css" />
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap" rel="stylesheet" />
{schema}
</head>
<body>
{header}
{hero}
{notice}
{body}
{footer}
</body>
</html>
"""

NOTICE = '<div class="notice">Static preview clone &mdash; live site at <a href="https://fbcnb.org" target="_blank" rel="noopener">fbcnb.org</a></div>'

def render_page(title: str, hero_html: str, body_html: str, over_hero: bool) -> str:
    return PAGE_TPL.format(
        title=title,
        header=header_html(over_hero=over_hero),
        hero=hero_html,
        notice=NOTICE,
        body=body_html,
        footer=FOOTER_HTML,
        schema=SCHEMA_SNIPPET,
    )

def title_from_md(md_text: str) -> str:
    m = re.search(r"^#\s+(.+)$", md_text, re.MULTILINE)
    return m.group(1).strip() if m else "First Baptist Church New Braunfels"


# ---------- Sermon archive (Phase 4 W07 — driven by data/sermon-archive.json) ----------
SERMON_ARCHIVE_JSON = ROOT / "data" / "sermon-archive.json"

# sermon-praise.html is the hand-crafted Phase 3 W05 reference detail page.
# Don't regenerate it — it has rich scripture, outline, and speaker content
# that we don't have for other sermons in the archive.
SERMON_DETAIL_HANDCRAFTED = {"praise"}


def fmt_sermon_date(iso):
    if not iso:
        return ""
    try:
        d = datetime.strptime(iso, "%Y-%m-%d")
        return f"{d.strftime('%B')} {d.day}, {d.year}"
    except (ValueError, TypeError):
        return iso


def _slug_anchor(s):
    return re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-")


def render_sermon_detail(sermon, prev_s, next_s):
    title = sermon.get("title", "Sermon")
    slug = sermon["slug"]
    speaker = sermon.get("speaker") or "Speaker"
    reference = sermon.get("reference") or ""
    date_iso = sermon.get("date")
    date_pretty = fmt_sermon_date(date_iso)
    series = sermon.get("series") or ""
    video_url = sermon.get("video_url")
    audio_url = sermon.get("audio_url")

    crumbs_series = ""
    if series:
        crumbs_series = (
            '<a href="sermons.html#' + _slug_anchor(series) + '">' + series + '</a>'
            '<span class="sep">&rsaquo;</span>'
        )
    series_tag = '<span class="series-tag">' + series + '</span>' if series else ""

    meta_parts = []
    if reference:
        meta_parts.append("<strong>" + reference + "</strong>")
    meta_parts.append(speaker)
    if date_pretty:
        meta_parts.append(date_pretty)
    meta = " &middot; ".join(meta_parts)

    if video_url:
        video_block = (
            '<div class="video-frame" id="watch">'
            '<iframe src="' + video_url + '" allow="autoplay; fullscreen; picture-in-picture" '
            'allowfullscreen style="position:absolute; inset:0; width:100%; height:100%; border:0;"></iframe>'
            '</div>'
        )
    else:
        video_block = (
            '<div class="video-frame" id="watch" role="button" tabindex="0">'
            '<span class="play-big" aria-hidden="true">&#9654;</span>'
            '<span class="video-caption">Video link not yet captured</span>'
            '</div>'
        )

    if audio_url:
        audio_block = (
            '<div class="audio-row" id="audio">'
            '<div class="audio-icon" aria-hidden="true">&#9835;</div>'
            '<div class="audio-meta"><strong>Listen to this sermon</strong><span>MP3 audio</span></div>'
            '<div class="audio-actions"><a href="' + audio_url + '">Play</a>'
            '<a href="' + audio_url + '" download>Download</a></div>'
            '</div>'
        )
    else:
        audio_block = ""

    if reference:
        scripture_block = (
            '<section class="scripture-block" aria-label="Scripture passage">'
            '<h2>Scripture &middot; ' + reference + '</h2>'
            '<p class="passage" style="font-style:italic; color:var(--muted);">'
            'Open your Bible to ' + reference + ' to follow along.</p>'
            '</section>'
        )
    else:
        scripture_block = ""

    initials = "".join(w[0] for w in re.sub(r"[^A-Za-z\s]", "", speaker).split()[:2]).upper() or "FB"
    speaker_card = (
        '<aside class="speaker-card">'
        '<div class="avatar" aria-hidden="true">' + initials + '</div>'
        '<div class="speaker-info"><h3>' + speaker + '</h3>'
        '<p>Preached at FBCNB on ' + date_pretty + '.</p>'
        '</div></aside>'
    )

    import urllib.parse as _u
    share_subject = _u.quote("Sermon: " + title)
    share_row = (
        '<div class="share-row">'
        '<p class="share-label">Share</p>'
        '<a href="#" rel="noopener">Facebook</a>'
        '<a href="#" rel="noopener">X / Twitter</a>'
        '<a href="mailto:?subject=' + share_subject + '">Email</a>'
        '<a href="#">Copy link</a>'
        '</div>'
    )

    def pn_card(s, label):
        if not s:
            return '<span></span>'
        s_title = s.get("title", "")
        s_ref = s.get("reference") or ""
        sep = " &middot; " if s_ref else ""
        arrow_label = "&larr; Older" if label == "prev" else "Newer &rarr;"
        return (
            '<a href="sermon-' + s["slug"] + '.html" class="pn-' + label + '">'
            '<p class="pn-label">' + arrow_label + '</p>'
            '<p class="pn-title">' + s_title + sep + s_ref + '</p></a>'
        )

    prev_link = pn_card(prev_s, "prev")
    next_link = pn_card(next_s, "next")
    prev_next = '<nav class="prev-next">' + prev_link + next_link + '</nav>'

    body = (
        '<div class="sermon-detail-wrap">'
        '<p class="crumbs"><a href="sermons.html">All Sermons</a>'
        '<span class="sep">&rsaquo;</span>' + crumbs_series + title + '</p>'
        '<header class="sermon-head">' + series_tag +
        '<h1>' + title + '</h1>'
        '<p class="meta">' + meta + '</p></header>'
        + video_block + audio_block + scripture_block
        + speaker_card + share_row + prev_next +
        '</div>'
    )

    full_title = title + " | Sermons | First Baptist Church New Braunfels"
    return render_page(full_title, hero_html="", body_html=body, over_hero=False)


def build_sermon_detail_pages():
    """Read data/sermon-archive.json and write one sermon-{slug}.html per entry.
    Skips slugs in SERMON_DETAIL_HANDCRAFTED so the W05 reference page is preserved."""
    if not SERMON_ARCHIVE_JSON.exists():
        print("Skip sermon detail pages: data/sermon-archive.json not found.")
        return 0

    archive = json.loads(SERMON_ARCHIVE_JSON.read_text(encoding="utf-8"))
    sermons = archive.get("sermons", [])
    if not sermons:
        print("Skip sermon detail pages: archive has no sermons yet.")
        return 0

    sorted_sermons = sorted(
        sermons,
        key=lambda s: (s.get("date") or "0000-00-00"),
        reverse=True,
    )

    count = 0
    skipped = 0
    for i, s in enumerate(sorted_sermons):
        slug = s.get("slug", "")
        if not slug:
            continue
        if slug in SERMON_DETAIL_HANDCRAFTED:
            skipped += 1
            continue
        prev_s = sorted_sermons[i + 1] if i + 1 < len(sorted_sermons) else None
        next_s = sorted_sermons[i - 1] if i > 0 else None
        html_text = render_sermon_detail(s, prev_s, next_s)
        out = SITE / f"sermon-{slug}.html"
        out.write_text(html_text, encoding="utf-8")
        count += 1

    print(
        f"Sermon detail pages: wrote {count}, preserved {skipped} handcrafted "
        f"({', '.join('sermon-' + s for s in SERMON_DETAIL_HANDCRAFTED)})"
    )
    return count


# ---------- Main ----------
def main():
    md_files = sorted(CONTENT.glob("*.md"))
    if not md_files:
        print(f"No markdown found in {CONTENT}", file=sys.stderr)
        return 1

    print(f"Found {len(md_files)} markdown files")
    for md_path in md_files:
        slug    = md_path.stem
        md_text = md_path.read_text(encoding="utf-8")
        title   = title_from_md(md_text)

        DROPPED = {"athletics"}
        if slug in DROPPED:
            print(f"  drop {slug}.html (per content audit)")
            stale = SITE / f"{slug}.html"
            if stale.exists():
                stale.unlink()
                print(f"    removed stale {stale.name}")
            continue

        REDESIGNED = {
            "index", "discover", "connect", "grow", "serve", "kidsacademy",
            "plan-your-visit",
            "sermon-praise",                # W05 detail (sermons.html now data-driven, see render_sermons_page)
            "children", "students", "youngadults", "adults", "seniors",
            "beliefs",
            "styleguide",
        }
        if slug in REDESIGNED:
            print(f"  skip {slug}.html (redesigned / hand-authored)")
            continue
        if slug == "index":
            hero = homepage_hero()
            body = homepage_body_html()
        elif slug == "staff":
            hero = hero_for_page(slug, title)
            body = "<article>" + staff_grid_html() + "</article>"
        else:
            hero = hero_for_page(slug, title)
            body = "<article>" + md2html(md_text) + "</article>"

        page = render_page(title, hero, body, over_hero=bool(hero))
        out = SITE / f"{slug}.html"
        out.write_text(page, encoding="utf-8")
        print(f"  wrote {out.name}")

    print()
    build_sermons_archive_page()
    sermon_count = build_sermon_detail_pages()

    print(f"\nDone - {len(md_files)} markdown pages + {sermon_count} sermon detail pages.")
    print(f"Open: {SITE / 'index.html'}")
    return 0



# ---------- Sermons archive page (Phase 4 W08 — data-driven sermons.html) ----------

def _esc(s):
    """Minimal HTML escape for attribute and text content."""
    if s is None:
        return ""
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;").replace("'", "&#39;"))


def _book_from_ref(ref):
    """Return the bible book name from a reference like 'Isaiah 42:10-13' or None."""
    if not ref:
        return None
    m = re.match(r"^\s*((?:[123]\s+)?[A-Za-z]+(?:\s+of\s+\w+)?)", ref)
    return m.group(1).strip() if m else None


def _short_date(iso):
    """Return 'Jan 18, 2026' style for sermon cards."""
    if not iso:
        return ""
    try:
        d = datetime.strptime(iso, "%Y-%m-%d")
        return f"{d.strftime('%b')} {d.day}, {d.year}"
    except (ValueError, TypeError):
        return iso


def _render_sermon_card(sermon, is_handcrafted_target=False):
    """Render one sermon card with data attributes for client-side filtering."""
    slug = sermon.get("slug", "")
    title = sermon.get("title", "Untitled")
    speaker = sermon.get("speaker") or "Speaker"
    reference = sermon.get("reference") or "Topical"
    date_iso = sermon.get("date") or ""
    series = sermon.get("series") or ""
    year = date_iso[:4] if date_iso else ""
    book = _book_from_ref(reference) or ""
    href = f"sermon-{slug}.html"
    short_date = _short_date(date_iso)

    # Data attributes are lowercased simple ASCII for cheap JS string contains
    data_q = " ".join([title, speaker, reference, series]).lower()

    return (
        f'<li class="sermon-card" '
        f'data-q="{_esc(data_q)}" '
        f'data-speaker="{_esc(speaker)}" '
        f'data-year="{_esc(year)}" '
        f'data-book="{_esc(book)}" '
        f'data-date="{_esc(date_iso)}">'
        f'<div class="sermon-card-thumb">'
        f'<span class="play-mini" aria-hidden="true">&#9654;</span>'
        f'<span class="ref-badge">{_esc(reference)}</span>'
        f'</div>'
        f'<div class="sermon-card-body">'
        f'<p class="sermon-card-date">{_esc(short_date)}</p>'
        f'<h3><a href="{_esc(href)}">{_esc(title)}</a></h3>'
        f'<p class="sermon-card-speaker">{_esc(speaker)}</p>'
        f'<div class="sermon-card-actions">'
        f'<a href="{_esc(href)}">Watch</a>'
        f'<a href="{_esc(href)}#audio">Listen</a>'
        f'</div></div></li>'
    )


def _aggregate_series(sermons, top_n=3):
    """Group sermons by series, return [(name, count, latest_iso), ...] sorted by latest_iso desc."""
    from collections import defaultdict
    buckets = defaultdict(list)
    for s in sermons:
        series = s.get("series")
        if series:
            buckets[series].append(s.get("date") or "")
    rows = []
    for name, dates in buckets.items():
        latest = max(dates) if dates else ""
        rows.append((name, len(dates), latest))
    rows.sort(key=lambda r: r[2], reverse=True)
    return rows[:top_n]


def _build_filter_options(sermons):
    """Return (speakers_html, years_html, books_html) — option lists from real data."""
    speakers = sorted({s.get("speaker") for s in sermons if s.get("speaker")})
    years = sorted({(s.get("date") or "")[:4] for s in sermons if s.get("date")}, reverse=True)
    books = sorted({_book_from_ref(s.get("reference")) for s in sermons if _book_from_ref(s.get("reference"))})

    speakers_html = "\n".join(f'<option>{_esc(x)}</option>' for x in speakers)
    years_html = "\n".join(f'<option>{_esc(x)}</option>' for x in years if x)
    books_html = "\n".join(f'<option>{_esc(x)}</option>' for x in books)
    return speakers_html, years_html, books_html


SERMONS_PAGE_JS = r"""<script>
(function() {
  var grid = document.querySelector('.sermon-grid');
  if (!grid) return;
  var cards = Array.prototype.slice.call(grid.querySelectorAll('.sermon-card'));
  var form = document.querySelector('.sermon-controls-inner');
  var pageSize = 24;
  var currentPage = 1;
  var filtered = cards.slice();
  var paginationEl = document.querySelector('#sermons-pagination');
  var emptyEl = document.querySelector('#sermons-empty');
  var countEl = document.querySelector('#sermons-count');

  function values() {
    var fd = form ? new FormData(form) : null;
    return {
      q: fd ? (fd.get('q') || '').toString().trim().toLowerCase() : '',
      speaker: fd ? (fd.get('speaker') || '').toString() : '',
      year: fd ? (fd.get('year') || '').toString() : '',
      book: fd ? (fd.get('book') || '').toString() : '',
    };
  }

  function applyFilters() {
    var v = values();
    filtered = cards.filter(function(card) {
      if (v.q && card.dataset.q.indexOf(v.q) === -1) return false;
      if (v.speaker && card.dataset.speaker !== v.speaker) return false;
      if (v.year && card.dataset.year !== v.year) return false;
      if (v.book && card.dataset.book !== v.book) return false;
      return true;
    });
    currentPage = 1;
    repaint();
  }

  function repaint() {
    cards.forEach(function(c) { c.style.display = 'none'; });
    var start = (currentPage - 1) * pageSize;
    var end = start + pageSize;
    filtered.slice(start, end).forEach(function(c) { c.style.display = ''; });

    if (countEl) {
      countEl.textContent = filtered.length === cards.length
        ? (filtered.length + ' sermons')
        : (filtered.length + ' of ' + cards.length + ' sermons');
    }
    if (emptyEl) emptyEl.style.display = filtered.length ? 'none' : '';

    if (paginationEl) {
      paginationEl.innerHTML = '';
      var pages = Math.ceil(filtered.length / pageSize);
      if (pages <= 1) return;
      function btn(label, page, opts) {
        var el = document.createElement(opts && opts.disabled ? 'span' : 'a');
        el.textContent = label;
        if (opts && opts.current) el.className = 'current';
        if (opts && opts.nav) el.className = (el.className + ' nav-btn').trim();
        if (!(opts && opts.disabled)) {
          el.href = '#sermon-list';
          el.addEventListener('click', function(e) {
            e.preventDefault();
            currentPage = page;
            repaint();
            var anchor = document.getElementById('sermon-list');
            if (anchor) anchor.scrollIntoView({ behavior: 'smooth', block: 'start' });
          });
        }
        paginationEl.appendChild(el);
      }
      btn('← Prev', currentPage - 1, { nav: true, disabled: currentPage === 1 });
      var window_ = 2;
      var lo = Math.max(1, currentPage - window_);
      var hi = Math.min(pages, currentPage + window_);
      if (lo > 1) { btn('1', 1, {}); if (lo > 2) { var s = document.createElement('span'); s.textContent='…'; s.className='ellipsis'; paginationEl.appendChild(s); } }
      for (var p = lo; p <= hi; p++) btn(String(p), p, { current: p === currentPage });
      if (hi < pages) { if (hi < pages - 1) { var s2 = document.createElement('span'); s2.textContent='…'; s2.className='ellipsis'; paginationEl.appendChild(s2); } btn(String(pages), pages, {}); }
      btn('Next →', currentPage + 1, { nav: true, disabled: currentPage === pages });
    }
  }

  if (form) {
    form.addEventListener('input', applyFilters);
    form.addEventListener('change', applyFilters);
  }
  repaint();
})();
</script>"""


def build_sermons_archive_page():
    """Generate site/sermons.html driven by data/sermon-archive.json.
    Includes featured-latest, search/filter controls populated from real data,
    a series strip auto-aggregated by series count, and the full sermon list
    rendered as cards with data attributes for client-side filtering."""
    if not SERMON_ARCHIVE_JSON.exists():
        print("Skip sermons.html regeneration: archive JSON not found.")
        return False
    archive = json.loads(SERMON_ARCHIVE_JSON.read_text(encoding="utf-8"))
    sermons = archive.get("sermons", [])
    if not sermons:
        print("Skip sermons.html regeneration: archive empty.")
        return False

    # Sort newest first
    sorted_sermons = sorted(sermons, key=lambda s: s.get("date") or "0000-00-00", reverse=True)
    latest = sorted_sermons[0]

    # Featured section — from the latest sermon
    latest_slug = latest.get("slug", "")
    latest_title = latest.get("title", "")
    latest_ref = latest.get("reference") or ""
    latest_speaker = latest.get("speaker") or ""
    latest_date_pretty = fmt_sermon_date(latest.get("date"))
    latest_href = f"sermon-{latest_slug}.html"
    if latest_ref:
        latest_meta = f"<strong>{_esc(latest_ref)}</strong> &middot; {_esc(latest_speaker)} &middot; {_esc(latest_date_pretty)}"
    else:
        latest_meta = f"{_esc(latest_speaker)} &middot; {_esc(latest_date_pretty)}"

    featured_html = (
        '<section class="sermon-featured" aria-label="Latest sermon">'
        '<div class="sermon-featured-inner">'
        '<div class="sf-media">'
        f'<a href="{_esc(latest_href)}" class="sf-media-link" aria-label="Watch the latest sermon">'
        '<div class="sf-thumb" aria-hidden="true">'
        '<span class="sf-play" aria-hidden="true">&#9654;</span>'
        '</div></a></div>'
        '<div class="sf-meta">'
        '<p class="eyebrow">Latest Sermon</p>'
        f'<h2>{_esc(latest_title)}</h2>'
        f'<p class="ref">{latest_meta}</p>'
        '<div class="sf-actions">'
        f'<a class="btn-primary" href="{_esc(latest_href)}">Watch</a>'
        f'<a class="btn-outline" href="{_esc(latest_href)}#audio">Listen</a>'
        '</div></div></div></section>'
    )

    # Filter options from real data
    speakers_html, years_html, books_html = _build_filter_options(sermons)
    controls_html = (
        '<section class="sermon-controls" aria-label="Search and filter sermons">'
        '<form class="sermon-controls-inner" role="search" onsubmit="return false">'
        '<label><span class="visually-hidden">Search sermons</span>'
        '<input type="search" name="q" placeholder="Search by title, speaker, or scripture…" /></label>'
        '<label><span class="visually-hidden">Filter by speaker</span>'
        '<select name="speaker"><option value="">All speakers</option>'
        f'{speakers_html}</select></label>'
        '<label><span class="visually-hidden">Filter by year</span>'
        '<select name="year"><option value="">All years</option>'
        f'{years_html}</select></label>'
        '<label><span class="visually-hidden">Filter by book</span>'
        '<select name="book"><option value="">All scripture</option>'
        f'{books_html}</select></label>'
        '</form></section>'
    )

    # Series strip — auto-aggregated, top 3 by latest sermon date
    series_rows = _aggregate_series(sermons, top_n=3)
    if series_rows:
        series_cards_html = ""
        for name, count, latest_iso in series_rows:
            anchor = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
            year_label = (latest_iso or "")[:4]
            series_cards_html += (
                '<li class="series-card">'
                f'<a href="#{anchor}" aria-label="Browse {_esc(name)} series">'
                f'<p class="series-eyebrow">{count} sermon{"s" if count != 1 else ""}'
                f'{" &middot; latest " + year_label if year_label else ""}</p>'
                f'<h3>{_esc(name)}</h3>'
                f'<p class="series-meta">Click to filter the archive to this series.</p>'
                '</a></li>'
            )
        series_html = (
            '<section class="sermon-series" aria-label="Sermon series">'
            '<h2>Top Series</h2>'
            f'<ul class="series-row">{series_cards_html}</ul>'
            '</section>'
        )
    else:
        series_html = ""

    # Sermon list — render every card
    cards_html = "".join(_render_sermon_card(s) for s in sorted_sermons)
    list_html = (
        '<section class="sermon-list" id="sermon-list" aria-label="Sermon archive">'
        '<h2>Full Archive <span id="sermons-count" style="font-weight:400;color:var(--muted);font-size:13px;letter-spacing:0;text-transform:none;margin-left:8px;"></span></h2>'
        f'<ul class="sermon-grid">{cards_html}</ul>'
        '<p id="sermons-empty" style="display:none;text-align:center;padding:40px 0;color:var(--muted);font-style:italic;">No sermons match your filters. Clear them to see all.</p>'
        '<nav class="pagination" id="sermons-pagination" aria-label="Sermon pagination"></nav>'
        '</section>'
    )

    # Hero + body
    hero_html = (
        '<section class="page-hero">'
        '<div class="page-hero-inner">'
        '<p class="eyebrow">Sermon Archive</p>'
        '<h1>Watch &amp; Listen</h1>'
        f'<p class="lede">Sunday teaching from First Baptist New Braunfels. {len(sermons)} sermons going back to '
        f'{(min((s.get("date") or "0000") for s in sermons))[:4]}. Search by speaker, scripture, or series.</p>'
        '</div></section>'
    )
    body_html = featured_html + controls_html + series_html + list_html + SERMONS_PAGE_JS

    page = render_page(
        title="Sermons | First Baptist Church New Braunfels",
        hero_html=hero_html,
        body_html=body_html,
        over_hero=False,
    )
    out = SITE / "sermons.html"
    out.write_text(page, encoding="utf-8")
    print(f"Sermons archive page: wrote sermons.html ({len(sorted_sermons)} cards embedded)")
    return True


if __name__ == "__main__":
    sys.exit(main())
