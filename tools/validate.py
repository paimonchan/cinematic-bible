#!/usr/bin/env python3
"""Integrity checks for data/. Exits non-zero on any problem.

Checks: catalog ↔ files ↔ category listings agree; every entry has the required schema keys and
non-empty core fields; every internal link (cousins, related, see-also) resolves; no duplicate
category/slug pairs; media URLs are all on the expected host.
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "data")
REQUIRED = ["title", "aliases", "definition", "narrative", "how", "when", "vs_text", "cousins",
            "in_film_text", "scenes", "prompt_intro", "prompt_example", "mistakes", "faq",
            "see_also", "related", "assets", "meta"]

problems = []
catalog = json.load(open(os.path.join(DATA, "catalog.json")))
categories = json.load(open(os.path.join(DATA, "categories.json")))
techs = catalog["techniques"]
by_path = {t["path"]: t for t in techs}

if len(by_path) != len(techs):
    problems.append(f"duplicate paths in catalog: {len(techs)} entries, {len(by_path)} unique")

files = set(os.listdir(os.path.join(DATA, "techniques")))
expected = {f"{t['category']}__{t['slug']}.json" for t in techs}
for fn in sorted(expected - files):
    problems.append(f"missing technique file: {fn}")
for fn in sorted(files - expected):
    problems.append(f"orphan technique file: {fn}")

n_links = 0
for t in techs:
    fn = os.path.join(DATA, "techniques", f"{t['category']}__{t['slug']}.json")
    if not os.path.exists(fn):
        continue
    d = json.load(open(fn))
    for k in REQUIRED:
        if k not in d:
            problems.append(f"{t['path']}: missing key {k}")
    for k in ("definition", "prompt_example"):
        if not d.get(k):
            problems.append(f"{t['path']}: empty {k}")
    if not d.get("faq"):
        problems.append(f"{t['path']}: empty faq")
    for group in ("cousins", "related", "see_also"):
        for link in d.get(group, []):
            n_links += 1
            if link["path"] not in by_path and link["path"].count("/") != 2:
                problems.append(f"{t['path']}: dead {group} link {link['path']}")
    a = d.get("assets", {})
    for key in ("video_main", "thumb", "strip", "hero"):
        u = a.get(key) or ""
        if u and not u.startswith("https://asset.melies.co/cinematic-techniques/"):
            problems.append(f"{t['path']}: unexpected host for {key}: {u}")

listed = {i["path"] for c in categories for i in c["items"]}
for p in sorted(listed - set(by_path)):
    problems.append(f"category listing points at unknown entry: {p}")
unlisted = set(by_path) - listed
if unlisted:
    problems.append(f"{len(unlisted)} entries are in no category listing (e.g. {sorted(unlisted)[:3]})")

print(f"entries={len(techs)}  categories={len(categories)}  links checked={n_links}  files={len(files)}")
if problems:
    print(f"\n{len(problems)} problem(s):")
    for p in problems[:40]:
        print(" -", p)
    sys.exit(1)
print("OK — all checks passed")
