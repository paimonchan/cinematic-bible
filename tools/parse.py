#!/usr/bin/env python3
"""Parse ./html snapshots into ./data JSON (catalog, categories, per-technique, asset inventory).

Standard library only. Idempotent: delete ./data and re-run to rebuild from snapshots.

Markup conventions handled (Vue SSR output of the source site):
  <section id="narrative|how|when|vs|examples-film|prompt|mistakes|faq">    prose blocks
  <a class="cine-link" href="/cinematic-techniques/cat/slug">Label</a>       inline cross-links
  <cite class="cine-film">Film</cite>                                       film names in prose
  <pre class="cinematic-prompt__body">…</pre>                               copy-ready prompt
  <video src="…/mini/*.mp4">, <img src="…/thumb|strips|still/…">            media
"""
import re, os, json, html as htmllib

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "html")
OUT = os.path.join(os.path.dirname(HERE), "data")
CATEGORY_SLUGS = None  # discovered from snapshots

SVG = re.compile(r"<svg.*?</svg>", re.S)
SCRIPT = re.compile(r"<script.*?</script>", re.S)
STYLE = re.compile(r"<style.*?</style>", re.S)
COMMENT = re.compile(r"<!--.*?-->", re.S)
LINK = re.compile(r'<a\b[^>]*class="cine-link"[^>]*href="([^"]+)"[^>]*>(.*?)</a>', re.S)
MEDIA = "https://asset.melies.co/cinematic-techniques/"


def clean_text(s):
    s = re.sub(r"<[^>]+>", " ", s)
    s = htmllib.unescape(s).replace("\u200b", "")
    return re.sub(r"\s+", " ", s).strip()


def inline(md):
    """Inline fragment → plain text with markdown-lite: [Label](/path) links, *Film* emphasis."""
    md = LINK.sub(lambda m: f"[{clean_text(m.group(2))}]({m.group(1)})", md)
    md = re.sub(r"<cite[^>]*>(.*?)</cite>", lambda m: f"*{clean_text(m.group(1))}*", md, flags=re.S)
    return clean_text(md)


def body_of(html_text):
    m = re.search(r"<body[^>]*>(.*)</body>", html_text, re.S)
    b = m.group(1) if m else html_text
    for rx in (SCRIPT, STYLE, SVG, COMMENT):
        b = rx.sub("", b)
    return b


def section(b, sid):
    """Inner HTML of <section id=sid>, matched by nesting depth."""
    m = re.search(r'<section id="%s"[^>]*>' % re.escape(sid), b)
    if not m:
        return None
    i = pos = m.end()
    depth = 1
    while depth:
        n = re.search(r"</?section\b", b[pos:])
        if not n:
            return b[i:]
        depth += -1 if b[pos + n.start():pos + n.start() + 2] == "</" else 1
        pos += n.end()
    return b[i:pos - len("</section")]


def paras(sec):
    if not sec:
        return []
    return [t for t in (inline(m.group(1)) for m in re.finditer(r"<p[^>]*>(.*?)</p>", sec, re.S)) if t]


