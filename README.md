# Cinematic Bible

An independent, fast, static viewer for **cinematography techniques**: camera movement, framing,
camera angles, lighting, composition, lenses, colour, time & motion, in-camera effects, editing,
atmosphere, genre looks and viral look presets.

**424 techniques · 13 categories · 366 motion demos · 124 film-reference entries.**

Zero build step, zero npm dependencies, no framework. Open `index.html` (or serve the folder) and it runs.

> Content and media come from [melies.co/cinematic-techniques](https://melies.co/cinematic-techniques)
> (© YUKI CAPITAL). This viewer serves **its own copy** of those files from a private bucket, with the
> source URL kept only as a per-element fallback, so nothing is fetched from their CDN in normal use.
> Read [`LEGAL.md`](./LEGAL.md) for the terms and the trade-offs that copy implies. This project is an
> independent study, not affiliated with, endorsed by, or connected to Melies / YUKI CAPITAL.

---

## What's inside

```
index.html                  app shell (sidebar, view container, search overlay, lightbox)
assets/css/style.css        design system (~700 lines, CSS custom properties, dark theme)
assets/js/app.js            hash router + views + media resolver (no framework)
data/catalog.json           all 424 entries: title, category, definition, aliases, thumb, video
data/categories.json        13 category pages: lede, body copy, cross-links, item lists
data/techniques/*.json      424 full entries (one file per technique, fetched on demand)
data/audit/asset-inventory.json   provenance: every media URL, its size and where it is used
tools/fetch.py              polite crawler → tools/html/  (raw snapshots, gitignored)
tools/parse.py              snapshot → data/*.json  (deterministic re-parse)
tools/size_assets.py        HEAD every asset URL → data/audit/asset-inventory.json
tools/b2_sync.py            source CDN → private B2 bucket (resumable, stdlib only)
tools/b2_sign.py            mint a 7-day download token → data/b2-token.json
serve.sh                    local preview server
```

### Entry schema (per technique)

| field | meaning |
|---|---|
| `title`, `aliases` | canonical name + alternate/foreign names shown as chips |
| `definition` | one-paragraph definition (the page lede) |
| `narrative` / `how` / `when` | narrative job, mechanics/physics, when to use it |
| `vs_text`, `cousins` | "compared with similar shots" prose + sibling cards with blurbs |
| `in_film_text`, `scenes` | film references, each with film, year, note and a still |
| `prompt_intro`, `prompt_example` | prompt guidance + a copy-ready prompt |
| `prompt_video_link` | deep link that opens the prompt in Melies' generator (219 entries) |
| `mistakes`, `faq` | what usually goes wrong, and 4 Q&A per entry |
| `see_also`, `related` | category cross-links and related-technique links (4,240 internal links, all verified) |
| `assets` | `video_main`, `thumb`, `strip` (frames-over-time), `hero`, `famous[]` |
| `meta` | page title / description from the source |

---

## Run it

```bash
./serve.sh            # http://127.0.0.1:8899
```

A static server is required (the app fetches JSON); opening `index.html` via `file://` will hit CORS.

### Keyboard

| key | action |
|---|---|
| `/` | open search |
| `↑` `↓` `Enter` | move through results / go to selection |
| `←` `→` | previous / next technique in the category |
| `B` | bookmark current technique |
| `Esc` | close search or lightbox |

Bookmarks live in `localStorage`: per browser, no account, no backend.

---

## Media: four modes, served from a private bucket by default

Media is resolved through a single switch in `assets/js/app.js`:

```js
window.CB_CONFIG = {
  assetMode: 'b2',                                            // 'b2' | 'remote' | 'local' | 'none'
  tokenUrl: './data/b2-token.json',                           // signed-download token
  remoteBase: 'https://asset.melies.co/cinematic-techniques/', // fallback CDN
  localBase: './assets/media/'
};
```

- **`b2`** (default): media is served from our own **private** Backblaze B2 bucket through a
  download authorization token. Every `<img>`/`<video>` also carries the source CDN URL in
  `data-fallback`, and a capture-phase `error` listener swaps to it once, so an expired token, a
  missing object or a throttled request degrades quietly instead of leaving holes in the page.
  A missing, malformed or expired token drops the whole viewer back to `remote`.
- **`remote`**: hot-link the source CDN; nothing is served from our storage.
- **`local`**: expects files under `assets/media/<same path>` (e.g.
  `assets/media/thumb/slow-zoom-in-01-slow-zoom-in-v2-mini.webp`). Use this only for a private,
  offline copy; see `LEGAL.md` for why that copy must not be published.
- **`none`**: typographic placeholders only.

### Mirror it and sign it

```bash
python3 tools/b2_sync.py              # mirror every asset into the bucket (1,514 files, 235 MB)
python3 tools/b2_sync.py --kinds thumb,strip,video   # or just the lighter subset (~60 MB)
python3 tools/b2_sync.py --list       # what is in the bucket right now
python3 tools/b2_sign.py --days 7     # mint a download authorization -> data/b2-token.json
```

`tools/b2_sync.py` streams each asset from the source CDN straight into the private bucket and
skips keys that already exist, so it is resumable and safe to re-run. `tools/b2_sign.py` mints a
download-only token (Backblaze caps these at **7 days**) and writes `data/b2-token.json`, which the
viewer fetches at boot.

Two workflows automate this, and **GitHub stores no media either way**: the bytes move from the
source CDN into Backblaze inside the runner, never through this repository or its artifacts.

- `.github/workflows/b2-sync.yml`: `workflow_dispatch` plus a monthly cron, refreshes the mirror.
- `.github/workflows/b2-signed-urls.yml`: every **3 days** plus `workflow_dispatch`. It mints a new
  token, checks it against a real object, commits `data/b2-token.json`, and Pages deploys it. The
  commit also counts as repository activity, which is what stops GitHub from disabling the schedule
  after 60 quiet days.

Secrets: `B2_KEY_ID`, `B2_APPLICATION_KEY` (the key needs `listBuckets`, `writeFiles`, `shareFiles`),
optional `B2_BUCKET`.

Three things to know:

1. This repository is public, so `data/b2-token.json` is public too. The effect is a read-only
   window over the bucket that rotates every few days; the token cannot list, upload or delete.
2. Without a live token nothing in the bucket is reachable, and the site falls back to the source
   CDN rather than breaking.
3. Backblaze's free egress allowance is **3x the bytes stored per month** (roughly 706 MB for a
   235 MB mirror); beyond that it is $0.01/GB and requires a payment method on the account. Setting
   `assetMode: 'remote'` turns the bucket off entirely, in one line.

`data/audit/asset-inventory.json` lists every referenced file: 1,514 URLs, 235.4 MB total
(424 thumbs ≈ 5.8 MB, 250 clips ≈ 41 MB, 250 strips ≈ 12.7 MB, 424 heroes ≈ 122.6 MB,
166 film stills ≈ 53.2 MB), and all of them were verified reachable (HTTP 200) at capture time.

---

## Regenerating the data

```bash
python3 tools/fetch.py     # crawl ~440 pages → tools/html/   (respectful: 6 workers, local cache)
python3 tools/parse.py     # parse snapshots → data/*.json
python3 tools/validate.py  # integrity check: files, schema, cross-links
```

Standard library only, no pip installs. `tools/html/` and `assets/media/` are gitignored: the repo
carries structured data, not mirrored HTML or media.
