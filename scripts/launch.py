"""One-command launcher for Heimdall.

    python scripts/launch.py                run everything (first run installs; later runs start in seconds)
    python scripts/launch.py --mock         UI + backend only, canned tool results, no models, no GPU
    python scripts/launch.py --lan          also reachable from your phone on the same Wi-Fi
    python scripts/launch.py --cpu          force CPU for the mammography model
    python scripts/launch.py --setup-only   install/fetch but do not start
    python scripts/launch.py --stop         stop services left running
    python scripts/launch.py --status       show which services answer

Each component gets its own virtualenv in .venvs/ (they pin different library versions).
"""
from __future__ import annotations

import argparse
import getpass
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fetch_assets  # noqa: E402
from _common import (ASSETS, COMP, COMPONENTS, IS_WIN, LOGS, ROOT, RUN, VENVS, bad, env_cfg,  # noqa: E402
                     gpu_ok_for_pinned_torch, http_json, ok, parse_env, ports, port_free, say, venv_python, warn)

CPU_INDEX = "https://download.pytorch.org/whl/cpu"


# ------------------------------------------------------------------ components
def ensure_components() -> None:
    for key, (repo, url) in COMPONENTS.items():
        d = COMP / key
        if d.is_dir() and any(d.iterdir()):
            continue
        say(f"  fetching component {key} ...")
        if (ROOT / ".gitmodules").is_file() and (ROOT / ".git").exists():
            r = subprocess.run(["git", "submodule", "update", "--init", "--recursive", f"components/{key}"], cwd=ROOT)
        else:                                      # downloaded as a ZIP instead of cloned: plain clone
            d.parent.mkdir(exist_ok=True)
            r = subprocess.run(["git", "clone", "--depth", "1", url, str(d)])
        if r.returncode != 0:
            sys.exit(f"Could not get {repo}. Run: git clone --recurse-submodules <this repo>, or check your internet.")


# ------------------------------------------------------------------ virtualenvs
def _run(cmd: list[str], **kw) -> None:
    r = subprocess.run(cmd, **kw)
    if r.returncode != 0:
        raise SystemExit(f"command failed ({r.returncode}): {' '.join(map(str, cmd))}")


def ensure_venv(name, req_file, flavor="", mammo_torch=None, extra=()):
    py = venv_python(name)
    stamp = VENVS / name / ".himdal_stamp"
    want = hashlib.sha256((req_file.read_text(encoding="utf-8") + flavor + sys.version[:4] + "|".join(extra)).encode()).hexdigest()
    if py.is_file() and stamp.is_file() and stamp.read_text().strip() == want:
        ok(f"{name}: environment ready")
        return
    say(f"  [{name}] creating environment and installing (first run only, can take several minutes) ...")
    if not py.is_file():
        _run([sys.executable, "-m", "venv", str(VENVS / name)])
    pip = [str(py), "-m", "pip", "install", "--disable-pip-version-check"]
    if mammo_torch == "cpu":
        lines = req_file.read_text(encoding="utf-8").splitlines()
        torch_lines = [re.sub(r"\+cu\d+", "", l.strip()) for l in lines if re.match(r"\s*(torch|torchvision)\b", l)]
        rest = [l for l in lines if not re.match(r"\s*(torch|torchvision)\b", l) and not l.strip().startswith("--extra-index-url")]
        tmp = VENVS / name / "_requirements_cpu.txt"
        tmp.write_text("\n".join(rest), encoding="utf-8")
        try:
            _run(pip + torch_lines + ["--index-url", CPU_INDEX])
        except SystemExit:
            warn("pinned CPU torch not found; installing the latest CPU build instead")
            _run(pip + ["torch", "torchvision", "--index-url", CPU_INDEX])
        _run(pip + ["-r", str(tmp)])
    else:
        _run(pip + ["-r", str(req_file)])
    if extra:
        _run(pip + list(extra))
    stamp.write_text(want)
    ok(f"{name}: installed")


def decide_device(args, cfg) -> str:
    forced = (cfg.get("HIMDAL_DEVICE") or "").strip().lower()
    if args.cpu or forced == "cpu":
        return "cpu"
    if forced == "cuda":
        return "cuda"
    if gpu_ok_for_pinned_torch():
        return "cuda"
    warn("no NVIDIA driver with CUDA 13.x found -> running the mammography model on CPU (slow: expect tens of seconds per image)")
    return "cpu"


