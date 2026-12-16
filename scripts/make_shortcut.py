"""Create desktop icons for Heimdall (run once, Windows).

    python scripts\\make_shortcut.py

Creates on your Desktop (any language / OneDrive-redirected Desktop works):
  Heimdall          - starts everything and opens the page on this PC
  Heimdall (phone)  - same, but also reachable from your phone on the same Wi-Fi (--lan)
  Stop Heimdall     - stops any Heimdall services left running
A copy of each icon is also kept in the project's "shortcuts" folder.
"""
from __future__ import annotations

import base64
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ICON = ROOT / "scripts" / "himdal.ico"


def ps_quote(s: str) -> str:
    return "'" + s.replace("'", "''") + "'"


def desktop_dir() -> Path:
    """Real Desktop folder, as Unicode (works with Arabic names and OneDrive redirection)."""
    import ctypes
    from ctypes import wintypes

    class GUID(ctypes.Structure):
        _fields_ = [("a", ctypes.c_ulong), ("b", ctypes.c_ushort), ("c", ctypes.c_ushort),
                    ("d", ctypes.c_ubyte * 8)]

    # FOLDERID_Desktop = {B4BFCC3A-DB2C-424C-B029-7FE99A87C641}
    g = GUID(0xB4BFCC3A, 0xDB2C, 0x424C, (ctypes.c_ubyte * 8)(0xB0, 0x29, 0x7F, 0xE9, 0x9A, 0x87, 0xC6, 0x41))
    out = ctypes.c_wchar_p()
    hr = ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(g), 0, None, ctypes.byref(out))
    if hr != 0 or not out.value:
        raise OSError("could not locate the Desktop folder")
    p = Path(out.value)
    ctypes.windll.ole32.CoTaskMemFree(out)
    return p


def run_ps(script: str) -> subprocess.CompletedProcess:
    enc = base64.b64encode(script.encode("utf-16-le")).decode()
    return subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-EncodedCommand", enc],
                          capture_output=True, text=True, encoding="utf-8", errors="replace")


def make(folder: Path, name: str, target: Path, args: str, desc: str) -> Path:
    lnk = folder / (name + ".lnk")
    script = (
        f"$p={ps_quote(str(lnk))};"
        "$s=(New-Object -ComObject WScript.Shell).CreateShortcut($p);"
        f"$s.TargetPath={ps_quote(str(target))};"
        f"$s.Arguments={ps_quote(args)};"
        f"$s.WorkingDirectory={ps_quote(str(ROOT))};"
        f"$s.IconLocation={ps_quote(str(ICON) + ',0')};"
        f"$s.Description={ps_quote(desc)};"
        "$s.Save();"
    )
    r = run_ps(script)
    if r.returncode != 0 or not lnk.is_file():
        sys.exit(f"could not create '{name}' in {folder}: {r.stderr.strip() or r.stdout.strip()}")
    return lnk


if __name__ == "__main__":
    if sys.platform != "win32":
        sys.exit("This script creates Windows shortcuts. On Linux/macOS use ./start.sh")
    desk = desktop_dir()
    backup = ROOT / "shortcuts"
    backup.mkdir(exist_ok=True)
    items = [
        ("Heimdall", ROOT / "start.bat", "", "Start Heimdall (research use only)"),
        ("Heimdall (phone)", ROOT / "start.bat", "--lan", "Start Heimdall, also reachable from your phone on the same Wi-Fi"),
        ("Stop Heimdall", ROOT / "stop.bat", "", "Stop Heimdall services"),
    ]
    for name, target, args, desc in items:
        # WScript.Shell saves with the ANSI code page, so build the .lnk in an ASCII-only folder
        # (the project's own "shortcuts" folder) and let Python copy it to the real Desktop.
        lnk = make(backup, name, target, args, desc)
        try:
            shutil.copy2(lnk, desk / lnk.name)
        except OSError as e:
            sys.exit(f"created '{name}' in {backup} but could not copy it to the Desktop: {e}")
        print("  created on Desktop:", name)
    for old in ("HIMDAL", "HIMDAL (phone)", "Stop HIMDAL"):          # this project's icons under its earlier name
        for folder in (desk, backup):
            (folder / f"{old}.lnk").unlink(missing_ok=True)
    print(f"\nDone. Desktop folder: {desk.name!r} (copies in {backup}).")
    print("Double-click Heimdall on your Desktop. To pin it: right-click -> Show more options -> Pin to taskbar.")
