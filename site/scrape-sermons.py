#!/usr/bin/env python3
"""
Scrape pages 2..29 of fbcnb.org/grow/sermons/ and merge into
../data/sermon-archive.json.

Run from a Windows / Mac / Linux shell with normal internet access:

    cd "C:\\Users\\Owner\\OneDrive\\Desktop\\FBCNB\\FBCNB.org-website\\site"
    python scrape-sermons.py

The cowork sandbox cannot reach fbcnb.org (egress allowlist) — that is why
this lives as a local-run script rather than running automatically.

What it does:
- Fetches each sermon listing page (?page=N) from page 2 to total_pages_on_source.
- Parses each sermon entry from the listing into a structured record.
- Optionally fetches each /sermon/<slug>/ detail page to harvest video/audio URLs.
- Merges into the existing data/sermon-archive.json (won't clobber what's already there).
- Updates last_scraped timestamp and pagination_status.

Pure stdlib — no `pip install` required. Uses urllib + html.parser + json.
"""

from __future__ import annotations

import datetime as dt
import html
import html.parser
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

# ---------- Paths ----------
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = ROOT / "data"
ARCHIVE_JSON = DATA / "sermon-archive.json"

# ---------- Config ----------
BASE_URL    = "https://fbcnb.org/grow/sermons/"
DETAIL_BASE = "https://fbcnb.org/sermon/"
USER_AGENT  = "Mozilla/5.0 FBCNB-RebuildBot/1.0 (sermon-archive backfill)"
SLEEP_SEC   = 0.6   # be polite — small church server, no need to hammer
TIMEOUT_SEC = 30
FETCH_DETAILS = False  # default off: detail-page fetches are slow / often timeout. Set True later to enrich with video/audio URLs.


# ---------- HTTP ----------
def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=TIMEOUT_SEC) as r:
        ct = r.headers.get("content-type", "")
        # Try utf-8; fall back to latin-1 if site mis-declares
        raw = r.read()
        for enc in ("utf-8", "latin-1"):
            try:
                return raw.decode(enc)
            except UnicodeDecodeError:
                continue
        return raw.decode("utf-8", errors="replace")


# ---------- Listing parser ----------
# The live FBCNB sermon listing page renders entries inside repeated blocks.
# Without server access here we can't observe exact selectors, so we
# parse defensively: look for date headings, sermon links, scripture refs,
# and speaker names in proximity.
#
# Pattern observed from page 1 capture:
#   - Date line (e.g. "January 18, 2026")
#   - Linked title pointing at /sermon/<slug>/
#   - Scripture reference (e.g. "Isaiah 42:10-13") — sometimes "—" if absent
#   - Speaker name (e.g. "Dr. Brad H. McLean")

DATE_RE = re.compile(
    r"\b(January|February|March|April|May|June|July|August|September|October|November|December)"
    r"\s+(\d{1,2}),\s+(\d{4})\b"
)
SLUG_LINK_RE = re.compile(r'href="(/sermon/([^"/]+)/?)"[^>]*>([^<]+)</a>', re.IGNORECASE)
REF_RE = re.compile(
    r"\b(Genesis|Exodus|Leviticus|Numbers|Deuteronomy|Joshua|Judges|Ruth|1 Samuel|2 Samuel|"
    r"1 Kings|2 Kings|1 Chronicles|2 Chronicles|Ezra|Nehemiah|Esther|Job|Psalms?|Proverbs|"
    r"Ecclesiastes|Song of Solomon|Isaiah|Jeremiah|Lamentations|Ezekiel|Daniel|Hosea|Joel|"
    r"Amos|Obadiah|Jonah|Micah|Nahum|Habakkuk|Zephaniah|Haggai|Zechariah|Malachi|Matthew|"
    r"Mark|Luke|John|Acts|Romans|1 Corinthians|2 Corinthians|Galatians|Ephesians|Philippians|"
    r"Colossians|1 Thessalonians|2 Thessalonians|1 Timothy|2 Timothy|Titus|Philemon|Hebrews|"
    r"James|1 Peter|2 Peter|1 John|2 John|3 John|Jude|Revelation)"
    r"\s+\d+(:\d+)?(-\d+(:\d+)?)?",
    re.IGNORECASE,
)
KNOWN_SPEAKERS = [
    "Randy Bales", "Dr. Barry Creamer", "Dr. Marc Drake", "Doug Dunnavant",
    "Dr. Rudy Gonzalez", "Dr. Andrew Jones", "Nathan Lino", "Dr. Brad H. McLean",
    "Dr. J.K. Minton", "Dr. Robby Partain", "Guest Preacher", "Dr. Juan Sanchez",
    "Bob Barber", "Jared Walley",
]


