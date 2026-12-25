#!/usr/bin/env python3
"""Build the static GitHub Pages output (_site/) from the committed sources.

Inputs:
  release.json   single source of truth (versions, hashes, feeds, rollback list)
  site/          HTML/CSS/JS templates copied to the site root
  docs/stable/   docs for the stable channel (also copied to downloads/)
  docs/beta/     docs for the beta channel
  .asset-cache/  release assets fetched by tools/fetch_assets.py

Firmware bytes, manifests, SHA256SUMS and update.json are generated into
_site/ only; none of them are committed to git.
"""
import argparse
import hashlib
import json
import re
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BETA_ARCHIVE_PREFIX = "beta/firmware/previous-"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def version_key(name: str):
    m = re.search(r"(\d+(?:\.\d+)*)", name)
    return tuple(int(x) for x in m.group(1).split(".")) if m else (0,)


def check_bytes(path: Path, size: int, sha: str) -> None:
    got_size = path.stat().st_size
    got_sha = sha256(path)
    if got_size != size or got_sha != sha:
        raise SystemExit(f"asset mismatch {path}: size={got_size} (want {size}) sha={got_sha} (want {sha})")


class Builder:
    def __init__(self, rel: dict, cache: Path, site: Path, docs: Path, out: Path):
        self.rel = rel
        self.cache = cache
        self.site = site
        self.docs = docs
        self.out = out

    def asset_path(self, asset_id: str) -> Path:
        a = self.rel["assets"][asset_id]
        p = self.cache / a["release_tag"] / a["asset"]
        if not p.exists():
            raise SystemExit(f"missing asset {asset_id}: {p} (run tools/fetch_assets.py)")
        check_bytes(p, a["size"], a["sha256"])
        return p

    def asset_meta(self, asset_id: str) -> dict:
        return self.rel["assets"][asset_id]

    def copy_asset(self, asset_id: str, dest: Path) -> None:
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(self.asset_path(asset_id), dest)

    @staticmethod
    def write_manifest(path: Path, name: str, version: str, parts: list) -> None:
        manifest = {
            "name": name,
            "version": version,
            "new_install_prompt_erase": True,
            "builds": [
                {
                    "chipFamily": "ESP32-S3",
                    "parts": [{"path": p["path"], "offset": p["offset"]} for p in parts],
                }
            ],
        }
        path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    @staticmethod
    def write_sums(path: Path, lines: list) -> None:
        path.write_text("".join(lines), encoding="utf-8")

    def build(self) -> None:
        out = self.out
        if out.exists():
            shutil.rmtree(out)
        out.mkdir(parents=True)
        shutil.copytree(self.site, out, dirs_exist_ok=True)
        # beta/index.html references the same shared static assets relative to beta/
        beta_out = out / "beta"
        beta_out.mkdir(parents=True, exist_ok=True)
        for name in ("style.css", "favicon.svg"):
            shutil.copyfile(self.site / name, beta_out / name)
        for name in ("assets", "web-flasher"):
            shutil.copytree(self.site / name, beta_out / name, dirs_exist_ok=True)

        # docs copies: site docs/, beta docs/, downloads/ (stable docs)
        stable_docs = self.docs / "stable"
        beta_docs = self.docs / "beta"
        self.copy_docs(stable_docs, out / "docs")
        self.copy_docs(stable_docs, out / "downloads")
        self.copy_docs(beta_docs, out / "beta" / "docs")

        # ---------- stable channel ----------
        st = self.rel["stable"]
        fw_dir = out / "firmware"
        fw_dir.mkdir(parents=True, exist_ok=True)
        for p in st["parts"]:
            self.copy_asset(p["asset"], fw_dir / p["path"])
        shutil.copyfile(fw_dir / "firmware.bin", fw_dir / "Pico-update.bin")
        fw_meta = self.asset_meta(st["firmware_asset"])
        check_bytes(fw_dir / "Pico-update.bin", fw_meta["size"], fw_meta["sha256"])
        self.write_manifest(fw_dir / "manifest.json", st["manifest_name"], st["version"], st["parts"])
        sums = []
        for p in st["parts"]:
            m = self.asset_meta(p["asset"])
            sums.append(f"{m['sha256']}  {p['path']}\n")
        sums.append(f"{fw_meta['sha256']}  Pico-update.bin\n")
        self.write_sums(fw_dir / "SHA256SUMS.txt", sums)

        # stable TF update bin + rollback downloads
        dl = out / "downloads"
        dl.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(fw_dir / "firmware.bin", dl / f"Pico-update-{st['version']}.bin")
        for r in self.rel["rollback_downloads"]:
            self.copy_asset(r["asset"], out / r["path"])

        # ---------- beta channel ----------
        bt = self.rel["beta"]
        bfw = out / "beta" / "firmware"
        bfw.mkdir(parents=True, exist_ok=True)
        for p in bt["parts"]:
            self.copy_asset(p["asset"], bfw / p["path"])
        # ota_data_initial.bin is shipped next to the firmware image (and listed in
        # SHA256SUMS) but is not part of the 3-part Web Serial manifest.
        self.copy_asset("beta-ota", bfw / "ota_data_initial.bin")
        shutil.copyfile(bfw / "firmware.bin", bfw / "Pico-update.bin")
        bfw_meta = self.asset_meta(bt["firmware_asset"])
        check_bytes(bfw / "Pico-update.bin", bfw_meta["size"], bfw_meta["sha256"])
        self.write_manifest(bfw / "manifest.json", bt["manifest_name"], bt["version"], bt["parts"])
        bsums = []
        for p in bt["parts"]:
            m = self.asset_meta(p["asset"])
            bsums.append(f"{m['sha256']}  {p['path']}\n")
        ota_meta = self.asset_meta("beta-ota")
        bsums.append(f"{ota_meta['sha256']}  ota_data_initial.bin\n")
        bsums.append(f"{bfw_meta['sha256']}  Pico-update.bin\n")

        # ---------- legacy archive (old rollback bins, Metalio bins, zips) ----------
        lg = self.rel["legacy_archive"]
        zip_path = self.cache / lg["release_tag"] / lg["asset"]
        if not zip_path.exists():
            raise SystemExit(f"missing legacy archive: {zip_path} (run tools/fetch_assets.py)")
        check_bytes(zip_path, lg["size"], lg["sha256"])
        prev_names = []
        with zipfile.ZipFile(zip_path) as z:
            names = set(z.namelist())
            missing = [k for k in lg["files"] if k not in names]
            if missing:
                raise SystemExit(f"legacy archive is missing {missing[:5]} ...")
            for relpath, meta in lg["files"].items():
                data = z.read(relpath)
                got = hashlib.sha256(data).hexdigest()
                if len(data) != meta["size"] or got != meta["sha256"]:
                    raise SystemExit(f"legacy file mismatch: {relpath}")
                dest = out / relpath
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(data)
                if relpath.startswith(BETA_ARCHIVE_PREFIX) and relpath.endswith(".bin"):
                    prev_names.append(Path(relpath).name)
        for name in sorted(prev_names, key=version_key):
            meta = lg["files"][f"beta/firmware/{name}"]
            bsums.append(f"{meta['sha256']}  {name}\n")
        self.write_sums(bfw / "SHA256SUMS.txt", bsums)

        # beta previous-*.bin are copied by the legacy archive loop above.
        # ---------- feed: stable-only, identical mirror at beta/update.json ----------
        feed_text = json.dumps(st["feed"], ensure_ascii=False, separators=(",", ":"))
        (out / "update.json").write_text(feed_text, encoding="utf-8")
        (out / "beta" / "update.json").write_text(feed_text, encoding="utf-8")

        # copy release.json so the published site documents its own metadata
        shutil.copyfile(ROOT / "release.json", out / "release.json")

        self.copy_docs(stable_docs, dl)

    @staticmethod
    def copy_docs(src: Path, dst: Path) -> None:
        dst.mkdir(parents=True, exist_ok=True)
        for f in sorted(src.iterdir()):
            if f.is_file():
                shutil.copyfile(f, dst / f.name)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--release", default=str(ROOT / "release.json"))
    ap.add_argument("--cache", default=str(ROOT / ".asset-cache"))
    ap.add_argument("--site", default=str(ROOT / "site"))
    ap.add_argument("--docs", default=str(ROOT / "docs"))
    ap.add_argument("--out", default=str(ROOT / "_site"))
    args = ap.parse_args()

    rel = json.loads(Path(args.release).read_text(encoding="utf-8"))
    Builder(rel, Path(args.cache), Path(args.site), Path(args.docs), Path(args.out)).build()
    st = rel["stable"]
    bt = rel["beta"]
    print(f"built {args.out}: stable {st['version']} ({self_asset(rel, st)} B), beta {bt['version']} ({self_asset(rel, bt)} B), legacy {len(rel['legacy_archive']['files'])} files")
    return 0


def self_asset(rel: dict, channel: dict) -> int:
    return rel["assets"][channel["firmware_asset"]]["size"]


if __name__ == "__main__":
    sys.exit(main())