# ------------------------------------------------------------------ .env
def ensure_env_file(mock: bool) -> None:
    env = ROOT / ".env"
    if not env.is_file():
        shutil.copy(ROOT / ".env.example", env)
        ok(".env created from .env.example")
    if mock:
        return
    if parse_env(env).get("GROQ_API_KEY", "").strip():
        return
    if not sys.stdin.isatty():
        warn("GROQ_API_KEY is empty in .env - the chat will answer with an error until you add it")
        return
    say("\n  A Groq API key is needed for the chat (free at https://console.groq.com/keys).")
    key = getpass.getpass("  Paste it here (input is hidden; Enter to skip): ").strip()
    if key:
        text = env.read_text(encoding="utf-8")
        text = re.sub(r"(?m)^GROQ_API_KEY=.*$", lambda m: f"GROQ_API_KEY={key}", text) if re.search(r"(?m)^GROQ_API_KEY=", text) else text + f"\nGROQ_API_KEY={key}\n"
        env.write_text(text, encoding="utf-8")
        ok("key saved to .env (this file is git-ignored)")


# ------------------------------------------------------------------ processes
def _kill(pid: int) -> None:
    try:
        if IS_WIN:
            subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)
        else:
            os.kill(pid, 15)
    except Exception:
        pass


def stop_all() -> None:
    f = RUN / "pids.json"
    if f.is_file():
        for name, pid in json.loads(f.read_text()).items():
            _kill(pid)
            say(f"  stopped {name} ({pid})")
        f.unlink()
    else:
        say("  nothing recorded as running")


def start(name: str, cmd: list[str], cwd: Path, env: dict[str, str], pids: dict[str, int]):
    LOGS.mkdir(exist_ok=True)
    log = open(LOGS / f"{name}.log", "w", encoding="utf-8", errors="replace")
    flags = subprocess.CREATE_NEW_PROCESS_GROUP if IS_WIN else 0
    p = subprocess.Popen(cmd, cwd=cwd, env=env, stdout=log, stderr=subprocess.STDOUT, creationflags=flags)
    pids[name] = p.pid
    RUN.mkdir(exist_ok=True)
    (RUN / "pids.json").write_text(json.dumps(pids))
    return p


def wait_health(name: str, url: str, proc, timeout: float) -> bool:
    t0 = time.time()
    while time.time() - t0 < timeout:
        if proc.poll() is not None:
            bad(f"{name} exited early (code {proc.returncode}). Last log lines:")
            tail = (LOGS / f"{name}.log").read_text(encoding="utf-8", errors="replace").splitlines()[-25:]
            say("\n".join("      " + l for l in tail))
            return False
        try:
            http_json(url, 3)
            ok(f"{name} is up ({time.time() - t0:.0f}s)")
            return True
        except Exception:
            time.sleep(1.5)
    bad(f"{name} did not answer within {timeout:.0f}s - see logs/{name}.log")
    return False


def status() -> None:
    p = ports()
    for name, path in (("clinical", "/api/health"), ("mammography", "/api/health"), ("backend", "/api/health")):
        url = f"http://127.0.0.1:{p[name]}{path}"
        try:
            d = http_json(url, 3)
            ok(f"{name:12s} {url}  {json.dumps(d)[:140]}")
        except Exception:
            warn(f"{name:12s} {url}  not answering")


def lan_ip():
    import socket
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except Exception:
        return None
    finally:
        s.close()


