#!/usr/bin/env python3
"""Fetch firmware release assets referenced by release.json into .asset-cache/.

The repository tracks only text/config/tooling. Firmware bytes live in GitHub
Releases; this script downloads them (public repository, no token required) and
verifies size + SHA-256 before they are used by tools/build_site.py.
"""
import argparse
import hashlib
import json
import os
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def download(url: str, dest: Path) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": "pageisle-release-fetch/1"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    with urllib.request.urlopen(req, timeout=180) as resp, open(dest, "wb") as f:
        while True:
            chunk = resp.read(1 << 20)
            if not chunk:
                break
            f.write(chunk)


def ensure(repo: str, cache: Path, tag: str, name: str, size: int, sha: str) -> Path:
    path = cache / tag / name
    if path.exists() and path.stat().st_size == size and sha256(path) == sha:
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    url = f"https://github.com/{repo}/releases/download/{tag}/{urllib.parse.quote(name)}"
    tmp = path.with_name(path.name + ".part")
    print(f"download {tag}/{name} ({size} bytes)", flush=True)
    download(url, tmp)
    got_size = tmp.stat().st_size
    got_sha = sha256(tmp)
    if got_size != size or got_sha != sha:
        tmp.unlink(missing_ok=True)
        raise SystemExit(f"asset check failed {tag}/{name}: size={got_size} sha={got_sha}")
    tmp.replace(path)
    return path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--release", default=str(ROOT / "release.json"))
    ap.add_argument("--cache", default=str(ROOT / ".asset-cache"))
    args = ap.parse_args()

    rel = json.loads(Path(args.release).read_text(encoding="utf-8"))
    repo = rel["repository"]
    cache = Path(args.cache)
    jobs = []
    for asset_id, a in rel["assets"].items():
        jobs.append((a["release_tag"], a["asset"], a["size"], a["sha256"], asset_id))
    lg = rel["legacy_archive"]
    jobs.append((lg["release_tag"], lg["asset"], lg["size"], lg["sha256"], "legacy-archive"))

    for tag, name, size, sha, label in jobs:
        ensure(repo, cache, tag, name, size, sha)
        print(f"OK {label} <- {tag}/{name}", flush=True)
    print(f"fetched {len(jobs)} assets into {cache}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
