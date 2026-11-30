"""Environment check: tells you what is missing before anything is installed or started.

    python scripts/doctor.py [--mock]
"""
from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fetch_assets  # noqa: E402
from _common import COMP, COMPONENTS, ROOT, bad, cuda_version, env_cfg, ok, parse_env, port_free, ports, say, warn  # noqa: E402


def run(mock: bool = False, quiet: bool = False) -> bool:
    problems = 0

    def fail(msg):
        nonlocal problems
        problems += 1
        bad(msg)

    say("\nDoctor")
    v = sys.version_info
    (ok if v >= (3, 11) else fail)(f"Python {v.major}.{v.minor}.{v.micro}" + ("" if v >= (3, 11) else " (need 3.11+)"))
    if (v.major, v.minor) not in {(3, 14), (3, 15)}:
        warn("the project was tested on Python 3.14/3.15; other versions may need different library builds")
    (ok if shutil.which("git") else fail)("git found" if shutil.which("git") else "git not found (needed to fetch components)")

    for key, (repo, _) in COMPONENTS.items():
        d = COMP / key
        if d.is_dir() and any(d.iterdir()):
            ok(f"component {key} ({repo})")
        else:
            warn(f"component {key} is empty - the launcher will fetch it")

    api_js = COMP / "ui" / "js" / "api.js"
    if api_js.is_file():
        t = api_js.read_text(encoding="utf-8")
        if re.search(r"const\s+USE_MOCK\s*=\s*true", t):
            fail("components/ui/js/api.js has USE_MOCK = true: the page would show demo numbers, not real results. "
                 "Set it to false (and API_BASE_URL = '') in the Heimdall_UI repo, push, and update the submodule.")
        else:
            m = re.search(r"const\s+API_BASE_URL\s*=\s*'([^']*)'", t)
            if m and m.group(1):
                warn(f"UI API_BASE_URL is '{m.group(1)}': keep it '' when the backend serves the UI (same address), or CORS/ports may break")
            else:
                ok("UI talks to the real backend (USE_MOCK=false, same-origin)")

    cfg = env_cfg()
    if not mock:
        cv = cuda_version()
        if cv and cv >= (13, 0):
            ok(f"NVIDIA driver supports CUDA {cv[0]}.{cv[1]} -> GPU mode")
        elif cv:
            warn(f"driver supports only CUDA {cv[0]}.{cv[1]}; the pinned torch needs 13.0 -> CPU mode (update the NVIDIA driver for GPU)")
        else:
            warn("no NVIDIA GPU/driver detected -> CPU mode")
        free = shutil.disk_usage(ROOT).free / 2**30
        (ok if free > 12 else warn)(f"{free:.0f} GB free disk (first install needs ~8-10 GB, mostly PyTorch)")
        if not fetch_assets.ensure(check_only=True):
            problems += 1
        if not (parse_env(ROOT / ".env").get("GROQ_API_KEY") or cfg.get("GROQ_API_KEY")):
            warn("GROQ_API_KEY not set yet (the launcher will ask for it)")
    for n, p in ports(cfg).items():
        if mock and n != "backend":
            continue
        (ok if port_free(p) else fail)(f"port {p} ({n}) {'free' if port_free(p) else 'is already in use'}")
    say("  => " + ("ready" if problems == 0 else f"{problems} problem(s) to fix"))
    return problems == 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--mock", action="store_true")
    sys.exit(0 if run(ap.parse_args().mock) else 1)
