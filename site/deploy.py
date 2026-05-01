#!/usr/bin/env python3
"""
Assemble the production deploy folder for GitHub Pages.

Reads from:
  - site/*.html, site/style.css       (preview/source HTML and CSS)
  - images/*                          (canonical image library)

Writes to:
  - docs/*.html                       (HTML with rewritten image paths)
  - docs/style.css                    (copied verbatim)
  - docs/images/*                     (copy of the image library)
  - docs/.nojekyll                    (tells GitHub Pages "don't run Jekyll")

Run after build.py:

    python build.py
    python deploy.py

GitHub Pages then serves from main branch /docs.

Pure stdlib. No deps.
"""

from __future__ import annotations

import re
import shutil
import sys
from pathlib import Path

HERE   = Path(__file__).resolve().parent
ROOT   = HERE.parent
SITE   = ROOT / "site"
IMAGES = ROOT / "images"
DOCS   = ROOT / "docs"


def rewrite_html(text: str) -> str:
    """In deployed HTML, images live alongside (docs/images/), not at parent (../images/).
    Rewrite both src= and CSS url() forms."""
    text = re.sub(r'(["\']?)\.\./images/', r'\1images/', text)
    return text


def copy_html_files() -> int:
    """Copy site/*.html into docs/, rewriting image paths."""
    count = 0
    for src in sorted(SITE.glob("*.html")):
        dst = DOCS / src.name
        text = src.read_text(encoding="utf-8")
        new_text = rewrite_html(text)
        dst.write_text(new_text, encoding="utf-8")
        count += 1
    return count


def copy_static_assets() -> None:
    """Copy non-HTML files we want in docs/ (CSS only — JS is inline, scripts are source)."""
    for fname in ("style.css",):
        src = SITE / fname
        if src.exists():
            shutil.copy2(src, DOCS / fname)


def copy_images() -> int:
    """Copy images/* into docs/images/. Skips dotfiles, scripts, and logs."""
    target = DOCS / "images"
    target.mkdir(parents=True, exist_ok=True)

    # Wipe stale image files in docs/images/ before copying — keeps it in sync
    for old in target.iterdir():
        if old.is_file():
            old.unlink()

    skip_exts = {".ps1", ".log", ".bak", ".tmp"}
    skip_prefixes = ("download", "download-")

    count = 0
    for src in sorted(IMAGES.iterdir()):
        if not src.is_file():
            continue
        if src.suffix.lower() in skip_exts:
            continue
        if src.name.startswith(skip_prefixes) and src.suffix.lower() in {".ps1", ".log"}:
            continue
        if src.name == "README.md":
            continue
        dst = target / src.name
        shutil.copy2(src, dst)
        count += 1
    return count


def write_nojekyll() -> None:
    """GitHub Pages applies Jekyll by default. We don't want that — plain HTML only."""
    (DOCS / ".nojekyll").write_text("", encoding="utf-8")


def main() -> int:
    if not SITE.exists():
        print(f"ERROR: site/ not found at {SITE}", file=sys.stderr)
        return 1
    if not IMAGES.exists():
        print(f"ERROR: images/ not found at {IMAGES}", file=sys.stderr)
        return 1

    DOCS.mkdir(parents=True, exist_ok=True)

    # Wipe stale HTML in docs/ before regenerating
    for old in DOCS.glob("*.html"):
        old.unlink()

    print(f"Assembling docs/ at {DOCS}")
    html_count = copy_html_files()
    print(f"  {html_count} HTML pages copied with paths rewritten")

    copy_static_assets()
    print(f"  style.css copied")

    img_count = copy_images()
    print(f"  {img_count} images copied into docs/images/")

    write_nojekyll()
    print(f"  .nojekyll written (disables Jekyll on GitHub Pages)")

    total_size = sum(p.stat().st_size for p in DOCS.rglob("*") if p.is_file())
    print(f"\nDone. docs/ total size: {total_size / 1024 / 1024:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
