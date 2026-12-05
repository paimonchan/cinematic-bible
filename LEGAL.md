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
| ❌ **Not included** | No media binaries in this repository (no MP4/JPG/WebP). No Melies CSS, JS, fonts or brand assets. No crawled HTML snapshots (`tools/html/` is gitignored). |
| 🔗 **At runtime** | Media is served from **our own private B2 bucket**: a full copy of the source's assets (1,514 files, 235.4 MB), reached through a rotating download token. The original CDN URL is still carried per element, but only as a fallback. |

That copy does not live in this repository. It sits in a private bucket on the owner's account, which is
what lets the viewer run without touching the source's CDN.

Even so, the prose and the media URLs are *derived* from a site whose terms say its original content
belongs to YUKI CAPITAL and whose automation clause forbids scraping. A private, unattributed mirror
is one thing; a **public** deployment is what creates real exposure.

---

## 3. Options

| # | Path | Redistributes their media? | Copies their prose? | Risk | Notes |
|---|---|---|---|---|---|
| 1 | **Rewrite text in our own words + own/licensed media** (public-domain film clips from Internet Archive/Prelinger, CC0 stock, or assets we generate) | no | no (rewritten) | 🟢 clean | Most work, but the only clearly publishable version. Facts/technique names are not copyrightable; their sentences are. |
| 2 | **Keep this build, hot-link media, publish publicly** | no | yes | 🟡 grey | Closest to the original with least copying; attribution + `rel="noopener"` links are present. Still uses their text and their bandwidth; can break if they block hotlinking. |
| 2b | **Serve a copy from our own private bucket** (what this build does now: 1,514 assets mirrored, token-gated, `assetMode: 'b2'`) | yes, a second copy, kept private and token-gated | yes | 🟠 grey | Removes the dependence on their bandwidth and hotlink policy, at the cost of holding a copy of their media, including the 166 third-party film stills that are the riskiest part of it. |
| 3 | **Private mirror with media downloaded** (`assetMode: 'local'`) | yes (privately) | yes | 🟠 private-only | Fine for personal/offline use; must never be made public or deployed. |
| 4 | **Ask permission**: `hello@melies.co` | n/a | n/a | 🟢 if granted | Cheapest de-risking step: a short email asking whether a credited, hot-linking reference viewer (or a licensed copy of the clips) is acceptable. |

Recommendation: send **4**. Until there is an answer, the deployed mirror stays token-gated and
switchable in one line (`assetMode: 'remote'` returns the site to plain hot-linking). If the answer
is no, invest in path 1.

---

## 4. If you decide to publish

1. Set the repository to public and enable GitHub Pages (branch `main`, folder `/`), or deploy the
   folder anywhere static.
2. Confirm the repository still holds **no** media binaries: the media lives in the private bucket
   (`assetMode: 'b2'`), so nothing binary is ever committed here.
3. Keep the attribution footer in `index.html` and the notice on the home view: they credit
   melies.co, state the content is © YUKI CAPITAL, and state that this is an independent study.
4. Keep `robots`/`sitemap` out of scope: this viewer should not try to outrank or replace the source.
5. Add a `LICENSE` for *this* code only (the data is not ours to license).

To take down: delete the deployment, switch `assetMode` to `'none'`, or empty and delete the bucket.

---

## 4b. Serving the media from our own private bucket

The viewer serves media from a **private** Backblaze B2 bucket (`cinematic-bible`) through a
download authorization token that GitHub Actions re-mints every 3 days. Findings from building and
testing this (2026-11-21 / 12-04), kept here because they are the reason for every choice made:

| | |
|---|---|
| **Bucket is private** | Nothing in it is reachable without a token: a request without one gets HTTP 401. A public bucket was not an option: Backblaze's own dialog says *"To create this public bucket, a one-time fee or a payment history is required."* |
| **Token scope** | `b2_get_download_authorization` grants **downloads only** (it cannot list, upload or delete), lives at most **7 days** (604800 s), and is minted with the `shareFiles` capability. Ours is refreshed every 3 days. |
| **The token is public** | This repository is public, so `data/b2-token.json` is readable by anyone: in effect a read-only window over the bucket, rotated every few days. Accepted knowingly; it cannot exfiltrate anything beyond the media itself, and it cannot write. |
| **Egress budget** | Backblaze's free allowance is **3x the bytes stored per month** (~706 MB for the 235 MB mirror), then $0.01/GB, which needs a payment method. Flipping `assetMode` to `'remote'` turns the bucket off in one line. |
| **Key hygiene** | A B2 key holding `writeKeys` can mint a key with capabilities it does not itself have (verified: a key limited to `writeKeys`+`readFiles` produced a key with `deleteBuckets`+`writeFiles`). `writeKeys` is therefore equivalent to a master key. Use bucket-scoped keys for routine work. |
| **What is mirrored** | Everything: 1,514 files / 235.4 MB (thumb, strip, video, hero, plus the 166 "In film" stills). The stills are frames from third-party films and are stored knowingly, on the owner's call: hot-linking only points at them, storing makes a second copy on our account, so this is the one part of the mirror that adds rights exposure rather than reducing it. Sampling showed the 424 `hero` images are the source's own cinematic artwork, not film frames. |
| **Cloudflare R2** | Also evaluated: unlimited free egress and no card, but the account is shared with `paimonku-prod`/`paimonku-local`, and Cloudflare's SSA lets them *"terminate your user account upon receiving any number of DMCA notifications"*. Rejected to keep this content off an account that holds live projects. |
| **GitHub** | No media is stored or proxied here. Actions only streams bytes from the source CDN into Backblaze inside the runner. |

## 5. Provenance

Captured 2026-11-21 by `tools/fetch.py` (440 pages) and parsed by `tools/parse.py`.
Media inventory with sizes: `data/audit/asset-inventory.json` (1,514 files, 235.4 MB, all HTTP 200 at
capture time). Nothing in this repo was obtained through an authenticated area of the source site;
everything is from publicly served pages.