def month_to_iso(month_name: str, day: str, year: str) -> str:
    months = ["January", "February", "March", "April", "May", "June",
              "July", "August", "September", "October", "November", "December"]
    m = months.index(month_name) + 1
    return f"{int(year):04d}-{m:02d}-{int(day):02d}"


def parse_listing(page_html: str, page_num: int) -> list[dict]:
    """Best-effort parse of a sermon listing page.

    Returns a list of partial sermon dicts. Caller should fill in details.
    """
    out = []

    # Strip script/style noise
    cleaned = re.sub(r"<script.*?</script>", "", page_html, flags=re.DOTALL | re.IGNORECASE)
    cleaned = re.sub(r"<style.*?</style>", "", cleaned, flags=re.DOTALL | re.IGNORECASE)

    # Find all sermon detail links and walk a small text window around each.
    # Strategy: prefer the NEAREST date and reference *just before* the link,
    # not the first match in a wide window — adjacent listings can otherwise
    # inherit each other's metadata.
    matches = list(SLUG_LINK_RE.finditer(cleaned))
    for idx, match in enumerate(matches):
        href, slug, title_html = match.group(1), match.group(2), match.group(3)
        # Lookback ends at this link, starts at end of previous link (or 800 chars max).
        prev_end = matches[idx - 1].end() if idx > 0 else max(0, match.start() - 800)
        lookback_start = max(prev_end, match.start() - 800)
        lookback = cleaned[lookback_start:match.start()]
        # Forward window for speaker (usually appears after title)
        forward = cleaned[match.end():match.end() + 300]

        # Strip HTML for text searches
        lookback_text = html.unescape(re.sub(r"<[^>]+>", " ", lookback))
        forward_text  = html.unescape(re.sub(r"<[^>]+>", " ", forward))
        full_text     = lookback_text + " " + forward_text

        # Closest date BEFORE the link — pick the LAST date match in the lookback
        date_iso = None
        for date_m in DATE_RE.finditer(lookback_text):
            date_iso = month_to_iso(*date_m.groups())
        # If none found before, look in the forward window
        if not date_iso:
            date_m = DATE_RE.search(forward_text)
            if date_m:
                date_iso = month_to_iso(*date_m.groups())

        # Closest reference: prefer something in the forward window (often appears under the title);
        # fall back to nearest in lookback.
        reference = None
        ref_m = REF_RE.search(forward_text)
        if ref_m:
            reference = ref_m.group(0)
        else:
            for ref_m in REF_RE.finditer(lookback_text):
                reference = ref_m.group(0)

        speaker = None
        # Speaker most often appears after title; check forward first, then fall back
        for s in KNOWN_SPEAKERS:
            if s in forward_text:
                speaker = s
                break
        if not speaker:
            for s in KNOWN_SPEAKERS:
                if s in lookback_text:
                    speaker = s
                    break

        title = html.unescape(title_html).strip()

        out.append({
            "slug": slug,
            "date": date_iso,
            "title": title,
            "reference": reference,
            "speaker": speaker,
            "series": None,
            "video_url": None,
            "audio_url": None,
            "page": page_num,
        })

    # Dedupe by slug (the listing page sometimes links the same sermon twice — title + thumbnail)
    seen = set()
    deduped = []
    for s in out:
        if s["slug"] in seen:
            continue
        seen.add(s["slug"])
        deduped.append(s)
    return deduped


