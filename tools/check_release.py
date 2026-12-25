#!/usr/bin/env python3
"""Validate release.json and the generated _site/ output before deployment.

Checks:
  * release.json schema / unique versions / sha256 format
  * firmware bytes, ESP Web Tools manifests, SHA256SUMS and OTA feed(s)
  * git tracks no firmware binaries and no oversized blobs
  * every relative href/src/manifest link in HTML resolves inside _site/
  * beta/update.json mirrors the stable feed exactly (stable-only OTA policy)
  * docs and site pages carry the versions from release.json
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
import urllib.parse
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHA_RE = re.compile(r"^[0-9a-f]{64}$")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fail(msg: str):
    raise SystemExit("FAIL: " + msg)


def read_sums(path: Path) -> dict:
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        parts = line.split("  ")
        if len(parts) != 2 or not SHA_RE.match(parts[0]):
            fail(f"bad SHA256SUMS line in {path}: {line!r}")
        out[parts[1]] = parts[0]
    return out


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        for k, v in attrs:
            if k in ("href", "src", "manifest") and v:
                self.links.append(v)


def check_links(site_dir: Path):
    count = 0
    for html in sorted(site_dir.rglob("*.html")):
        p = Links()
        p.feed(html.read_text(encoding="utf-8", errors="replace"))
        for link in p.links:
            if link.startswith(("http://", "https://", "mailto:", "javascript:", "data:", "blob:", "#")):
                continue
            clean = urllib.parse.unquote(link.split("#", 1)[0].split("?", 1)[0])
            if not clean:
                continue
            count += 1
            if clean.startswith("/"):
                target = site_dir / clean.lstrip("/")
            else:
                target = (html.parent / clean).resolve()
            try:
                target.relative_to(site_dir.resolve())
            except ValueError:
                fail(f"{html.relative_to(site_dir)}: link escapes site root: {link}")
            if link.endswith("/") or clean.endswith("/") or clean == "":
                if not target.is_dir():
                    fail(f"{html.relative_to(site_dir)}: missing directory: {link}")
            elif not target.exists():
                fail(f"{html.relative_to(site_dir)}: broken link: {link}")
    return count


def check_channel(rel: dict, site_dir: Path, channel: str, sums_suffix: bool):
    ch = rel[channel]
    ver = ch["version"]
    if not re.match(r"^\d+(\.\d+)*$", ver):
        fail(f"{channel}: bad version {ver}")
    ch_dir = site_dir / ("firmware" if channel == "stable" else "beta/firmware")
    manifest = json.loads((ch_dir / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("version") != ver:
        fail(f"{channel}: manifest version {manifest.get('version')} != {ver}")
    if manifest.get("name") != ch["manifest_name"]:
        fail(f"{channel}: manifest name mismatch")
    parts = manifest["builds"][0]["parts"]
    if [p["path"] for p in parts] != [p["path"] for p in ch["parts"]]:
        fail(f"{channel}: manifest parts mismatch")
    if [p["offset"] for p in parts] != [p["offset"] for p in ch["parts"]]:
        fail(f"{channel}: manifest offsets mismatch")
    for p in parts:
        f = ch_dir / p["path"]
        if not f.exists():
            fail(f"{channel}: missing {p['path']}")
    fw_meta = rel["assets"][ch["firmware_asset"]]
    for name in ("firmware.bin", "Pico-update.bin"):
        f = ch_dir / name
        if f.stat().st_size != fw_meta["size"] or sha256(f) != fw_meta["sha256"]:
            fail(f"{channel}: {name} bytes != release.json")
    sums = read_sums(ch_dir / "SHA256SUMS.txt")
    for name in ("bootloader.bin", "partitions.bin", "firmware.bin", "ota_data_initial.bin", "Pico-update.bin"):
        if name not in sums:
            fail(f"{channel}: SHA256SUMS missing {name}")
        if not (ch_dir / name).exists():
            fail(f"{channel}: missing {name}")
    for name, expected in sums.items():
        f = ch_dir / name
        if not f.exists():
            fail(f"{channel}: SHA256SUMS lists missing file {name}")
        if sha256(f) != expected:
            fail(f"{channel}: SHA256SUMS mismatch for {name}")
    if sums_suffix:
        legacy = rel["legacy_archive"]["files"]
        expected_prev = sorted(
            (k.split("/")[-1] for k in legacy if k.startswith("beta/firmware/previous-"))
        )
        listed_prev = sorted(k for k in sums if k.startswith("previous-"))
        if listed_prev != expected_prev:
            fail(f"beta: previous-*.bin list mismatch ({len(listed_prev)} vs {len(expected_prev)})")
    return manifest


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--release", default=str(ROOT / "release.json"))
    ap.add_argument("--site-dir", default=str(ROOT / "_site"))
    ap.add_argument("--skip-git", action="store_true")
    args = ap.parse_args()
    rel = json.loads(Path(args.release).read_text(encoding="utf-8"))
    site_dir = Path(args.site_dir).resolve()

    # ---- release.json schema ----
    if rel.get("schema") != 1:
        fail("release.json schema must be 1")
    for asset_id, a in rel["assets"].items():
        if not SHA_RE.match(a["sha256"]) or a["size"] <= 0:
            fail(f"bad asset metadata {asset_id}")
        if not (a.get("release_tag") and a.get("asset")):
            fail(f"asset {asset_id} missing release_tag/asset")
    st = rel["stable"]
    bt = rel["beta"]
    if st["version"] == bt["version"]:
        fail("stable and beta must not share a version")
    if not (st["release_tag"] and bt["release_tag"]):
        fail("missing release_tag")
    feed = st["feed"]
    required_feed = ["schema", "version", "project", "board", "layout", "minimum_base_version", "url", "size", "sha256", "notes"]
    for k in required_feed:
        if k not in feed:
            fail(f"feed missing {k}")
    if feed["schema"] != 1 or feed["version"] != st["version"]:
        fail("feed schema/version mismatch")
    if feed["sha256"] != rel["assets"][st["firmware_asset"]]["sha256"] or feed["size"] != rel["assets"][st["firmware_asset"]]["size"]:
        fail("feed size/sha must match stable firmware asset")
    if len(feed["notes"].encode("utf-8")) >= 384:
        fail("feed notes must be < 384 UTF-8 bytes")
    if feed["url"] != rel["site"].rstrip("/") + f"/downloads/Pico-update-{st['version']}.bin":
        fail("feed url must point to the stable downloads path")
    if feed["minimum_base_version"] != st["version"]:
        fail("stable feed minimum_base_version must equal stable version")

    # ---- generated site ----
    if not site_dir.is_dir():
        fail(f"missing built site dir {site_dir} (run tools/build_site.py)")
    check_channel(rel, site_dir, "stable", False)
    check_channel(rel, site_dir, "beta", True)

    st_fw = site_dir / "firmware" / "firmware.bin"
    dl_bin = site_dir / "downloads" / f"Pico-update-{st['version']}.bin"
    if sha256(st_fw) != sha256(dl_bin):
        fail("downloads Pico-update-*.bin != firmware/firmware.bin")
    for r in rel["rollback_downloads"]:
        f = site_dir / r["path"]
        a = rel["assets"][r["asset"]]
        if not f.exists():
            fail(f"missing rollback bin {r['path']}")
        if f.stat().st_size != a["size"] or sha256(f) != a["sha256"]:
            fail(f"rollback bin mismatch {r['path']}")

    # feed mirrors + url resolution
    root_feed = (site_dir / "update.json").read_text(encoding="utf-8")
    beta_feed = (site_dir / "beta" / "update.json").read_text(encoding="utf-8")
    if root_feed != beta_feed:
        fail("update.json and beta/update.json must be byte-identical")
    parsed_feed = json.loads(root_feed)
    if parsed_feed != feed:
        fail("generated update.json != release.json stable.feed")
    url_path = urllib.parse.urlparse(feed["url"]).path
    base_path = urllib.parse.urlparse(rel["site"]).path.rstrip("/") + "/"
    if not url_path.startswith(base_path):
        fail(f"feed url is outside the site base path: {url_path}")
    url_path = url_path[len(base_path):]
    local = site_dir / url_path
    if not local.exists():
        fail(f"feed url does not resolve in site: {url_path}")
    if local.stat().st_size != feed["size"] or sha256(local) != feed["sha256"]:
        fail("feed target file size/sha mismatch")

    # legacy archive files
    legacy = rel["legacy_archive"]
    for relpath, meta in legacy["files"].items():
        f = site_dir / relpath
        if not f.exists():
            fail(f"missing legacy file {relpath}")
        if f.stat().st_size != meta["size"] or sha256(f) != meta["sha256"]:
            fail(f"legacy file mismatch {relpath}")

    # docs/version anchors
    for chan, docs_dir, ver in (
        ("stable", site_dir / "docs", st["version"]),
        ("beta", site_dir / "beta" / "docs", bt["version"]),
    ):
        if not docs_dir.is_dir():
            fail(f"missing docs dir {docs_dir}")
        texts = {p.name: p.read_text(encoding="utf-8", errors="replace") for p in docs_dir.iterdir() if p.is_file()}
        if len(texts) < 3:
            fail(f"{chan}: expected 3 docs, found {len(texts)}")
        if not any(ver in t for t in texts.values()):
            fail(f"{chan}: docs do not mention version {ver}")
    for p in (site_dir / "downloads").glob("*.md"):
        pass
    stable_index = (site_dir / "index.html").read_text(encoding="utf-8")
    beta_index = (site_dir / "beta" / "index.html").read_text(encoding="utf-8")
    if st["version"] not in stable_index:
        fail("stable index.html does not mention stable version")
    if bt["version"] not in beta_index:
        fail("beta index.html does not mention beta version")
    for bad in ("3,845,632 字节 · 放 TF 卡根目录", "<p class=\"promo-sub\">固件版本与分区表仍是 0.3.3-rc99</p>"):
        if bad in stable_index:
            fail(f"stale text still in stable index.html: {bad}")
    for bad in ("<th>版本号</th><td>0.3.3-rc99</td>", "ota_0 余量</th><td>507,024", "镜像 3,687,280 字节 · sha256 f7fc2253"):
        if bad in beta_index:
            fail(f"stale text still in beta index.html: {bad}")

    # HTML relative links
    link_count = check_links(site_dir)

    # git hygiene (only when a git checkout is present)
    if not args.skip_git:
        git = None
        for cand in ("git", r"C:\Users\dodo\AppData\Local\GitHubDesktop\app-3.6.10\resources\app\git\cmd\git.exe"):
            try:
                subprocess.run([cand, "--version"], capture_output=True, check=True)
                git = cand
                break
            except Exception:
                continue
        if git:
            p = subprocess.run([git, "-c", "core.quotepath=false", "ls-files", "-z"], cwd=str(ROOT), capture_output=True)
            if p.returncode == 0:
                tracked = [x for x in p.stdout.decode("utf-8").split("\0") if x]
                bad = [t for t in tracked if t.lower().endswith((".bin", ".zip", ".hex", ".elf", ".uf2"))]
                if bad:
                    fail("git tracks firmware binaries: " + ", ".join(bad[:5]))
                big = [t for t in tracked if (ROOT / t).is_file() and (ROOT / t).stat().st_size > 2 * 1024 * 1024]
                if big:
                    fail("git tracks oversized files: " + ", ".join(big[:5]))
                if not any(t == "release.json" for t in tracked):
                    fail("release.json is not tracked")

    print(f"OK release.json + _site: stable {st['version']}, beta {bt['version']}, links checked {link_count}, legacy files {len(legacy['files'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
