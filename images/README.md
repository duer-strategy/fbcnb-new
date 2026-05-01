# Images

The 65 images on fbcnb.org live on two hosts:

1. **`fbcnb.org`** — the site logo (SVG) and a small CMS stub.
2. **`s3.amazonaws.com/media.fbcnb.org`** — the Monk CMS S3 bucket. The site serves these through the `cdn.monkplatform.com` reverse proxy.

The full URL list (with intended purpose for each) is in `../data/images-manifest.json`.

## How to populate this folder

The cloning session itself was sandboxed and could not reach `fbcnb.org` or AWS directly to pull image bytes. Run the included PowerShell script from your Windows machine where the network isn't restricted:

```powershell
cd "C:\Users\Owner\OneDrive\Desktop\FBCNB\FBCNB.org-website\images"
powershell -ExecutionPolicy Bypass -File .\download-images.ps1
```

Or, on a Mac/Linux machine, a shell equivalent:

```bash
jq -r '.images[] | "\(.url)\t\(.filename)"' ../data/images-manifest.json | \
  while IFS=$'\t' read -r url name; do
    [ -f "$name" ] && echo "skip $name" && continue
    curl -fsSL -o "$name" "$url" && echo "ok $name" || echo "fail $name"
  done
```

After running, this folder will contain all 65 image files alongside the manifest.

## Migration note

If you keep the new site on the same Monk CMS, no migration is needed — image references stay as-is. If you move to a new platform (e.g., a static site generator, WordPress, etc.), download these into the new project's media folder and update references to the new path.
