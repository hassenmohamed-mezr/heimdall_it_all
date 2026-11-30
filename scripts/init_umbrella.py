"""MAINTAINER ONLY - run once inside the empty umbrella repo to add the four components as git submodules.

    python scripts/init_umbrella.py            # add (or refresh) the submodules at the latest commit of their default branch
    git add -A && git commit -m "Pin tested component versions" && git push

Pinning = the commit recorded here is what everybody gets. Re-run (or `git -C components/x pull`) and commit to move a pin.
Before pinning make sure the UI repo has USE_MOCK=false (the doctor checks this).
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import COMP, COMPONENTS, ROOT, ok, say  # noqa: E402

for key, (repo, url) in COMPONENTS.items():
    dest = COMP / key
    if (dest / ".git").exists():
        subprocess.run(["git", "-C", str(dest), "pull", "--ff-only"], check=False)
        ok(f"{key}: updated")
        continue
    if dest.exists() and not any(dest.iterdir()):
        dest.rmdir()
    r = subprocess.run(["git", "submodule", "add", url, f"components/{key}"], cwd=ROOT)
    if r.returncode != 0:
        sys.exit(f"could not add {url}")
    ok(f"{key}: added")
say("\nNow commit .gitmodules and components/ and push.")
subprocess.run(["git", "submodule", "status"], cwd=ROOT)