# ------------------------------------------------------------------ main
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mock", action="store_true")
    ap.add_argument("--lan", action="store_true", help="make the web page reachable from other devices on your Wi-Fi (e.g. a phone)")
    ap.add_argument("--cpu", action="store_true")
    ap.add_argument("--setup-only", action="store_true")
    ap.add_argument("--no-browser", action="store_true")
    ap.add_argument("--stop", action="store_true")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--skip-doctor", action="store_true")
    a = ap.parse_args()
    if a.stop:
        stop_all(); return 0
    if a.status:
        status(); return 0

    say("\n=== Heimdall launcher ===")
    if sys.version_info < (3, 11):
        sys.exit("Python 3.11 or newer is required (tested on 3.14/3.15).")
    ensure_components()
    ensure_env_file(a.mock)
    cfg = env_cfg()
    P = ports(cfg)
    if not a.mock:
        fetch_assets.ensure()
    if not a.skip_doctor:
        import doctor
        if not doctor.run(mock=a.mock, quiet=True):
            sys.exit("Fix the problems above (or run `python scripts/doctor.py` for details), then start again.")
    VENVS.mkdir(exist_ok=True)
    device = "cpu" if a.mock else decide_device(a, cfg)

    ensure_venv("backend", COMP / "backend" / "requirements.txt")
    if not a.mock:
        ensure_venv("clinical", COMP / "clinical" / "requirements.txt",
                    extra=("fastapi", "uvicorn", "python-multipart", "pydantic>=2"))
        ensure_venv("mammography", COMP / "mammography" / "requirements.txt", flavor=device,
                    mammo_torch="cpu" if device == "cpu" else None)
    if a.setup_only:
        say("\nSetup finished."); return 0

    if (RUN / "pids.json").exists():
        stop_all()
    busy = [f"{n}:{p}" for n, p in P.items() if (n == "backend" or not a.mock) and not port_free(p)]
    if busy:
        sys.exit(f"Port(s) already in use: {', '.join(busy)}. Run `python scripts/launch.py --stop`, or change HIMDAL_PORT_* in .env.")

    base = {**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
    pids: dict[str, int] = {}
    procs = []
    try:
        if not a.mock:
            c = start("clinical", [str(venv_python("clinical")), "-m", "uvicorn", "api.risk_api:app", "--host", "127.0.0.1", "--port", str(P["clinical"])],
                      COMP / "clinical", base, pids)
            menv = {**base, "HIMDAL_DEVICE": device}
            for key in [e for e in fetch_assets.load_assets()["files"]] + fetch_assets.load_assets()["git_sources"]:
                path = ROOT / key["dest"]
                if path.exists():
                    menv[key["env"]] = str(path)
            m = start("mammography", [str(venv_python("mammography")), "-m", "uvicorn", "api.mammo_api:app", "--host", "127.0.0.1", "--port", str(P["mammography"])],
                      COMP / "mammography", menv, pids)
            procs += [("clinical", c), ("mammography", m)]
        benv = {**base, "HIMDAL_ENV_FILE": str(ROOT / ".env"), "UI_DIR": str(COMP / "ui"),
                "RISK_URL": f"http://127.0.0.1:{P['clinical']}", "MAMMO_URL": f"http://127.0.0.1:{P['mammography']}"}
        if a.mock:
            benv["MOCK_TOOLS"] = "1"
        b = start("backend", [str(venv_python("backend")), "-m", "uvicorn", "app.main:app", "--host", ("0.0.0.0" if a.lan else "127.0.0.1"), "--port", str(P["backend"])],
                  COMP / "backend", benv, pids)
        procs.append(("backend", b))

        say("\nWaiting for services ...")
        waits = {"clinical": (P["clinical"], 180), "mammography": (P["mammography"], 420), "backend": (P["backend"], 60)}
        for name, proc in procs:
            port, tmo = waits[name]
            if not wait_health(name, f"http://127.0.0.1:{port}/api/health", proc, tmo):
                raise SystemExit(1)
        url = f"http://127.0.0.1:{P['backend']}/"
        say(f"\n  Heimdall is running ->  {url}\n  (research use only; press Ctrl+C here to stop everything)\n")
        if a.lan:
            ip = lan_ip()
            say(f"  From your phone (same Wi-Fi): http://{ip}:{P['backend']}/" if ip else "  --lan is on, but the PC's Wi-Fi address could not be detected: run ipconfig and use the IPv4 address with the port.")
            warn("--lan: anyone on your network can open this page and use your Groq quota. There is no login. Use synthetic data only and a trusted network.")
        if not a.no_browser:
            webbrowser.open(url)
        while True:
            time.sleep(2)
            for name, proc in procs:
                if proc.poll() is not None:
                    bad(f"{name} stopped unexpectedly - see logs/{name}.log")
                    return 1
    except KeyboardInterrupt:
        say("\nStopping ...")
        return 0
    except SystemExit:
        raise
    finally:
        for name, proc in procs:
            _kill(proc.pid)
        pf = RUN / "pids.json"
        if pf.exists():
            pf.unlink()


if __name__ == "__main__":
    sys.exit(main())