def parse_detail(detail_html: str) -> dict:
    """Pull video/audio URLs from a single sermon detail page if findable."""
    found = {"video_url": None, "audio_url": None}

    # Common video embed patterns
    vimeo = re.search(r"player\.vimeo\.com/video/(\d+)", detail_html)
    if vimeo:
        found["video_url"] = f"https://player.vimeo.com/video/{vimeo.group(1)}"
    else:
        yt = re.search(r"(?:youtube\.com/embed/|youtu\.be/)([A-Za-z0-9_\-]{6,})", detail_html)
        if yt:
            found["video_url"] = f"https://www.youtube.com/embed/{yt.group(1)}"

    # Audio MP3 link
    mp3 = re.search(r'href="([^"]+\.mp3[^"]*)"', detail_html, re.IGNORECASE)
    if mp3:
        url = mp3.group(1)
        if url.startswith("/"):
            url = "https://fbcnb.org" + url
        found["audio_url"] = url

    return found


# ---------- Series inference ----------
SERIES_HINTS = {
    "Isaiah": "Through Isaiah",
}


def infer_series(reference: str | None) -> str | None:
    if not reference:
        return None
    for book, series in SERIES_HINTS.items():
        if reference.lower().startswith(book.lower()):
            return series
    return None


# ---------- Main ----------
def main() -> int:
    if not ARCHIVE_JSON.exists():
        print(f"ERROR: archive seed not found at {ARCHIVE_JSON}", file=sys.stderr)
        return 1

    archive = json.loads(ARCHIVE_JSON.read_text(encoding="utf-8"))
    existing_slugs = {s["slug"] for s in archive.get("sermons", [])}
    total_pages = archive.get("total_pages_on_source", 29)

    print(f"Scraping pages 2..{total_pages} from {BASE_URL}")
    print(f"Already have {len(existing_slugs)} sermons in archive")

    new_count = 0
    fail_count = 0
    for page in range(2, total_pages + 1):
        url = f"{BASE_URL}?page={page}"
        try:
            print(f"  [page {page}/{total_pages}] fetching {url}", flush=True)
            html_text = fetch(url)
        except (urllib.error.URLError, TimeoutError) as e:
            print(f"    FAIL: {e}", file=sys.stderr)
            fail_count += 1
            time.sleep(SLEEP_SEC)
            continue

        sermons = parse_listing(html_text, page)
        page_added = 0
        for s in sermons:
            if s["slug"] in existing_slugs:
                continue
            s["series"] = infer_series(s.get("reference"))

            if FETCH_DETAILS:
                detail_url = f"{DETAIL_BASE}{s['slug']}/"
                try:
                    detail_text = fetch(detail_url)
                    s.update(parse_detail(detail_text))
                except Exception as e:
                    print(f"    detail fail for {s['slug']}: {e}", file=sys.stderr)
                time.sleep(SLEEP_SEC)

            archive["sermons"].append(s)
            existing_slugs.add(s["slug"])
            new_count += 1
            page_added += 1

        print(f"    +{page_added} new sermons (total parsed: {len(sermons)})")
        time.sleep(SLEEP_SEC)

    archive["last_scraped"] = dt.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    archive["pagination_status"]["pages_2_to_29_via_scraper"] = (fail_count == 0)

    # Sort by date descending
    archive["sermons"].sort(key=lambda s: (s.get("date") or "0000-00-00"), reverse=True)

    ARCHIVE_JSON.write_text(json.dumps(archive, indent=2, ensure_ascii=False) + "\n",
                            encoding="utf-8")

    print(f"\nDone. +{new_count} new sermons added. {fail_count} page fetch failures.")
    print(f"Total sermons in archive: {len(archive['sermons'])}")
    print(f"Archive saved: {ARCHIVE_JSON}")
    print("\nNext: run `python build.py` to regenerate sermons.html and detail pages.")
    return 0 if fail_count == 0 else 2


if __name__ == "__main__":
    sys.exit(main())
