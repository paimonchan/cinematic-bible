#!/usr/bin/env python3
"""Crawl the cinematic-techniques section of melies.co into ./html snapshots.

Standard library only. Politeness: 6 workers, on-disk cache (re-runs skip existing files),
one snapshot per URL. Snapshots are gitignored — they exist so parsing can be re-run offline.

Note: read LEGAL.md first. The source site's terms restrict automated access and reuse;
this crawler exists for a private, personal reference build.
"""
import re, os, sys, json, urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, "html")
SITEMAP = os.path.join(HERE, "sitemap-en-US.xml")
BASE = "https://melies.co"
UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/131.0.0.0 Safari/537.36")


def fetch(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def sitemap_urls():
    """The site's sitemap index → the en-US urlset → every /cinematic-techniques/* loc."""
    if not os.path.exists(SITEMAP):
        index = fetch(f"{BASE}/sitemap_index.xml").decode("utf-8", "replace")
        child = re.search(r"<loc>([^<]+)</loc>", index)
        if not child:
            sys.exit("could not locate a child sitemap")
        open(SITEMAP, "wb").write(fetch(child.group(1)))
    xml = open(SITEMAP, encoding="utf-8").read()
    return sorted(set(re.findall(r"<loc>https://melies\.co(/cinematic-techniques(?:/[^<]*)?)</loc>", xml)))


def slug_of(path):
    """URL path → snapshot filename. The section root is stored as index.html, which parse.py
    treats as a (list-less) category page and filters out."""
    if path.rstrip("/") == "/cinematic-techniques":
        return "index"
    return path.rstrip("/").split("/cinematic-techniques/")[1].replace("/", "__")


def get_one(path):
    fn = os.path.join(OUT, slug_of(path) + ".html")
    if os.path.exists(fn) and os.path.getsize(fn) > 5000:
        return ("cached", path)
    try:
        data = fetch(BASE + path)
        open(fn, "wb").write(data)
        return ("ok", path, len(data))
    except Exception as e:  # noqa: BLE001
        return ("err", path, str(e))


def main():
    os.makedirs(OUT, exist_ok=True)
    urls = sitemap_urls()
    print(f"{len(urls)} urls to fetch", flush=True)
    errs = []
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = [ex.submit(get_one, u) for u in urls]
        for i, f in enumerate(as_completed(futs), 1):
            r = f.result()
            if r[0] == "err":
                errs.append(r)
            if i % 50 == 0:
                print(f"  {i}/{len(urls)}  errors={len(errs)}", flush=True)
    print(json.dumps({"errors": errs[:20], "files": len(os.listdir(OUT))}, indent=1))


if __name__ == "__main__":
    main()
