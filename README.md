# Cinematic Bible

An independent, fast, static viewer for **cinematography techniques** — camera movement, framing,
camera angles, lighting, composition, lenses, colour, time & motion, in-camera effects, editing,
atmosphere, genre looks and viral look presets.

**424 techniques · 13 categories · 366 motion demos · 124 film-reference entries.**

Zero build step, zero npm dependencies, no framework. Open `index.html` (or serve the folder) and it runs.

> Content and media are sourced from [melies.co/cinematic-techniques](https://melies.co/cinematic-techniques)
> (© YUKI CAPITAL) and are **hot-linked, not redistributed**. Read [`LEGAL.md`](./LEGAL.md) before making
> this repository public or deploying it. This project is an independent study; it is not affiliated
> with, endorsed by, or connected to Melies / YUKI CAPITAL.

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
tools/size_assets.py        HEAD every asset URL → sizes in data/audit/asset-inventory.json
tools/sync_media.py         mirror source media → our own R2 bucket (resumable, no deps)
tools/deploy_pages.py       Cloudflare Pages direct upload (stdlib, no wrangler)
tools/validate.py           integrity check (files, schema, cross-links)
.github/workflows/sync-media.yml   scheduled mirror sync (GitHub stores nothing)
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

Bookmarks live in `localStorage` — per browser, no account, no backend.

---

## Media: three modes

Media is resolved through a single switch in `assets/js/app.js`:

```js
window.CB_CONFIG = {
  assetMode: 'mirror',                                                 // 'mirror' | 'remote' | 'local' | 'none'
  remoteBase: 'https://asset.melies.co/cinematic-techniques/',          // source CDN (= fallback)
  mirrorBase: 'https://pub-…r2.dev/',                                  // our own mirror
  localBase: './assets/media/'
};
```

- **`mirror`** (default) — media is served from our own R2 bucket. Every `<img>`/`<video>` also
  carries `data-fallback="<source url>"`, and a capture-phase `error` listener swaps in the source
  CDN URL once if a mirrored object is missing. A half-finished or later-emptied mirror therefore
  degrades quietly instead of leaving holes in the page.
- **`remote`** — hot-link the source CDN directly; nothing is mirrored.
- **`local`** — expect files under `assets/media/<same path>` (private/offline copy only).
- **`none`** — typographic placeholders only.

### Mirroring (GitHub Actions → R2)

```bash
CLOUDFLARE_API_TOKEN=… CLOUDFLARE_ACCOUNT_ID=… python3 tools/sync_media.py            # ~60 MB default
CLOUDFLARE_API_TOKEN=… CLOUDFLARE_ACCOUNT_ID=… python3 tools/sync_media.py --kinds all  # ~235 MB
```

`tools/sync_media.py` streams each asset from the source CDN straight into the bucket, skipping keys
that already exist (resumable) and backing off on Cloudflare 429s. The same script runs in
`.github/workflows/sync-media.yml` (`workflow_dispatch` + monthly cron), so the mirror can be
refreshed without touching this repo: **GitHub only streams the bytes through the runner — no media is
ever stored in the repository or in Actions artifacts.** Secrets: `CLOUDFLARE_API_TOKEN`,
`CLOUDFLARE_ACCOUNT_ID`, optional `R2_BUCKET`.

`data/audit/asset-inventory.json` lists every referenced file — 1,514 URLs, 235.4 MB total
(424 thumbs ≈ 5.8 MB, 250 clips ≈ 41 MB, 250 strips ≈ 12.7 MB, 424 heroes ≈ 122.6 MB,
166 film stills ≈ 53.2 MB) — and all of them were verified reachable (HTTP 200) at capture time.

---

## Regenerating the data

```bash
python3 tools/fetch.py        # crawl ~440 pages → tools/html/   (respectful: 6 workers, local cache)
python3 tools/parse.py        # parse snapshots → data/*.json
python3 tools/size_assets.py  # refresh byte sizes for every asset URL
python3 tools/sync_media.py   # mirror media → R2 (see above)
python3 tools/validate.py     # integrity check: files, schema, cross-links
```

Standard library only — no pip installs. `tools/html/` and `assets/media/` are gitignored: the repo
carries structured data, not mirrored HTML or media.
