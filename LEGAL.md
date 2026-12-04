# Legal position — read before publishing

The content in this repository is derived from **[melies.co/cinematic-techniques](https://melies.co/cinematic-techniques)**,
operated by **YUKI CAPITAL** (trading as Melies, Antibes, France). This file records what was checked,
what was copied, what was deliberately *not* copied, and what remains a decision for the repository owner.

**Status of this repo: private. No deployment. No media files committed.**

---

## 1. What the source's terms actually say

Quoted from <https://melies.co/terms> (captured 2026-11-21):

**§4.2 — Generated output**
> "Assets from Melies libraries may have separate licence limits. You may use them in permitted
> projects, but **may not resell or redistribute source assets alone**."

**§5 — Acceptable use** (prohibited conduct includes)
> "…**scrapes**, reverse engineers, bypasses limits, or **accesses Melies through unauthorized automation**…"

**§12 — Melies intellectual property**
> "Melies and its software, interface, branding, documentation, templates, and **original site content
> belong to YUKI CAPITAL or its licensors.** … You may not copy, sell, sublicense, or exploit Melies
> itself except where these terms or mandatory law expressly allow it."

Other checks:

| check | result |
|---|---|
| `robots.txt` | `User-agent: *` / `Allow: /` — crawling is not blocked, but this is **not** a licence to reuse or redistribute |
| `/llms.txt` | exists; a marketing/agent index. **No reuse licence** is granted for the Cinematic Bible content |
| `/license`, `/legal` | 404 — there is no separate asset licence grant |
| Library-wide licence statement | none found on the cinematic-techniques index or entry pages (footer links to Terms/Privacy only) |
| CDN headers (`asset.melies.co`) | `Cache-Control: public, max-age=31536000, immutable`; **no `Access-Control-Allow-Origin`** — plain `<img>`/`<video>` embedding works, canvas/CORS reads do not |
| Hotlink protection | none observed (all 1,514 asset URLs returned 200 to a plain HTTP client) |

**Third-party rights (separate from Melies):** the "In film" stills are frames from real films —
e.g. *Barry Lyndon* (1975), *The Conversation* (1974), *There Will Be Blood*, *Phantom Thread*.
Those frames are owned by the respective studios, not by Melies, so neither Melies nor anyone else
can grant rights to redistribute them.

---

## 2. What this repository contains

| | |
|---|---|
| ✅ **Included** | Structured text parsed from public pages: names, aliases, definitions, explanatory prose, prompt text, FAQ, film references, cross-links, and the source URLs of media. |
| ❌ **Not included** | No media binaries (no MP4/JPG/WebP). No Melies CSS, JS, fonts or brand assets. No crawled HTML snapshots (`tools/html/` is gitignored). |
| 🔗 **At runtime** | Media is hot-linked from `asset.melies.co`, i.e. served by the source's own CDN, not copied here. |

Even so, the prose and the media URLs are *derived* from a site whose terms say its original content
belongs to YUKI CAPITAL and whose automation clause forbids scraping. A private, unattributed mirror
is one thing; a **public** deployment is what creates real exposure.

---

## 3. Options

| # | Path | Redistributes their media? | Copies their prose? | Risk | Notes |
|---|---|---|---|---|---|
| 1 | **Rewrite text in our own words + own/licensed media** (public-domain film clips from Internet Archive/Prelinger, CC0 stock, or assets we generate) | no | no (rewritten) | 🟢 clean | Most work, but the only clearly publishable version. Facts/technique names are not copyrightable; their sentences are. |
| 2 | **Keep this build, hot-link media, publish publicly** | no | yes | 🟡 grey | Closest to the original with least copying; attribution + `rel="noopener"` links are present. Still uses their text and their bandwidth; can break if they block hotlinking. |
| 3 | **Private mirror with media downloaded** (`assetMode: 'local'`) | yes (privately) | yes | 🟠 private-only | Fine for personal/offline use; must never be made public or deployed. |
| 4 | **Ask permission** — `hello@melies.co` | — | — | 🟢 if granted | Cheapest de-risking step: a short email asking whether a credited, hot-linking reference viewer (or a licensed copy of the clips) is acceptable. |

Recommendation: send **4**, and in the meantime keep this repo **private** with `assetMode: 'remote'`
(option 2's mechanics, option 3's blast radius). If the answer is no, invest in path 1.

---

## 4. If you decide to publish

1. Set the repository to public and enable GitHub Pages (branch `main`, folder `/`), or deploy the
   folder anywhere static.
2. Confirm `assetMode: 'remote'` is still in `assets/js/app.js`, so no media binaries are ever committed.
3. Keep the attribution footer in `index.html` and the notice on the home view — they credit
   melies.co, state the content is © YUKI CAPITAL, and state that this is an independent study.
4. Keep `robots`/`sitemap` out of scope: this viewer should not try to outrank or replace the source.
5. Add a `LICENSE` for *this* code only (the data is not ours to license).

To take down: delete the deployment, or switch `assetMode` to `'none'`.

---

## 4b. Mirroring the media ourselves (what was checked)

The viewer can serve media from a bucket we control instead of hot-linking. Facts verified
2026-11-21/12-04:

| | |
|---|---|
| **Cloudflare R2** | Free tier: 10 GB-month storage, 1M Class A + 10M Class B ops/month, **egress free**. No card required. Public access can be enabled (verified: bucket created, `PUT` object, public `r2.dev` URL returns 200). |
| **R2 `r2.dev` caveat** | Cloudflare's docs call the managed `r2.dev` subdomain *"intended for non-production traffic"* — no WAF, cache or bot management. Use a custom domain for anything real. |
| **Cloudflare own terms** | SSA §2.7 forbids storing *"content that infringe[s] on any person's intellectual property rights"*, and §2.5.4 makes you warrant the same. Termination clause: they may *"Suspend"* or *"terminate your user account upon receiving any number of DMCA notifications"*. **Blast radius: this CF account also holds `paimonku-prod` / `paimonku-local`.** (`paimonchan.com` is NOT on Cloudflare DNS — it is on jagoanweb/beonintermedia nameservers — so the domain is unaffected.) |
| **Backblaze B2** | 10 GB free with **no card**, but a **public** bucket requires email verification *and* payment history or a one-time fee — Backblaze's own UI: *"To create this public bucket, a one-time fee or a payment history is required."* Private bucket + a proxy Worker is the card-free route. |
| **GitHub** | Storing or proxying the media here hits the same account that hosts every other repo, so the mirror is deliberately kept in the bucket and **not** in this repository. Actions only streams bytes through the runner. |

Default mirror scope is **`thumb,strip,video` (~60 MB)** — the source's own production assets — and
deliberately **excludes** the 424 hero images and the 166 "In film" stills (those are frames from
third-party films, i.e. the highest-risk and largest part of the 235 MB inventory).

## 5. Provenance

Captured 2026-11-21 by `tools/fetch.py` (440 pages) and parsed by `tools/parse.py`.
Media inventory with sizes: `data/audit/asset-inventory.json` (1,514 files, 235.4 MB, all HTTP 200 at
capture time). Nothing in this repo was obtained through an authenticated area of the source site;
everything is from publicly served pages.
