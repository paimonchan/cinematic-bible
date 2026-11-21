#!/usr/bin/env python3
"""HEAD every asset URL in data/audit/asset-inventory.json and record byte sizes.

Writes back into the same file (kind / bytes / used_on / sample_page per URL) so the repo records
exactly how large a full media mirror would be. Read-only against the source CDN; nothing is saved.

    python3 tools/size_assets.py            # refresh all sizes
    python3 tools/size_assets.py --limit 50 # sample
"""
import argparse, collections, json, os, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed

HERE = os.path.dirname(os.path.abspath(__file__))
INV = os.path.join(os.path.dirname(HERE), "data", "audit", "asset-inventory.json")
UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/131.0.0.0 Safari/537.36")


def head(url, timeout=25):
    req = urllib.request.Request(url, headers={"User-Agent": UA}, method="HEAD")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return url, {"status": r.status, "bytes": int(r.headers.get("content-length") or 0),
                         "content_type": r.headers.get("content-type", ""),
                         "cors": r.headers.get("access-control-allow-origin") or ""}
    except urllib.error.HTTPError as e:
        return url, {"status": e.code, "bytes": 0, "content_type": "", "cors": ""}
    except Exception as e:  # noqa: BLE001
        return url, {"status": "ERR", "bytes": 0, "content_type": str(e)[:60], "cors": ""}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    inv = json.load(open(INV))
    files = inv["files"]
    urls = sorted(files)[: args.limit or None]
    print(f"HEAD {len(urls)} urls…", flush=True)

    with ThreadPoolExecutor(max_workers=10) as ex:
        for i, f in enumerate(as_completed([ex.submit(head, u) for u in urls]), 1):
            u, r = f.result()
            files[u].update(r)
            if i % 250 == 0:
                print(f"  {i}/{len(urls)}", flush=True)

    tot = collections.Counter()
    for u in urls:
        tot[files[u]["kind"]] += files[u].get("bytes", 0)
    inv["total_files"] = len(files)
    inv["total_bytes"] = sum(f.get("bytes", 0) for f in files.values())
    json.dump(inv, open(INV, "w"), indent=1)

    print("\nkind                files        total        avg")
    for kind, n in sorted(collections.Counter(files[u]["kind"] for u in urls).items()):
        print(f"{kind:14s} {n:9d} {tot[kind]/1e6:9.1f} MB {tot[kind]//max(n,1)//1024:8d} KB")
    print(f"{'TOTAL':14s} {len(urls):9d} {inv['total_bytes']/1e6:9.1f} MB")
    bad = [u for u in urls if files[u].get("status") != 200]
    print("non-200:", len(bad))


if __name__ == "__main__":
    main()
