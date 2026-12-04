# Legal position: read before publishing

The content in this repository is derived from **[melies.co/cinematic-techniques](https://melies.co/cinematic-techniques)**,
operated by **YUKI CAPITAL** (trading as Melies, Antibes, France). This file records what was checked,
what was copied, what was deliberately *not* copied, and what remains a decision for the repository owner.

**Status of this repo: private. No deployment. No media files committed.**

---

## 1. What the source's terms actually say

Quoted from <https://melies.co/terms> (captured 2026-11-21):

**§4.2 Generated output**
> "Assets from Melies libraries may have separate licence limits. You may use them in permitted
> projects, but **may not resell or redistribute source assets alone**."

**§5 Acceptable use** (prohibited conduct includes)
> "…**scrapes**, reverse engineers, bypasses limits, or **accesses Melies through unauthorized automation**…"

**§12 Melies intellectual property**
> "Melies and its software, interface, branding, documentation, templates, and **original site content
> belong to YUKI CAPITAL or its licensors.** … You may not copy, sell, sublicense, or exploit Melies
> itself except where these terms or mandatory law expressly allow it."

Other checks:

| check | result |
|---|---|
| `robots.txt` | `User-agent: *` / `Allow: /`: crawling is not blocked, but this is **not** a licence to reuse or redistribute |
| `/llms.txt` | exists; a marketing/agent index. **No reuse licence** is granted for the Cinematic Bible content |
| `/license`, `/legal` | 404: there is no separate asset licence grant |
| Library-wide licence statement | none found on the cinematic-techniques index or entry pages (footer links to Terms/Privacy only) |
| CDN headers (`asset.melies.co`) | `Cache-Control: public, max-age=31536000, immutable`; **no `Access-Control-Allow-Origin`**, plain `<img>`/`<video>` embedding works, canvas/CORS reads do not |
| Hotlink protection | none observed (all 1,514 asset URLs returned 200 to a plain HTTP client) |

**Third-party rights (separate from Melies):** the "In film" stills are frames from real films:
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
| 4 | **Ask permission**: `hello@melies.co` | n/a | n/a | 🟢 if granted | Cheapest de-risking step: a short email asking whether a credited, hot-linking reference viewer (or a licensed copy of the clips) is acceptable. |

Recommendation: send **4**, and in the meantime keep this repo **private** with `assetMode: 'remote'`
(option 2's mechanics, option 3's blast radius). If the answer is no, invest in path 1.

---

## 4. If you decide to publish

1. Set the repository to public and enable GitHub Pages (branch `main`, folder `/`), or deploy the
   folder anywhere static.
2. Confirm `assetMode: 'remote'` is still in `assets/js/app.js`, so no media binaries are ever committed.
3. Keep the attribution footer in `index.html` and the notice on the home view: they credit
   melies.co, state the content is © YUKI CAPITAL, and state that this is an independent study.
4. Keep `robots`/`sitemap` out of scope: this viewer should not try to outrank or replace the source.
5. Add a `LICENSE` for *this* code only (the data is not ours to license).

To take down: delete the deployment, or switch `assetMode` to `'none'`.

---

## 4b. Mirroring the media ourselves (what was checked)## 4b. Serving the media from our own storage: evaluated, not used

Everything below was checked hands-on (2026-11-21 / 12-04) while weighing whether to stop
hot-linking. The route was built, tested end to end, then **rolled back**: no copy of any of this
media is hosted anywhere except the source CDN. The findings are kept because they settle the
question if it ever comes up again.

| | |
|---|---|
| **Cloudflare R2** | Free tier: 10 GB-month storage, 1M Class A + 10M Class B ops/month, **egress free**, no card. Public access works out of the box (bucket + object + public URL verified; 75/75 sampled objects byte-identical to the source). |
| **R2 `r2.dev` caveat** | Cloudflare's docs call the managed `r2.dev` subdomain *"intended for non-production traffic"*: no WAF, no cache, no bot management, and it throttles bursts (transient 403s showed up during testing). A custom domain is required for anything real. |
| **Cloudflare's own terms** | SSA §2.7 forbids storing *"content that infringe[s] on any person's intellectual property rights"*, §2.5.4 makes you warrant the same, and they may *"terminate your user account upon receiving any number of DMCA notifications"*. **Blast radius: that account also holds `paimonku-prod` / `paimonku-local`.** (`paimonchan.com` is not on Cloudflare DNS: it sits on jagoanweb/beonintermedia nameservers, so the domain is unaffected.) |
| **Backblaze B2** | 10 GB free with **no card**, but a **public** bucket needs email verification *and* payment history or a one-time fee: *"To create this public bucket, a one-time fee or a payment history is required."* |
| **B2 private + rotating URLs** | Card-free on paper: private bucket (`b2_get_download_authorization`) with URLs refreshed by cron. Two hard limits make it fragile here: tokens last at most **7 days** (604800 s), and GitHub **disables scheduled workflows after 60 days of repo inactivity**. On top of that, free egress is only **3x stored bytes/month** (~178 MB for a 60 MB mirror) and the overage needs a payment method. |
| **GitHub** | Storing or proxying the media here would hit the same account that hosts every other repo, so media is deliberately kept out of this repository entirely. |

If it is ever revisited, the scope worth mirroring is **`thumb,strip,video` (~60 MB)**: the source's
own production assets, and deliberately **not** the 424 hero images or the 166 "In film" stills
(frames from third-party films, i.e. the highest-risk and largest part of the 235 MB inventory).

## 5. Provenance

Captured 2026-11-21 by `tools/fetch.py` (440 pages) and parsed by `tools/parse.py`.
Media inventory with sizes: `data/audit/asset-inventory.json` (1,514 files, 235.4 MB, all HTTP 200 at
capture time). Nothing in this repo was obtained through an authenticated area of the source site;
everything is from publicly served pages.
