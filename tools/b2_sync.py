#!/usr/bin/env python3
"""Mirror the source CDN's media into our PRIVATE Backblaze B2 bucket (stdlib only).

The bucket stays private: nothing here is readable without a download authorization token
(see tools/b2_sign.py). Skipping already-uploaded keys makes this resumable.

    python3 tools/b2_sync.py                     # everything (1,514 files, 235 MB)
    python3 tools/b2_sync.py --kinds thumb,strip,video   # lighter subset (~60 MB)
    python3 tools/b2_sync.py --list              # just report what is already in the bucket

Env: B2_KEY_ID, B2_APPLICATION_KEY, B2_BUCKET (default cinematic-bible).
"""
import argparse, json, os, sys, threading, time, urllib.error, urllib.parse, urllib.request
from base64 import b64encode
from concurrent.futures import ThreadPoolExecutor, as_completed

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
INV = os.path.join(ROOT, "data", "audit", "asset-inventory.json")
SOURCE = "https://asset.melies.co/cinematic-techniques/"
UA = "cinematic-bible-sync/1.0 (+https://github.com/paimonchan/cinematic-bible)"
KINDS = {"thumb": "image/webp", "strip": "image/jpeg", "video": "video/mp4",
         "hero": "image/jpeg", "famous_still": "image/jpeg"}
RETRY_CODES = {429, 500, 502, 503, 504}
lock = threading.Lock()
stats = {"uploaded": 0, "skipped": 0, "failed": 0, "bytes": 0}


def authorize():
    kid, key = os.environ.get("B2_KEY_ID", ""), os.environ.get("B2_APPLICATION_KEY", "")
    if not kid or not key:
        sys.exit("B2_KEY_ID and B2_APPLICATION_KEY are required")
    req = urllib.request.Request("https://api.backblazeb2.com/b2api/v3/b2_authorize_account")
    req.add_header("Authorization", "Basic " + b64encode(f"{kid}:{key}".encode()).decode())
    d = json.loads(urllib.request.urlopen(req, timeout=60).read())
    sa = d["apiInfo"]["storageApi"]
    return {"api": sa["apiUrl"], "tok": d["authorizationToken"], "acc": d["accountId"],
            "dl": sa["downloadUrl"]}


def api_post(sess, endpoint, data, retries=5):
    url = f"{sess['api']}/b2api/v3/{endpoint}"
    for attempt in range(retries):
        req = urllib.request.Request(url, data=json.dumps(data).encode() if data is not None else None,
                                     method="POST" if data is not None else "GET")
        req.add_header("Authorization", sess["tok"])
        req.add_header("Content-Type", "application/json")
        try:
            return json.loads(urllib.request.urlopen(req, timeout=90).read() or b"{}")
        except urllib.error.HTTPError as e:
            if e.code not in RETRY_CODES or attempt == retries - 1:
                raise
            time.sleep(min(30, 2 ** attempt))
        except Exception:
            if attempt == retries - 1:
                raise
            time.sleep(min(20, 1.5 ** attempt))


def bucket_id(sess, name):
    d = api_post(sess, f"b2_list_buckets?accountId={sess['acc']}", None, retries=3)
    for b in d["buckets"]:
        if b["bucketName"] == name:
            return b["bucketId"]
    sys.exit(f"bucket {name!r} not found (create it first)")


def existing_keys(sess, bid):
    names, start = set(), None
    while True:
        q = f"b2_list_file_names?bucketId={bid}&maxFileCount=10000"
        if start:
            q += f"&startFileName={urllib.parse.quote(start)}"
        d = api_post(sess, q, None, retries=3)
        for f in d.get("files", []):
            names.add(f["fileName"])
        start = d.get("nextFileName")
        if not start:
            return names


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def upload(sess, bid, key, data, ctype):
    up = api_post(sess, "b2_get_upload_url", {"bucketId": bid}, retries=5)
    req = urllib.request.Request(up["uploadUrl"], data=data, method="POST")
    req.add_header("Authorization", up["authorizationToken"])
    req.add_header("X-Bz-File-Name", urllib.parse.quote(key))
    req.add_header("Content-Type", ctype)
    req.add_header("X-Bz-Content-Sha1", "do_not_verify")
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.loads(r.read())


def work(sess, bid, item, skip):
    url, kind = item
    key = url.replace(SOURCE, "")
    if key in skip:
        with lock:
            stats["skipped"] += 1
        return
    data = fetch(url)
    upload(sess, bid, key, data, KINDS.get(kind, "application/octet-stream"))
    with lock:
        stats["uploaded"] += 1
        stats["bytes"] += len(data)
        if stats["uploaded"] % 50 == 0:
            print(f"  {stats['uploaded']} uploaded ({stats['bytes']/1e6:.1f} MB), "
                  f"{stats['skipped']} skipped", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kinds", default="all")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--list", action="store_true", help="report bucket contents and exit")
    args = ap.parse_args()

    sess = authorize()
    name = os.environ.get("B2_BUCKET", "cinematic-bible")
    bid = bucket_id(sess, name)
    have = existing_keys(sess, bid)

    if args.list:
        print(f"{name}: {len(have)} objects")
        return

    inv = json.load(open(INV))["files"]
    kinds = set(KINDS) if args.kinds == "all" else {k.strip() for k in args.kinds.split(",")}
    items = [(u, v["kind"]) for u, v in inv.items() if v["kind"] in kinds]
    total = sum(inv[u]["bytes"] for u, _ in items)
    print(f"{len(items)} objects, {total/1e6:.1f} MB, kinds={sorted(kinds)}, "
          f"already in bucket: {len(have)}")

    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(work, sess, bid, it, have) for it in items]
        for f in as_completed(futs):
            try:
                f.result()
            except Exception as e:  # noqa: BLE001
                with lock:
                    stats["failed"] += 1
                    if stats["failed"] <= 5:
                        print("  FAIL", str(e)[:140], flush=True)
    print(json.dumps(stats, indent=1))


if __name__ == "__main__":
    main()