def parse_technique(fn):
    h = open(os.path.join(SRC, fn), encoding="utf-8").read()
    b = body_of(h)
    cat, slug = fn[:-5].split("__")
    d = {"category": cat, "slug": slug, "path": f"/cinematic-techniques/{cat}/{slug}"}

    m = re.search(r"<h1[^>]*>(.*?)</h1>", b, re.S)
    d["title"] = clean_text(m.group(1)) if m else slug
    m = re.search(r'<p class="cinematic-sheet__also"[^>]*>(.*?)</p>', b, re.S)
    d["aliases"] = [clean_text(x) for x in re.findall(r'<span class="cinematic-tag"[^>]*>(.*?)</span>', m.group(1), re.S)] if m else []
    m = re.search(r'<p id="definition"[^>]*>(.*?)</p>', b, re.S)
    d["definition"] = inline(m.group(1)) if m else ""

    d["narrative"] = paras(section(b, "narrative"))
    d["how"] = paras(section(b, "how"))
    d["when"] = paras(section(b, "when"))
    d["vs_text"] = paras(section(b, "vs"))
    d["mistakes"] = paras(section(b, "mistakes"))
    d["prompt_intro"] = paras(section(b, "prompt"))

    vs = section(b, "vs") or ""
    d["cousins"] = [{"path": p, "title": clean_text(t), "blurb": clean_text(bl)}
                    for p, t, bl in re.findall(
                        r'<a href="(/cinematic-techniques/[^"]+)" class="cinematic-sheet__cousin".*?'
                        r"<strong[^>]*>(.*?)</strong>\s*<span[^>]*>(.*?)</span>", vs, re.S)]

    m = re.search(r'<pre class="cinematic-prompt__body"[^>]*>(.*?)</pre>', b, re.S)
    d["prompt_example"] = clean_text(m.group(1)) if m else ""
    m = re.search(r'<a href="(/ai-video-generator\?prompt=[^"]*)" class="cinematic-prompt__use"', b)
    d["prompt_video_link"] = htmllib.unescape(m.group(1)) if m else ""
    m = re.search(r'<a href="(/ai-image-generator\?prompt=[^"]*)"[^>]*class="cinematic-prompt__use"', b)
    d["prompt_image_link"] = htmllib.unescape(m.group(1)) if m else ""

    film = section(b, "examples-film") or ""
    d["in_film_text"] = paras(film)
    scenes = []
    for m in re.finditer(r'<div class="cinematic-sheet__scene"[^>]*>(.*?)</div>\s*</li>', film, re.S):
        blk = m.group(1)
        img = re.search(r'<img src="([^"]+)"', blk)
        cite = re.search(r"<cite[^>]*>(.*?)</cite>", blk, re.S)
        year = re.search(r"<span[^>]*>(1[89]\d\d|20\d\d)</span>", blk)
        note = re.search(r"</strong>\s*<span[^>]*>(.*?)</span>", blk, re.S)
        scenes.append({"film": clean_text(cite.group(1)) if cite else "",
                       "year": year.group(1) if year else "",
                       "note": clean_text(note.group(1)) if note else "",
                       "image": img.group(1) if img else ""})
    d["scenes"] = scenes

    d["faq"] = [{"q": clean_text(q), "a": inline(a)} for q, a in re.findall(
        r'<div class="cinematic-sheet__qa"[^>]*>\s*<h3[^>]*>(.*?)</h3>\s*<p[^>]*>(.*?)</p>', b, re.S)]

    m = re.search(r'<nav class="cinematic-sheet__see-also".*?</nav>', b, re.S)
    d["see_also"] = [{"path": p, "title": clean_text(t)} for p, t in
                     re.findall(r'<a href="(/cinematic-techniques/[^"]+)"[^>]*>(.*?)</a>', m.group(0), re.S)] if m else []
    m = re.search(r'<nav class="cinematic-sheet__related".*?</nav>', b, re.S)
    d["related"] = [{"path": p, "title": clean_text(t)} for p, t in
                    re.findall(r'<a href="(/cinematic-techniques/[^"]+)"[^>]*>.*?<span[^>]*>(.*?)</span>\s*</span>\s*</a>',
                               m.group(0), re.S)] if m else []

    vids = re.findall(r'<video[^>]*src="(%s[^"]+)"' % MEDIA, b)
    imgs = re.findall(r'<img[^>]*src="(%s[^"]+)"' % MEDIA, b)
    hero = re.search(r'<meta property="og:image" content="([^"]+)"', h)
    strip = re.search(r'<figure class="cinematic-sheet__strip"[^>]*>\s*<img src="([^"]+)"', b)
    title_m = re.search(r"<title>(.*?)</title>", h, re.S)
    desc_m = re.search(r'<meta name="description" content="([^"]*)"', h)
    og_m = re.search(r'<meta property="og:title" content="([^"]*)"', h)
    d["assets"] = {"video_main": vids[0] if vids else "",
                   "thumb": next((i for i in imgs if "/thumb/" in i), ""),
                   "strip": strip.group(1) if strip else "",
                   "hero": hero.group(1) if hero else "",
                   "famous": [s["image"] for s in scenes if s["image"]],
                   "all_videos": sorted(set(vids))}
    d["meta"] = {"title": clean_text(title_m.group(1)) if title_m else "",
                 "description": htmllib.unescape(desc_m.group(1)) if desc_m else "",
                 "og_title": htmllib.unescape(og_m.group(1)) if og_m else ""}
    return d


