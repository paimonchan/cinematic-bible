# Cinematic Bible

An independent, static viewer for cinematography techniques: camera movement, framing, camera angles,
lighting, composition, lenses, colour, time & motion, in-camera effects, editing, atmosphere and look
presets.

**424 techniques · 13 categories · 366 motion demos · 124 film references.** Frozen at capture time.

Zero build step, zero dependencies, no framework: serve the folder and it runs.

> Technique text and film stills come from [melies.co/cinematic-techniques](https://melies.co/cinematic-techniques)
> and belong to their respective owners (© YUKI CAPITAL). Independent study, not affiliated with Melies.

## Run

```bash
./serve.sh          # http://127.0.0.1:8899   (static server required: the app fetches JSON)
```

`/` search · `↑↓` + `Enter` pick · `←→` previous/next technique · `B` bookmark · `Esc` close.
Bookmarks are per browser (`localStorage`): no account, no backend.

## What's inside

```
index.html               app shell            data/catalog.json        all 424 entries
assets/css/style.css     design system        data/categories.json     the 13 category pages
assets/js/app.js         router + views       data/techniques/*.json   one file per technique
                                              data/audit/…             every media URL + its size
tools/  fetch.py  parse.py  validate.py  size_assets.py  b2_sync.py  b2_sign.py
serve.sh
```

Each entry carries its definition, how and when to use it, a comparison with similar shots, film
references with a still, a copy-ready prompt, common mistakes, FAQ and cross-links.

## Media

One switch in `assets/js/app.js` decides where media comes from:

```js
window.CB_CONFIG = {
  assetMode: 'b2',   // 'b2' (default) | 'remote' | 'local' | 'none'
  tokenUrl: './data/b2-token.json',
  remoteBase: 'https://asset.melies.co/cinematic-techniques/'
};
```

- **`b2`** (default): media is served from a **private Backblaze B2 bucket** holding a full copy of the
  source's assets (1,514 files, 235 MB), through a download token that GitHub Actions re-mints every
  3 days. Every element also carries the source URL as a one-shot fallback, so an expired token or a
  missing object degrades quietly instead of leaving holes in the page.
- **`remote`** hot-links the source CDN. **`local`** reads `assets/media/` (private copies only, never
  publish that folder). **`none`** shows typographic placeholders.

```bash
python3 tools/b2_sync.py              # mirror every asset into the bucket (resumable, stdlib only)
python3 tools/b2_sync.py --list       # what the bucket holds right now
python3 tools/b2_sign.py --days 7     # mint a download token -> data/b2-token.json (B2 caps at 7 days)
```

Two workflows do this on a schedule: `b2-sync.yml` (monthly) refreshes the mirror; `b2-signed-urls.yml`
(every 3 days) rolls the token and commits it, which also keeps the schedule alive. No media ever passes
through this repository: the bytes move from the source CDN into the bucket inside the runner. Secrets:
`B2_KEY_ID`, `B2_APPLICATION_KEY`, optional `B2_BUCKET`.

The token file is public because the repository is: it is a read-only window over the bucket, rotating
every few days, and it cannot list, upload or delete. Backblaze's free egress is 3x the stored bytes per
month (~706 MB here); `assetMode: 'remote'` turns the bucket off in one line.

## Regenerating the data

```bash
python3 tools/fetch.py     # crawl ~440 pages -> tools/html/   (gitignored)
python3 tools/parse.py     # snapshots -> data/*.json
python3 tools/validate.py  # files, schema, cross-links
```

Standard library only. `tools/html/` and `assets/media/` are gitignored: the repository carries
structured data, not mirrored HTML or media.
