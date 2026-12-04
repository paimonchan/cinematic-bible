#!/usr/bin/env python3
"""Mirror the source CDN's media into a Cloudflare R2 bucket (no wrangler, stdlib only).

Downloads each asset once, uploads it to R2 under the same key path, and skips anything already
present (resumable). Runs equally well from a GitHub Actions runner or locally.

    python3 tools/sync_media.py                      # thumb + strip + video  (~60 MB)
    python3 tools/sync_media.py --kinds all          # everything            (~235 MB)
    python3 tools/sync_media.py --kinds thumb        # just the 424 tiles    ( ~6 MB)
    python3 tools/sync_media.py --dry-run            # print what it would do

Env: CLOUDFLARE_API_TOKEN, CLOUDFLARE_ACCOUNT_ID, R2_BUCKET (default cinematic-bible-media).
The bucket needs public access enabled if the site is to read it directly, or put a Worker in
front of it. The *private* bucket + Worker route needs no card at Backblaze either — see LEGAL.md.
"""
import argparse, hashlib, json, os, random, sys, threading, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

RETRY_CODES = {429, 500, 502, 503, 504, 520, 522}
MAX_ATTEMPTS = 6


def with_retry(fn, *a, **kw):
    """Cloudflare's object API rate-limits aggressively; back off and retry."""
    for attempt in range(MAX_ATTEMPTS):
        try:
            return fn(*a, **kw)
        except urllib.error.HTTPError as e:
            if e.code not in RETRY_CODES or attempt == MAX_ATTEMPTS - 1:
                raise
            time.sleep(min(30, 1.5 ** attempt) + random.random())
        except Exception:
            if attempt == MAX_ATTEMPTS - 1:
                raise
            time.sleep(min(20, 1.2 ** attempt) + random.random())

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
INV = os.path.join(ROOT, "data", "audit", "asset-inventory.json")
SOURCE = "https://asset.melies.co/cinematic-techniques/"
API = "https://api.cloudflare.com/client/v4"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"
KINDS = {"thumb": "image/webp", "strip": "image/jpeg", "video": "video/mp4",
         "hero": "image/jpeg", "famous_still": "image/jpeg"}

TOKEN = os.environ.get("CLOUDFLARE_API_TOKEN", "")
ACC = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "")
BUCKET = os.environ.get("R2_BUCKET", "cinematic-bible-media")

lock = threading.Lock()
stats = {"uploaded": 0, "skipped": 0, "failed": 0, "bytes": 0}


def _exists(key):
    req = urllib.request.Request(f"{API}/accounts/{ACC}/r2/buckets/{BUCKET}/objects/{key}",
                                 method="GET", headers={"Authorization": f"Bearer {TOKEN}"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status == 200
    except urllib.error.HTTPError as e:
        if e.code in RETRY_CODES:
            raise        # transient: let with_retry handle it
        return False


def r2_exists(key):
    try:
        return with_retry(_exists, key)
    except Exception:
        return False


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=90) as r:
        return r.read()


def _put(key, data, ctype):
    req = urllib.request.Request(f"{API}/accounts/{ACC}/r2/buckets/{BUCKET}/objects/{key}",
                                 method="PUT", data=data,
                                 headers={"Authorization": f"Bearer {TOKEN}", "Content-Type": ctype})
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.loads(r.read() or b"{}")


def r2_put(key, data, ctype):
    return with_retry(_put, key, data, ctype)


def work(item, dry_run=False, force=False):
    url, kind = item
    key = url.replace(SOURCE, "")
    if not force and r2_exists(key):
        with lock:
            stats["skipped"] += 1
        return
    if dry_run:
        with lock:
            stats["skipped"] += 1
        return
    data = fetch(url)
    time.sleep(0.05)          # gentle pacing keeps the object API from rate-limiting
    r2_put(key, data, KINDS.get(kind, "application/octet-stream"))
    with lock:
        stats["uploaded"] += 1
        stats["bytes"] += len(data)
        n = stats["uploaded"]
        if n % 50 == 0:
            print(f"  {n} uploaded ({stats['bytes']/1e6:.1f} MB), {stats['skipped']} skipped", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kinds", default="thumb,strip,video",
                    help="comma list of thumb,strip,video,hero,famous_still or 'all'")
    ap.add_argument("--workers", type=int, default=6,
                    help="keep this low: Cloudflare 429s the object API above ~6 concurrent writes")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true", help="re-upload even if the key exists")
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    if not TOKEN or not ACC:
        sys.exit("CLOUDFLARE_API_TOKEN and CLOUDFLARE_ACCOUNT_ID are required")

    inv = json.load(open(INV))["files"]
    kinds = set(KINDS) if args.kinds == "all" else {k.strip() for k in args.kinds.split(",")}
    bad = kinds - set(KINDS)
    if bad:
        sys.exit(f"unknown kinds: {bad}")
    items = [(u, v["kind"]) for u, v in inv.items() if v["kind"] in kinds]
    if args.limit:
        items = items[: args.limit]
    total = sum(inv[u]["bytes"] for u, _ in items)
    print(f"{len(items)} objects, {total/1e6:.1f} MB, kinds={sorted(kinds)}, workers={args.workers}"
          f"{' (dry run)' if args.dry_run else ''}")

    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(work, it, args.dry_run, args.force) for it in items]
        for f in as_completed(futs):
            try:
                f.result()
            except Exception as e:  # noqa: BLE001
                with lock:
                    stats["failed"] += 1
                    if stats["failed"] <= 5:
                        print("  FAIL", str(e)[:130], flush=True)

    print(json.dumps(stats, indent=1))
    print(f"public base: https://pub-01b2ef222a2b4c16bc5e16661c82b828.r2.dev/"
          if not args.dry_run else "dry run only")


if __name__ == "__main__":
    main()
