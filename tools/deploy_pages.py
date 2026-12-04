#!/usr/bin/env python3
"""Deploy the static site to Cloudflare Pages — direct upload, no wrangler, stdlib only.

Implements the same protocol wrangler uses (workers-sdk packages/wrangler/src/pages/upload.ts):
  1. sha256-hash every file (hash = asset key)
  2. GET  /accounts/{acc}/pages/projects/{proj}/upload-token     → short-lived JWT
  3. POST /pages/assets/check-missing  {hashes:[…]}              → which blobs are new
  4. POST /pages/assets/upload  [{key, value(b64), metadata, base64:true}]   (batched, JWT)
  5. POST /accounts/{acc}/pages/projects/{proj}/deployments  {manifest:{path:hash}}  → live URL

Sending files as multipart parts to the deployments endpoint does NOT work: the API accepts the
request, reports the deploy stage as success, and stores nothing. Blobs must be pushed to
/pages/assets/upload first; the deployment manifest only references their hashes.

Only site files are published: index.html, .nojekyll, LEGAL.md, assets/**, data/catalog.json,
data/categories.json, data/techniques/**. tools/, preview/ and the audit data stay out.

Usage:  python3 tools/deploy_pages.py [project] [--branch main]
Env:    CLOUDFLARE_API_TOKEN (Pages:Write), CLOUDFLARE_ACCOUNT_ID
Remove a deployment: DELETE /accounts/{acc}/pages/projects/{proj}
"""
import base64, hashlib, json, mimetypes, os, sys, time, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
API = "https://api.cloudflare.com/client/v4"
INCLUDE_DIRS = ("assets",)
INCLUDE_FILES = ("index.html", ".nojekyll", "LEGAL.md")
INCLUDE_DATA = ("catalog.json", "categories.json")
BATCH_MAX_FILES = 40
BATCH_MAX_BYTES = 12 * 1024 * 1024

TOKEN = os.environ.get("CLOUDFLARE_API_TOKEN", "")
ACC = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "")


def api(method, path, body=None, ctype="application/json", token=None, retries=3):
    last = None
    for attempt in range(retries):
        req = urllib.request.Request(
            API + path, method=method,
            data=body if (body is None or isinstance(body, bytes)) else json.dumps(body).encode(),
            headers={"Authorization": f"Bearer {token or TOKEN}", "Content-Type": ctype})
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                return json.loads(r.read() or b"{}")
        except urllib.error.HTTPError as e:
            payload = e.read() or b"{}"
            try:
                out = json.loads(payload)
            except Exception:
                out = {"raw": payload[:300].decode("utf-8", "replace")}
            out["_http"] = e.code
            if e.code in (429, 500, 502, 503, 504):
                last = out
                time.sleep(2 ** attempt)
                continue
            return out
        except Exception as e:  # noqa: BLE001
            last = {"_err": str(e)[:200]}
            time.sleep(2 ** attempt)
    return last or {}


def collect():
    files = {}
    for f in INCLUDE_FILES:
        p = os.path.join(ROOT, f)
        if os.path.exists(p):
            files["/" + f] = p
    for d in INCLUDE_DIRS:
        for dirpath, _, names in os.walk(os.path.join(ROOT, d)):
            for n in names:
                p = os.path.join(dirpath, n)
                files["/" + os.path.relpath(p, ROOT)] = p
    for f in INCLUDE_DATA:
        p = os.path.join(ROOT, "data", f)
        if os.path.exists(p):
            files[f"/data/{f}"] = p
    td = os.path.join(ROOT, "data", "techniques")
    for n in (sorted(os.listdir(td)) if os.path.isdir(td) else []):
        files[f"/data/techniques/{n}"] = os.path.join(td, n)
    return files


def content_type(path):
    if path.endswith(".js"):
        return "application/javascript; charset=utf-8"
    if path.endswith(".css"):
        return "text/css; charset=utf-8"
    if path.endswith(".json"):
        return "application/json"
    if path.endswith(".html"):
        return "text/html; charset=utf-8"
    if path.endswith(".svg"):
        return "image/svg+xml"
    return mimetypes.guess_type(path)[0] or "application/octet-stream"


def main():
    project = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else "cinematic-bible"
    branch = sys.argv[sys.argv.index("--branch") + 1] if "--branch" in sys.argv else "main"
    if not TOKEN or not ACC:
        sys.exit("CLOUDFLARE_API_TOKEN and CLOUDFLARE_ACCOUNT_ID are required")

    files = collect()
    print(f"{len(files)} files, {sum(os.path.getsize(p) for p in files.values())/1e6:.1f} MB")

    existing = api("GET", f"/accounts/{ACC}/pages/projects/{project}")
    if not existing.get("success"):
        created = api("POST", f"/accounts/{ACC}/pages/projects", {"name": project, "production_branch": branch})
        if not created.get("success"):
            sys.exit(f"create project failed: {json.dumps(created)[:400]}")
        print(f"created project {project}")

    blobs = {}
    for path, p in files.items():
        data = open(p, "rb").read()
        blobs[path] = (hashlib.sha256(data).hexdigest(), data)

    jwt_res = api("GET", f"/accounts/{ACC}/pages/projects/{project}/upload-token")
    jwt = (jwt_res.get("result") or {}).get("jwt")
    if not jwt:
        sys.exit(f"upload-token failed: {json.dumps(jwt_res)[:300]}")

    hashes = sorted({h for h, _ in blobs.values()})
    missing_res = api("POST", "/pages/assets/check-missing", {"hashes": hashes}, token=jwt)
    missing = set(missing_res.get("result") or hashes)
    print(f"assets: {len(hashes)} unique hashes, {len(missing)} need upload")

    pending = [(path, h, d) for path, (h, d) in blobs.items() if h in missing]
    batch, size = [], 0

    def flush():
        nonlocal batch, size
        if not batch:
            return
        payload = [{"key": h, "value": base64.b64encode(d).decode(), "base64": True,
                    "metadata": {"contentType": content_type(path)}} for path, h, d in batch]
        res = api("POST", "/pages/assets/upload", payload, token=jwt)
        if not res.get("success"):
            sys.exit(f"asset upload failed: {json.dumps(res)[:400]}")
        print(f"  uploaded {len(batch)} blobs ({size/1e6:.1f} MB)", flush=True)
        batch, size = [], 0

    for item in pending:
        if batch and (len(batch) >= BATCH_MAX_FILES or size + len(item[2]) > BATCH_MAX_BYTES):
            flush()
        batch.append(item)
        size += len(item[2])
    flush()

    manifest = {path: h for path, (h, _) in blobs.items()}
    res = api("POST", f"/accounts/{ACC}/pages/projects/{project}/deployments",
              {"branch": branch, "manifest": manifest,
               "commit_message": "deploy via tools/deploy_pages.py", "commit_dirty": "false"})
    if not res.get("success"):
        sys.exit(f"deployment failed: {json.dumps(res)[:500]}")
    r = res["result"]
    print(json.dumps({"url": r.get("url"), "environment": r.get("environment"),
                      "aliases": r.get("aliases"), "files": len(manifest)}, indent=1))


if __name__ == "__main__":
    main()
