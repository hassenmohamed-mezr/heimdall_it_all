"""Shared helpers for the heimdall scripts (standard library only)."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IS_WIN = os.name == "nt"
COMP = ROOT / "components"
VENVS = ROOT / ".venvs"
ASSETS = ROOT / "assets"
LOGS = ROOT / "logs"
RUN = ROOT / ".run"

COMPONENTS = {
    "ui": ("Heimdall_UI", "https://github.com/hassenmohamed-mezr/Heimdall_UI.git"),
    "backend": ("himdal-backend", "https://github.com/hassenmohamed-mezr/himdal-backend.git"),
    "clinical": ("bcsc-clinical-risk-research", "https://github.com/hassenmohamed-mezr/bcsc-clinical-risk-research.git"),
    "mammography": ("mammogram-cancer-classifier", "https://github.com/hassenmohamed-mezr/mammogram-cancer-classifier.git"),
}


def say(msg: str = "") -> None:
    print(msg, flush=True)


def ok(msg): say(f"  [ OK ] {msg}")
def warn(msg): say(f"  [WARN] {msg}")
def bad(msg): say(f"  [FAIL] {msg}")


def parse_env(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            v = re.sub(r"\s+#.*$", "", v).strip().strip('"').strip("'")   # allow trailing "# comment"
            out[k.strip()] = v
    return out


def env_cfg() -> dict[str, str]:
    """Root .env values (the .env file wins over the shell, same rule as the backend)."""
    return {**os.environ, **parse_env(ROOT / ".env")}


def ports(cfg: dict[str, str] | None = None) -> dict[str, int]:
    c = cfg or env_cfg()
    return {"backend": int(c.get("HIMDAL_PORT_BACKEND", 8000)),
            "clinical": int(c.get("HIMDAL_PORT_CLINICAL", 8001)),
            "mammography": int(c.get("HIMDAL_PORT_MAMMO", 8002))}


def venv_python(name: str) -> Path:
    return VENVS / name / ("Scripts/python.exe" if IS_WIN else "bin/python")


def sha256_file(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while b := f.read(chunk):
            h.update(b)
    return h.hexdigest()


def load_assets() -> dict:
    return json.loads((ROOT / "assets.json").read_text(encoding="utf-8"))


def cuda_version() -> tuple[int, int] | None:
    """CUDA version supported by the NVIDIA driver (from nvidia-smi), or None."""
    exe = shutil.which("nvidia-smi")
    if not exe:
        return None
    try:
        out = subprocess.run([exe], capture_output=True, text=True, timeout=15).stdout
    except Exception:
        return None
    m = re.search(r"CUDA (?:UMD )?Version:\s*(\d+)\.(\d+)", out)
    return (int(m.group(1)), int(m.group(2))) if m else None


def gpu_ok_for_pinned_torch() -> bool:
    v = cuda_version()
    return bool(v and v >= (13, 0))        # the mammography repo pins torch ...+cu130


def port_free(port: int) -> bool:
    import socket
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port)) != 0


def http_json(url: str, timeout: float = 5.0):
    import urllib.request
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))
