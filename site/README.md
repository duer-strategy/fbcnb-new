# FBCNB Rebuild — Static Site

This folder is the rebuilt FBCNB.org website: 32 self-contained HTML pages styled with a unified design system. Open `index.html` in any browser — no server required.

## Phase history

The site has been built up in phases. Each phase is additive — earlier work is preserved unless explicitly retired in the audit.

- **Phase 1** — initial faithful clone (FBCNB-replica look-and-feel, sage + deep teal palette).
- **Phase 2** — design-token spec (CSS variables, semantic colors, layout primitives).
- **Phase 3** — component build-out: audience pages (W03), sermon archive (W04), sermon detail (W05), beliefs accordion (W06), this-Sunday eyebrow band, newsletter signup, mobile action bar.
- **Phase 4 (2026-04-30, current)** — modern-minimal pass on top of Phase 3:
  - Body type unified on **Inter** (PT Serif retired from body — now reserved for pull-quotes via `--display-quote` token only).
  - Display headings de-shouted: dropped uppercase on hero/page-hero/article H1-H2, lowered weight from 900 → 700, tightened letter-spacing toward zero.
  - Palette tweaks: brand teal softened slightly (`#26585d` → `#2c6168`), ink darkened for contrast, paper-soft warmed slightly.
  - Site nav switched from uppercase chips to sentence-case quieter labels.
  - Tile labels and section eyebrows lighter-weight.
  - **No selectors renamed** — all Phase 4 changes are token redefinitions plus a single appended override block at the bottom of `style.css` (search for `PHASE 4`).
- **Audit fixes (same date):**
  - `athletics.html` dropped (TEST stub from 2022) — the build script's new `DROPPED` set keeps it gone on rebuilds and `athletics.md` is retained as a record.
  - `content/elders.md` — vague "October" → "October 2024".
  - `content/discoverfirst.md` — flagged with TODO comment about the elder-seating decision (page references "meeting with an elder" but elder selection is still in process per `/elders/`). Unblocks once the team confirms whether any elders are seated by launch.

## Rebuild from markdown

If you edit any file in `../content/`, regenerate the HTML:

```powershell
cd "C:\Users\Owner\OneDrive\Desktop\FBCNB\FBCNB.org-website\site"
python build.py
```

`build.py` is **pure Python stdlib** — no `pip install` required. It includes a tiny built-in markdown converter sufficient for our content subset.

The script handles three categories of pages:
- **DROPPED** — listed in the `DROPPED` set in `build.py`. Markdown retained, HTML not generated. Currently: `athletics`.
- **REDESIGNED** — listed in the `REDESIGNED` set. Hand-authored HTML (Phase 3 W03–W06 work) is left alone so the script doesn't clobber bespoke layouts. Currently: `index, discover, connect, grow, serve, kidsacademy, plan-your-visit, sermons, sermon-praise, children, students, youngadults, adults, seniors, beliefs, styleguide`.
- **GENERATED** — everything else. Rebuilt from `content/<slug>.md` on every run.

## Design tokens (Phase 4 — current)

