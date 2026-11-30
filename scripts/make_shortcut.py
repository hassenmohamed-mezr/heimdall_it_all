"""Create desktop icons for HIMDAL (run once, Windows).

    python scripts\\make_shortcut.py

Creates on your Desktop:
  HIMDAL            - starts everything and opens the page on this PC
  HIMDAL (phone)    - same, but the page is also reachable from your phone on the same Wi-Fi (--lan)
  Stop HIMDAL       - stops any HIMDAL services left running
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ICON = ROOT / "scripts" / "himdal.ico"


def ps_quote(s: str) -> str:
    return "'" + s.replace("'", "''") + "'"


def make(name: str, target: Path, args: str, desc: str) -> None:
    script = (
        "$d=[Environment]::GetFolderPath('Desktop');"
        f"$s=(New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $d {ps_quote(name + '.lnk')}));"
        f"$s.TargetPath={ps_quote(str(target))};"
        f"$s.Arguments={ps_quote(args)};"
        f"$s.WorkingDirectory={ps_quote(str(ROOT))};"
        f"$s.IconLocation={ps_quote(str(ICON) + ',0')};"
        f"$s.Description={ps_quote(desc)};"
        "$s.Save();"
        "Write-Output (Join-Path $d " + ps_quote(name + ".lnk") + ")"
    )
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script],
                       capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"could not create '{name}': {r.stderr.strip() or r.stdout.strip()}")
    print("  created:", r.stdout.strip())


if __name__ == "__main__":
    if sys.platform != "win32":
        sys.exit("This script creates Windows shortcuts. On Linux/macOS use ./start.sh")
    make("HIMDAL", ROOT / "start.bat", "", "Start HIMDAL (research use only)")
    make("HIMDAL (phone)", ROOT / "start.bat", "--lan", "Start HIMDAL, also reachable from your phone on the same Wi-Fi")
    make("Stop HIMDAL", ROOT / "stop.bat", "", "Stop HIMDAL services")
    print("\nDone. Double-click HIMDAL on your Desktop. To pin it: right-click it -> Show more options -> Pin to taskbar.")
