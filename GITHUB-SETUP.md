# GitHub Setup Walkthrough

This file walks through publishing the FBCNB rebuild to GitHub Pages. One-time setup. Total time: about 10 minutes.

## Prerequisites

- A GitHub account (free)
- Git installed on your Windows machine — check by running `git --version` in PowerShell. If it says "command not found," install from <https://git-scm.com/download/win>.
- Python 3 — already installed (you've been using it for build.py and scrape-sermons.py).

## TL;DR — Automated path

The whole flow is wrapped in a single PowerShell script, `push-to-github.ps1`. After step 0 below (creating the empty repo on github.com), every subsequent publish is one command:

```powershell
cd "C:\Users\Owner\OneDrive\Desktop\FBCNB\FBCNB.org-website"
.\push-to-github.ps1
```

The script runs deploy.py, initializes git if needed, configures the remote to `https://github.com/duer-strategy/fbcnb-new.git`, stages, commits, and pushes. Idempotent — safe to re-run.

For an explanatory commit message:

```powershell
.\push-to-github.ps1 -Message "Refactor sermons archive page"
```

If PowerShell blocks the script with an execution-policy error, run it like this once:

```powershell
powershell -ExecutionPolicy Bypass -File .\push-to-github.ps1
```

The full step-by-step below is for first-time-or-curious; the script does all of it.

---

## Step 0 — Create the empty repo on GitHub (one-time)

Go to <https://github.com/new>, sign in as the `duer-strategy` org/account, and create:

- **Repository name:** `fbcnb-new`
- **Visibility:** Public
- **Do not** check Add README / Add .gitignore / Choose a license — we have those locally.

Click Create.

After that, the rest is automated by `push-to-github.ps1`. Or follow the manual walkthrough below.

---

## Step 1 — Build the deploy folder

Open PowerShell at the project folder and run the deploy assembler:

```powershell
cd "C:\Users\Owner\OneDrive\Desktop\FBCNB\FBCNB.org-website\site"
python deploy.py
```

Expected output ends with `Done. docs/ total size: ~50 MB`. This creates a `docs/` folder at the project root containing every HTML page with image paths rewritten and a copy of all 63 images. This is what GitHub Pages will serve.

## Step 2 — Initialize the local git repo

```powershell
cd "C:\Users\Owner\OneDrive\Desktop\FBCNB\FBCNB.org-website"
git init -b main
git add .
git status
```

The `git status` output should list:

- `README.md`, `.gitignore`, `GITHUB-SETUP.md`
- `content/` — 32 markdown files
- `images/` — 63 image files (no `.ps1` or `.log` files; those are in `.gitignore`)
- `data/` — only the public files: `images-manifest.json`, `navigation.json`, `schema-jsonld.html`, `sermon-archive.json`, `site-info.json`, `sitemap.txt`
- `raw-html/page-metadata.json`
- `site/` — preview HTML, CSS, build scripts
- `docs/` — assembled deploy folder with images

It should **not** list:

- `data/devlin-*.md`, `data/marcy-*.md`, `data/nora-*.md`, `data/vega-*.md`, `data/phase-*.md` (internal review docs)
- `data/elder-decision-note.md`, `data/content-audit.md` (private decision notes)
- `data/contacts.csv`, `data/inventory.csv` (working CSVs)
- `session-*/`, `backups/`, `__pycache__/`

If any of those *do* appear, double-check `.gitignore` is at the project root.

## Step 3 — First commit

```powershell
git config user.email "duer47@gmail.com"
git config user.name "Deryl Duer"
git commit -m "Initial commit: FBCNB.org rebuild"
```

(The two `git config` lines are local to this repo and just identify you as the committer. If you've configured git globally before, skip them.)

## Step 4 — Create the GitHub repo

1. Go to <https://github.com/new>.
2. **Repository name:** `fbcnb-rebuild` (or whatever you prefer — the URL will be `https://<your-username>.github.io/<repo-name>/`).
3. **Description (optional):** `Static rebuild of fbcnb.org — preview for stakeholder review.`
4. **Visibility:** Public (per your earlier decision; required for free GitHub Pages).
5. **Do not** check "Add a README file," "Add .gitignore," or "Choose a license" — we already have those locally and adding them here would create a conflict.
6. Click **Create repository**.

## Step 5 — Push your local repo to GitHub

GitHub will show you the commands on the new repo's page. They look like:

```powershell
git remote add origin https://github.com/<your-username>/fbcnb-rebuild.git
git branch -M main
git push -u origin main
```

Run those in your PowerShell window. You'll be prompted to log in to GitHub the first time (modern git uses a browser-based login).

When the push finishes, refresh the GitHub repo page — you should see all your files there.

## Step 6 — Enable GitHub Pages

1. On the GitHub repo page, click **Settings** (top right of the repo nav).
2. In the left sidebar, click **Pages**.
3. Under **Build and deployment / Source**, choose **Deploy from a branch**.
4. Under **Branch**, choose `main` and folder `/docs`. Click **Save**.
5. GitHub will show a yellow building banner. Wait 1-3 minutes and refresh.
6. The banner will turn green and show: **Your site is live at `https://<your-username>.github.io/fbcnb-rebuild/`**.

That URL is what you share with Pastor Brad and leadership for stakeholder review.

## Day-to-day workflow after this is set up

Whenever you change content, images, or design:

```powershell
cd "C:\Users\Owner\OneDrive\Desktop\FBCNB\FBCNB.org-website\site"
python build.py        # regenerate HTML from markdown + sermon archive
python deploy.py       # assemble docs/ for GitHub Pages

cd ..
git add -A
git commit -m "Describe what changed"
git push
```

GitHub Pages auto-rebuilds within ~1-2 minutes of the push. The live URL stays the same.

## Common gotchas

- **404 on the live site.** Most likely the Pages source is set wrong. Double-check Settings → Pages says `main` branch + `/docs` folder.
- **Images broken.** Most likely you ran `git push` before running `python deploy.py`, so `docs/images/` is missing or out of date. Re-run deploy and push again.
- **"Refusing to update because the working tree has uncommitted changes"** when pushing. Run `git status`, commit anything outstanding, then push.
- **GitHub Pages taking a long time to update.** Pages uses a CDN; cache invalidation occasionally takes 5-10 minutes. Hard-refresh in your browser (Ctrl+Shift+R) to bypass it.
- **Repository becomes too large warning.** The repo is around 100 MB once the docs/images/ files are included. GitHub starts complaining around 1 GB; we're nowhere near that.

## Custom domain (optional, future)

When you're ready to point `fbcnb.org` (or a subdomain like `preview.fbcnb.org`) at this:

1. In the repo's Settings → Pages, under **Custom domain**, type the domain and click Save.
2. In your DNS provider's panel, add a CNAME record from your subdomain to `<your-username>.github.io`. (For an apex domain like `fbcnb.org`, GitHub provides A-record IPs in the same Pages settings page.)
3. Wait for DNS to propagate (10 minutes to a couple hours).
4. Check the **Enforce HTTPS** box once GitHub finishes provisioning the certificate.

That's outside the scope of the immediate stakeholder-review setup — flagging here so the path is documented.

## Privacy reminder

The internal planning and review docs (Devlin/Marcy/Nora reviews, brand voice, decision memos, audit notes) are in `.gitignore` and won't be uploaded to GitHub. They stay on your local machine. If you ever want to share them with a specific person, copy-paste the contents directly rather than pushing them to the repo.
