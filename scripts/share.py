"""Share Heimdall over a public HTTPS link for a demo: Cloudflare quick tunnel (free, no account) + one login.

    share.bat            (or: python scripts/share.py)

1. Refuses to run unless HIMDAL_AUTH_USER and HIMDAL_AUTH_HASH are set in .env, so the link is never open.
2. Starts Heimdall in its own window if it is not running yet, and waits until it answers.
3. Starts the tunnel and prints the https://....trycloudflare.com link (also copied to the clipboard).
Ctrl+C closes the link. Heimdall keeps running on this computer; stop it with stop.bat.
The link changes every time; it works only while this window and the computer are on.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import ROOT, bad, http_json, ok, parse_env, ports, say, warn  # noqa: E402

LINK = re.compile(r"https://[a-z0-9-]+\.trycloudflare\.com")
WIN_PATHS = [r"C:\Program Files (x86)\cloudflared\cloudflared.exe", r"C:\Program Files\cloudflared\cloudflared.exe",
             os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WinGet\Links\cloudflared.exe")]


def find_cloudflared() -> str | None:
    return shutil.which("cloudflared") or next((p for p in WIN_PATHS if Path(p).is_file()), None)


def healthy(port: int) -> bool:
    try:
        return bool(http_json(f"http://127.0.0.1:{port}/api/health", timeout=3).get("ok"))
    except Exception:
        return False


def login_enforced(port: int) -> bool:
    """True only if the running backend refuses the app's API without the login (an older start would let everyone in).
    The home page and /login are public on purpose; /api/settings/keys is not."""
    import urllib.error
    import urllib.request
    try:
        urllib.request.urlopen(f"http://127.0.0.1:{port}/api/settings/keys", timeout=5)
        return False
    except urllib.error.HTTPError as e:
        return e.code == 401
    except Exception:
        return False


def start_himdal(port: int) -> bool:
    say("Starting Heimdall in its own window (first start can take a few minutes) ...")
    py = [sys.executable, str(ROOT / "scripts" / "launch.py"), "--no-browser"]
    flags = subprocess.CREATE_NEW_CONSOLE if os.name == "nt" else 0
    subprocess.Popen(py, cwd=ROOT, creationflags=flags)
    for _ in range(300):                                        # up to 10 minutes (installs on first run)
        if healthy(port):
            return True
        time.sleep(2)
    return False


def main() -> int:
    cfg = parse_env(ROOT / ".env")
    if not (cfg.get("HIMDAL_AUTH_USER", "").strip() and cfg.get("HIMDAL_AUTH_HASH", "").strip().startswith("$2")):
        bad("No login set. A public link without a login is not allowed.")
        say("  Add these two lines to the .env file in this folder (from Claude), save, then run share.bat again:")
        say("    HIMDAL_AUTH_USER=...")
        say("    HIMDAL_AUTH_HASH='$2b$...'")
        return 1
    port = ports(cfg)["backend"]

    exe = find_cloudflared()
    if exe is None:
        warn("cloudflared (Cloudflare's free tunnel program) is not installed.")
        if os.name == "nt" and shutil.which("winget") and input("Install it now with winget? [y/N] ").strip().lower() == "y":
            subprocess.run(["winget", "install", "--id", "Cloudflare.cloudflared", "-e",
                            "--accept-source-agreements", "--accept-package-agreements"])
            exe = find_cloudflared()
        if exe is None:
            say("  Install it once:  winget install --id Cloudflare.cloudflared   then run share.bat again.")
            return 1

    if healthy(port):
        ok("Heimdall is running")
    elif not start_himdal(port):
        bad("Heimdall did not start. See logs\\backend.log and the Heimdall window.")
        return 1
    else:
        ok("Heimdall is running")

    if not login_enforced(port):
        bad("Heimdall is running WITHOUT the login (it was started before the login was set).")
        say("  Run stop.bat, then share.bat again. No link was opened.")
        return 1
    ok("login is on")

    say("Opening the public link ...")
    tunnel = subprocess.Popen([exe, "tunnel", "--no-autoupdate", "--url", f"http://127.0.0.1:{port}"],
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    link = None
    try:
        for line in tunnel.stdout:
            if link is None and (m := LINK.search(line)):
                link = m.group(0)
                if os.name == "nt":
                    subprocess.run("clip", input=link, text=True, shell=True)
                say("\n" + "=" * 64)
                say(f"  Heimdall link:  {link}")
                say("  (copied to the clipboard) - the home page opens; press Sign in")
                say("  Ctrl+C here closes the link. Heimdall itself keeps running.")
                say("=" * 64 + "\n")
            elif "ERR" in line and link is None:
                say("  " + line.rstrip())
        return 0 if link else 1
    except KeyboardInterrupt:
        say("\nLink closed.")
        return 0
    finally:
        tunnel.terminate()


if __name__ == "__main__":
    sys.exit(main())
