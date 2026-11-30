"""Download / verify the model weights listed in assets.json.

    python scripts/fetch_assets.py                 # fetch what is missing, verify sha256
    python scripts/fetch_assets.py --check         # only report, never download
    python scripts/fetch_assets.py --write-manifest  # (maintainer) fill size+sha256 in assets.json from assets/

Order tried for each missing file: (1) a copy you placed in assets/_manual/, (2) the public Kaggle dataset,
(3) manual instructions. The dangnh0611 source code is cloned from GitHub (branch `reproduce`).
"""
from __future__ import annotations

import argparse
import io
import json
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import ASSETS, ROOT, bad, load_assets, ok, say, sha256_file, warn  # noqa: E402

MANUAL = ASSETS / "_manual"


def _verify(path: Path, entry: dict) -> str:
    """'ok' | 'missing' | 'unverified' (no hash recorded yet) | 'mismatch'"""
    if not path.is_file():
        return "missing"
    if entry.get("size") and path.stat().st_size != entry["size"]:
        return "mismatch"
    if not entry.get("sha256"):
        return "unverified"
    return "ok" if sha256_file(path) == entry["sha256"] else "mismatch"


def _download_kaggle_zip(slug: str, target_dir: Path, version: int | None = None) -> bool:
    """Public Kaggle datasets can usually be fetched without credentials through this endpoint.
    If Kaggle answers 401/403 we fall back to kagglehub (needs a kaggle.json) and then to manual steps."""
    url = f"https://www.kaggle.com/api/v1/datasets/download/{slug}"
    if version:
        url += f"?datasetVersionNumber={version}"
    say(f"  downloading {url}")
    try:
        with urllib.request.urlopen(url, timeout=60) as r:
            total = int(r.headers.get("Content-Length") or 0)
            buf = io.BytesIO()
            got = 0
            while chunk := r.read(1 << 20):
                buf.write(chunk)
                got += len(chunk)
                if total:
                    print(f"\r  {got / 2**20:7.1f} / {total / 2**20:.1f} MB", end="", flush=True)
            print()
        with zipfile.ZipFile(buf) as z:
            z.extractall(target_dir)
        return True
    except (urllib.error.URLError, zipfile.BadZipFile, OSError) as e:
        warn(f"direct download failed: {e}")
    try:
        import kagglehub  # type: ignore
        path = Path(kagglehub.dataset_download(slug))
        for f in path.rglob("*"):
            if f.is_file():
                shutil.copy2(f, target_dir / f.name)
        return True
    except ImportError:
        warn("kagglehub is not installed (pip install kagglehub) - skipping that route")
    except Exception as e:  # noqa: BLE001
        warn(f"kagglehub failed: {e}")
    return False


def _find(root: Path, name: str) -> Path | None:
    hits = list(root.rglob(name)) if root.is_dir() else []
    return hits[0] if hits else None


def ensure(check_only: bool = False, need_mammo: bool = True) -> bool:
    """Returns True when every *required* asset is present (and verified when a hash is known)."""
    if not need_mammo:
        return True
    cfg = load_assets()
    all_ok = True
    slug = cfg.get("kaggle_dataset", "")
    slug_ok = bool(slug) and "OWNER" not in slug
    staging = ASSETS / "_download"
    for e in cfg["files"]:
        dest = ROOT / e["dest"]
        st = _verify(dest, e)
        if st in ("missing", "mismatch") and not check_only:
            dest.parent.mkdir(parents=True, exist_ok=True)
            if st == "mismatch":
                warn(f"{e['name']}: checksum mismatch, fetching again")
                dest.unlink()
            src = _find(MANUAL, e["name"]) or _find(staging, e["name"])
            if src is None and slug_ok:
                staging.mkdir(parents=True, exist_ok=True)
                if _download_kaggle_zip(slug, staging, cfg.get("kaggle_version")):
                    src = _find(staging, e["name"])
            if src is not None:
                shutil.copy2(src, dest)
                st = _verify(dest, e)
        if st == "ok":
            ok(f"{e['name']} (sha256 verified)")
        elif st == "unverified":
            warn(f"{e['name']} present, but assets.json has no sha256 yet (run --write-manifest)")
        else:
            (bad if e.get("required") else warn)(f"{e['name']}: {st}")
            say(f"        place it at {e['dest']} (or in assets/_manual/) - {cfg.get('kaggle_url')}")
            if e.get("required"):
                all_ok = False
    for g in cfg.get("git_sources", []):
        dest = ROOT / g["dest"]
        if (dest / ".git").exists() or (dest / "src").exists():
            ok(f"{g['name']} source present")
        elif check_only:
            warn(f"{g['name']} source missing ({g['dest']})")
        else:
            say(f"  cloning {g['url']} ({g['branch']})")
            dest.parent.mkdir(parents=True, exist_ok=True)
            r = subprocess.run(["git", "clone", "--depth", "1", "-b", g["branch"], g["url"], str(dest)])
            (ok if r.returncode == 0 else warn)(f"{g['name']} {'cloned' if r.returncode == 0 else 'clone failed - Otsu fallback will be used'}")
    shutil.rmtree(staging, ignore_errors=True)
    return all_ok


def write_manifest() -> None:
    path = ROOT / "assets.json"
    cfg = load_assets()
    for e in cfg["files"]:
        f = ROOT / e["dest"]
        if f.is_file():
            e["size"] = f.stat().st_size
            e["sha256"] = sha256_file(f)
            ok(f"{e['name']}: {e['size']} bytes, sha256 {e['sha256'][:16]}...")
        else:
            warn(f"{e['name']}: not found at {e['dest']}, skipped")
    path.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--write-manifest", action="store_true")
    a = ap.parse_args()
    if a.write_manifest:
        write_manifest()
    else:
        sys.exit(0 if ensure(check_only=a.check) else 1)