def parse_category(fn):
    h = open(os.path.join(SRC, fn), encoding="utf-8").read()
    b = body_of(h)
    slug = fn[:-5]
    m = re.search(r"<h1[^>]*>(.*?)</h1>", b, re.S)
    t = re.search(r"<title>(.*?)</title>", h, re.S)
    lede = re.search(r'<p class="cinematic-intro__lede"[^>]*>(.*?)</p>', b, re.S)
    body = re.search(r'<p class="cinematic-intro__body"[^>]*>(.*?)</p>', b, re.S)
    also = re.search(r'<p class="cinematic-intro__also"[^>]*>(.*?)</p>', b, re.S)
    return {
        "slug": slug,
        "path": f"/cinematic-techniques/{slug}",
        "title": clean_text(m.group(1)) if m else slug,
        "lede": inline(lede.group(1)) if lede else "",
        "body": inline(body.group(1)) if body else "",
        "see_also": [{"path": p, "title": clean_text(x)} for p, x in
                     re.findall(r'<a href="(/cinematic-techniques/[^"]+)"[^>]*>(.*?)</a>', also.group(1), re.S)] if also else [],
        "items": [{"path": p, "title": clean_text(x)} for p, x in re.findall(
            r'<a href="(/cinematic-techniques/[^"]+)" class="cinematic-tile".*?'
            r'<span class="cinematic-tile__caption"[^>]*>\s*<span[^>]*>(.*?)</span>', b, re.S)],
        "meta": {"title": t.group(1) if t else ""},
    }


def main():
    os.makedirs(os.path.join(OUT, "techniques"), exist_ok=True)
    files = sorted(os.listdir(SRC))
    techs = [parse_technique(f) for f in files if "__" in f]
    # index.html is the section landing page (its 424 tiles duplicate the catalog), not a category
    cats = [parse_category(f) for f in files if "__" not in f and f != "index.html"]

    for t in techs:
        json.dump(t, open(os.path.join(OUT, "techniques", f"{t['category']}__{t['slug']}.json"), "w"),
                  indent=1, ensure_ascii=False)

    json.dump({"categories": [c for c in cats if c["items"]], "techniques": [
        {"path": t["path"], "title": t["title"], "category": t["category"], "slug": t["slug"],
         "definition": t["definition"], "aliases": t["aliases"],
         "thumb": t["assets"]["thumb"], "video": t["assets"]["video_main"]} for t in techs]},
        open(os.path.join(OUT, "catalog.json"), "w"), indent=1, ensure_ascii=False)

    keep = [c for c in cats if c["items"]]
    keep.sort(key=lambda c: -len(c["items"]))
    json.dump([{**c, "count": len(c["items"])} for c in keep],
              open(os.path.join(OUT, "categories.json"), "w"), indent=1, ensure_ascii=False)

    assets = {}
    for t in techs:
        a = t["assets"]
        for url, kind in [(a["video_main"], "video"), (a["thumb"], "thumb"), (a["strip"], "strip"), (a["hero"], "hero")]:
            if url:
                assets.setdefault(url, {"kind": kind, "used_on": []})["used_on"].append(t["path"])
        for url in a["famous"]:
            assets.setdefault(url, {"kind": "famous_still", "used_on": []})["used_on"].append(t["path"])
        for url in a["all_videos"]:
            assets.setdefault(url, {"kind": "video", "used_on": []})["used_on"].append(t["path"])

    inv_path = os.path.join(OUT, "audit", "asset-inventory.json")
    os.makedirs(os.path.dirname(inv_path), exist_ok=True)
    # keep byte sizes measured by tools/size_assets.py when re-parsing
    old = {}
    if os.path.exists(inv_path):
        try:
            prev = json.load(open(inv_path))
            key = "files" if "files" in prev else None
            old = prev.get("files", {}) if key else prev
        except Exception:
            old = {}
    files = {}
    for u, v in sorted(assets.items()):
        hist = old.get(u, {})
        files[u] = {"kind": v["kind"], "bytes": hist.get("bytes", 0),
                    "used_on": len(v["used_on"]), "sample_page": v["used_on"][0]}
    json.dump({"generated_from": "https://melies.co/cinematic-techniques",
               "total_files": len(files),
               "total_bytes": sum(f["bytes"] for f in files.values()),
               "files": files}, open(inv_path, "w"), indent=1)

    print(f"techniques={len(techs)} categories={len(keep)} asset_urls={len(assets)}")


if __name__ == "__main__":
    main()