- Primary teal `#2c6168` (softened from #26585d) — used for accents, links, button strokes
- Sage `#71b790` — secondary accent, kept for tile hovers and pull-quote rules
- Ink `#1f2326` — darker body text for contrast
- Paper `#ffffff` / paper-soft `#f7f6f1` (warm off-white)
- **Body type:** Inter via Google Fonts, weights 400-900
- **Display quote:** Charter / Iowan Old Style / Georgia (only place serifs remain — pull-quotes and verse anchors)
- Hero H1: 64px, weight 700, sentence-case, slight negative tracking
- Article prose: 17px Inter, 1.65 line-height, 720px max width

## Per-page hero images

Hero images are wired up in `build.py` (`HERO_IMAGE` dict). Examples:
- `/visit/` → `visitheader2.jpg`
- `/god/` → `godheadercollage.jpg`
- `/serve/community/` → `communityheader.jpg`
- `/staff/` → bypasses single hero; renders a 3-column staff grid with photos

The homepage is special: 5-image rotator (rotator, rotator-1, rotator-2, dsc2530, img9923) with auto-advance, plus a sage "Latest Sermon" band and a 3-up tile row (Small Groups / Children / Students) at the bottom.

## Outstanding before launch

See `../data/content-audit.md` for the full per-page audit. The high-value blockers:

1. **Elder seating decision** — wording in `/discoverfirst/` depends on whether any elders are seated by launch.
2. **Kids Academy 2026-27 dates** — verify with Lesli Pearson before going live.
3. **Children-header consolidation** — three image variants exist (`childrenheader.jpg`, `childrenheader4.jpg`, `chhdrpara.png`); pick one canonical.
4. **Date-stamped pages** (`christmas`, `griefshare`, `kidsacademy`) — need a seasonal-refresh policy or CMS rotation, not hand maintenance.
5. **Events page** — must be feed-driven on the live site; the captured static markdown is a placeholder only.

## Sermon archive backfill (Phase 4 W07 — added 2026-04-30)

The original site has ~290 sermons across 29 paginated pages going back to 2017. The rebuild now has data and rendering infrastructure for the full archive.

### Data file
- **`../data/sermon-archive.json`** is the single source of truth. Each entry has: `slug, date (YYYY-MM-DD), title, reference, speaker, series, video_url, audio_url, page`. Seeded with the 10 latest sermons captured during the original mining; pages 2-29 are filled in by running `scrape-sermons.py`.

### Workflow

**1. Backfill historical sermons** (one-time, on a Windows machine with normal internet — the cowork sandbox cannot reach `fbcnb.org` due to its egress allowlist):

```powershell
cd "C:\Users\Owner\OneDrive\Desktop\FBCNB\FBCNB.org-website\site"
python scrape-sermons.py
```

The scraper fetches pages 2-29 of `/grow/sermons/`, parses each entry (date, slug, title, scripture reference, speaker), optionally fetches each `/sermon/<slug>/` detail page to harvest video and audio URLs, and merges results into `../data/sermon-archive.json`. Polite throttling is built in (~0.6s between requests).

If a fetch fails, the script logs the failure and continues; a partial archive is fine — re-running picks up where it left off (existing slugs are skipped). Set `FETCH_DETAILS = False` near the top of the script to skip per-sermon detail fetches if you only want the listing-page metadata.

**2. Rebuild the site:**

```powershell
python build.py
```

Now produces two outputs in addition to the markdown-driven pages:
- One `sermon-{slug}.html` detail page per archive entry, using a lighter template than `sermon-praise.html` (no full scripture text, no outline — those would need a per-sermon manual pass).
- The handcrafted `sermon-praise.html` reference page is preserved (slug `praise` is in `SERMON_DETAIL_HANDCRAFTED` in `build.py`).

**3. New sermon each Sunday:**

Either re-run `scrape-sermons.py` (it picks up the new entry automatically), or hand-edit `sermon-archive.json` to append the new entry, then `python build.py`.

### Detail-page template

Generated `sermon-{slug}.html` pages include:
- Breadcrumb (All Sermons → series → title)
- Series tag chip (if a series is set)
- Title + meta line (reference, speaker, date)
- Video frame — embeds an iframe if `video_url` is set; otherwise shows a placeholder
- Audio row — appears only if `audio_url` is set
- Scripture block — header with the reference + a one-liner pointing the reader to open their Bible (passage text is not in the archive data)
- Speaker card with auto-derived initials avatar
- Share row (Facebook / X / mailto / Copy link)
- Prev/Next navigation chained through the archive in date order

For sermons that deserve the full Phase 3 W05 treatment (scripture text, sermon outline, fuller speaker bio), edit the generated file by hand — `build.py` won't clobber it as long as you add its slug to `SERMON_DETAIL_HANDCRAFTED`.

### Limits / known gaps
- Series detection currently only knows `Isaiah → Through Isaiah`. Add more mappings to `SERIES_HINTS` in `scrape-sermons.py` as needed.
- Video/audio URL detection is regex-based (looks for vimeo/youtube/.mp3 patterns). If the live site uses a player that doesn't match, the URL fields will stay null and detail pages will show "Video link not yet captured" placeholders.

### Data-driven sermons.html (Phase 4 W08 — added 2026-05-01)

`sermons.html` itself is now generated from the archive. On every `python build.py`:

- **Featured section** — uses the latest sermon (by date) from the archive.
- **Search & filter controls** — input plus three dropdowns (speaker, year, scripture book), all auto-populated from real archive data. Speaker list is sorted alphabetically; year list is reverse-chronological; book list covers every Bible book actually referenced.
- **Top series strip** — auto-aggregated by series count + latest date. Top 3 series shown.
- **Full archive list** — every sermon rendered as a `<li class="sermon-card">` with `data-q / data-speaker / data-year / data-book / data-date` attributes for client-side filtering.
- **Pagination** — 24 sermons per page, prev/next + numeric pages with collapsing ellipsis on long ranges.
- **Live counter** — "286 sermons" updates to "12 of 286 sermons" when filters narrow the result set.

All filter/search/pagination logic runs in vanilla JS embedded at the bottom of the page. No external libraries, no server, no AJAX — every card is server-rendered into the page once and JS just toggles `display`. The page weighs about 200 KB total for ~290 sermons; comfortable on mobile.

To prevent `build.py` from regenerating sermons.html, remove the `build_sermons_archive_page()` call from `main()` (or add a guard); the slug is no longer in `REDESIGNED` because regeneration is now the desired behavior.

## Phase 4 review pass (2026-04-30)

After applying the modernization, walked the styleguide and rebuilt pages against the new tokens. Findings and resolutions:

| Issue | Severity | Resolution |
|---|---|---|
| Home rotator H1 had hardcoded inline `font-weight:900; font-size:72px` — Phase 4 CSS overrides did not take effect | High (most visible element on the site) | Replaced inline styles with new classes `.rotator-eyebrow / .rotator-h1 / .rotator-sub`. CSS rules added at the end of `style.css`. H1 now renders at 56px / weight 700 / sentence-case as Phase 4 intends. |
| `build.py` `homepage_body_html()` still emitted the old inline-styled rotator H1 | Medium (would resurface on rebuild even though `index.html` is in REDESIGNED) | Updated `build.py` line ~357 to use the same new classes for parity. |
| `styleguide.html` color swatches and type scale demos still hardcode Phase 3 hex values and weight-900 displays | Low (developer reference only — no end-user impact) | Added a yellow Phase 3 banner at the top of the styleguide noting the page is out of date and pointing to README.md for the current spec. Full styleguide refresh is pending. |
| `plan-your-visit.html` info-card values use `font-weight:900` for stylistic emphasis (9:30 AM, address, phone) | None — left as-is | Phase 3 designer choice, deliberately heavier display in info cards. Not changing. |

## What this clone is

It's a faithful static **content** clone styled with a modern-minimal evolution of the FBCNB brand. It is not pixel-perfect with the live FBCNB.org (we don't replicate the Monk CMS's interactive widgets, and the Phase 4 type/spacing has intentionally diverged from the live site to feel fresher). Good enough to share with stakeholders for review of structure, copy, and image placement before final platform selection.
