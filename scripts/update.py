"""Update Heimdall from GitHub: the umbrella repo itself and the four components.

    python scripts/update.py              # fetch, show what is new, fast-forward whatever can be merged safely
    python scripts/update.py --check      # only report, change nothing
    python scripts/update.py --commit     # also record the new component versions (pins) in the umbrella repo
    python scripts/update.py --commit --push

Safe by design: it only does fast-forward merges. A component with uncommitted local changes, local-only
commits that diverge from GitHub, or no network is skipped with an explanation; nothing is ever overwritten.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import COMP, COMPONENTS, ROOT, bad, ok, port_free, ports, env_cfg, say, sha256_file, warn  # noqa: E402


def git(*args: str, cwd: Path = ROOT, check: bool = False) -> subprocess.CompletedProcess:
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if check and r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {r.stderr.strip() or r.stdout.strip()}")
    return r


def remote_ref(cwd: Path) -> str | None:
    r = git("rev-parse", "--abbrev-ref", "origin/HEAD", cwd=cwd)
    if r.returncode == 0 and r.stdout.strip() and "/" in r.stdout:
        return r.stdout.strip()
    for cand in ("origin/main", "origin/master"):
        if git("rev-parse", "--verify", "-q", cand, cwd=cwd).returncode == 0:
            return cand
    return None


def update_component(key: str, check_only: bool) -> str:
    """Returns 'updated' | 'current' | 'skipped' | 'available'."""
    repo, _ = COMPONENTS[key]
    d = COMP / key
    if not (d / ".git").exists():
        if check_only:
            warn(f"{key}: not downloaded yet"); return "skipped"
        say(f"  {key}: not downloaded yet, initialising ...")
        r = git("submodule", "update", "--init", "--", f"components/{key}")
        (ok if r.returncode == 0 else bad)(f"{key}: {'downloaded' if r.returncode == 0 else r.stderr.strip()[:200]}")
        return "updated" if r.returncode == 0 else "skipped"
    f = git("fetch", "--quiet", "origin", cwd=d)
    if f.returncode != 0:
        warn(f"{key}: cannot reach GitHub ({f.stderr.strip()[:120]}) - skipped"); return "skipped"
    ref = remote_ref(d)
    if not ref:
        warn(f"{key}: cannot tell the remote default branch - skipped"); return "skipped"
    behind = int(git("rev-list", "--count", f"HEAD..{ref}", cwd=d).stdout.strip() or 0)
    ahead = int(git("rev-list", "--count", f"{ref}..HEAD", cwd=d).stdout.strip() or 0)
    if behind == 0:
        ok(f"{key}: up to date" + (f" ({ahead} local commit(s) not pushed)" if ahead else ""))
        return "current"
    log = git("log", "--oneline", "--no-decorate", "-10", f"HEAD..{ref}", cwd=d).stdout.rstrip()
    say(f"  {key}: {behind} new commit(s) on {ref}:\n" + "\n".join("      " + l for l in log.splitlines()))
    if ahead:
        warn(f"{key}: you also have {ahead} local commit(s) that GitHub does not have -> diverged, not touching it. Merge it yourself inside components/{key}.")
        return "skipped"
    if git("status", "--porcelain", cwd=d).stdout.strip():
        warn(f"{key}: uncommitted local changes -> not touching it. Commit or stash them inside components/{key}.")
        return "skipped"
    if check_only:
        return "available"
    branch = git("symbolic-ref", "-q", "--short", "HEAD", cwd=d).stdout.strip()
    r = git("merge", "--ff-only", ref, cwd=d) if branch else git("checkout", "--detach", ref, cwd=d)
    if r.returncode != 0:
        bad(f"{key}: could not fast-forward: {r.stderr.strip()[:200]}"); return "skipped"
    ok(f"{key}: updated to {git('rev-parse', '--short', 'HEAD', cwd=d).stdout.strip()}")
    return "updated"


def update_umbrella(check_only: bool) -> bool:
    """Pull the umbrella repo itself (launcher scripts, docs, assets.json). Returns True if it changed."""
    if not (ROOT / ".git").exists():
        warn("umbrella: not a git checkout - skipping its own update"); return False
    if git("fetch", "--quiet", "origin").returncode != 0:
        warn("umbrella: cannot reach GitHub - skipped"); return False
    ref = remote_ref(ROOT)
    behind = int(git("rev-list", "--count", f"HEAD..{ref}").stdout.strip() or 0) if ref else 0
    if behind == 0:
        ok("umbrella: up to date"); return False
    say(f"  umbrella: {behind} new commit(s):\n" + "\n".join("      " + l for l in git("log", "--oneline", "--no-decorate", "-10", f"HEAD..{ref}").stdout.rstrip().splitlines()))
    if check_only:
        return False
    dirty = [l for l in git("status", "--porcelain", "--untracked-files=no").stdout.splitlines() if not l[3:].startswith("components/")]
    if dirty:
        warn("umbrella: you have local changes in tracked files -> not pulling. Commit or stash them first."); return False
    r = git("merge", "--ff-only", ref)
    if r.returncode != 0:
        warn(f"umbrella: cannot fast-forward ({r.stderr.strip()[:160]}) - skipped"); return False
    ok("umbrella: updated"); return True


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="only report")
    ap.add_argument("--commit", action="store_true", help="record the new component versions in the umbrella repo")
    ap.add_argument("--push", action="store_true", help="push that commit (implies --commit)")
    a = ap.parse_args()
    if a.push:
        a.commit = True
    if subprocess.run(["git", "--version"], capture_output=True).returncode != 0:
        sys.exit("git is not installed")
    say("\n=== Heimdall update ===")
    assets_before = sha256_file(ROOT / "assets.json") if (ROOT / "assets.json").exists() else ""
    umb = update_umbrella(a.check)
    results = {k: update_component(k, a.check) for k in COMPONENTS}
    updated = [k for k, v in results.items() if v == "updated"]
    available = [k for k, v in results.items() if v == "available"]

    if (ROOT / "assets.json").exists() and sha256_file(ROOT / "assets.json") != assets_before:
        say("\n  assets.json changed -> checking weights")
        import fetch_assets
        fetch_assets.ensure()

    moved = [k for k in COMPONENTS if git("status", "--porcelain", "--", f"components/{k}").stdout.strip()]
    if moved and a.commit:
        git("add", *[f"components/{k}" for k in moved])
        r = git("commit", "-m", "Update components: " + ", ".join(moved))
        (ok if r.returncode == 0 else warn)("recorded new versions in the umbrella repo" if r.returncode == 0 else r.stderr.strip()[:200])
        if a.push and r.returncode == 0:
            p = git("push")
            (ok if p.returncode == 0 else bad)("pushed" if p.returncode == 0 else p.stderr.strip()[:200])

    say("")
    if not (updated or umb or available):
        say("Nothing to update." if not any(v == "skipped" for v in results.values()) else "Nothing was updated (see the notes above).")
        return 0
    if available:
        say(f"Updates available for: {', '.join(available)}. Run without --check to apply.")
    if updated or umb:
        say(f"Updated: {', '.join((['umbrella'] if umb else []) + updated)}")
        running = [n for n, p in ports(env_cfg()).items() if not port_free(p)]
        if running:
            warn(f"services are running ({', '.join(running)}): stop them (Ctrl+C / stop.bat) and start again to use the new code")
        say("Next: start.bat (it reinstalls libraries automatically if requirements changed), then `python scripts/smoke_test.py`.")
        if updated and not a.commit:
            say("The new component versions are not recorded in the umbrella repo yet. To record them: python scripts/update.py --commit --push")
    return 0


if __name__ == "__main__":
    sys.exit(main())
