"""Quick end-to-end check of a RUNNING system (start it first with start.bat / start.sh).

    python scripts/smoke_test.py                       # health of the 3 services + a clinical prediction
    python scripts/smoke_test.py --record              # save this machine's clinical result as the baseline
    python scripts/smoke_test.py --image path/to/mammo.dcm      # also run the mammography model
    python scripts/smoke_test.py --chat                # also one real chat turn through Groq (uses your key)
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.request
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import ROOT, bad, env_cfg, ok, ports, say, warn  # noqa: E402

PROV = ROOT / "provenance"
TOL = 1e-4          # absolute tolerance on the 0-1 weighted average (0.01 percentage points)


def get(url):
    with urllib.request.urlopen(url, timeout=10) as r:
        return json.loads(r.read())


def post_json(url, obj):
    req = urllib.request.Request(url, json.dumps(obj).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())


def post_multipart(url, fields: dict, files: dict | None = None, timeout=600):
    b = uuid.uuid4().hex
    body = b""
    for k, v in fields.items():
        body += f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    for k, (fn, data) in (files or {}).items():
        body += f'--{b}\r\nContent-Disposition: form-data; name="{k}"; filename="{fn}"\r\nContent-Type: application/octet-stream\r\n\r\n'.encode() + data + b"\r\n"
    body += f"--{b}--\r\n".encode()
    req = urllib.request.Request(url, body, {"Content-Type": f"multipart/form-data; boundary={b}"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--record", action="store_true")
    ap.add_argument("--image")
    ap.add_argument("--chat", action="store_true")
    a = ap.parse_args()
    P = ports(env_cfg())
    fails = 0
    say("\nSmoke test")
    for n in ("clinical", "mammography", "backend"):
        try:
            ok(f"{n}: {json.dumps(get(f'http://127.0.0.1:{P[n]}/api/health'))[:110]}")
        except Exception as e:  # noqa: BLE001
            bad(f"{n} not reachable ({e})"); fails += 1
    patient = json.loads((PROV / "sample_patient.json").read_text())
    try:
        r = post_json(f"http://127.0.0.1:{P['clinical']}/api/risk/predict", patient)
        avg = r["weighted_average"]
        ok(f"clinical sample patient -> weighted_average {avg:.6f} ({avg*100:.4f}%)")
        base_f = PROV / "expected_clinical.json"
        if a.record:
            base_f.write_text(json.dumps({"weighted_average": avg, "tolerance": TOL, "note": "recorded on the maintainer's machine"}, indent=2))
            ok(f"baseline saved to {base_f.relative_to(ROOT)}")
        elif base_f.is_file():
            exp = json.loads(base_f.read_text())["weighted_average"]
            if abs(avg - exp) <= TOL:
                ok(f"matches the recorded baseline ({exp:.6f})")
            else:
                bad(f"differs from the baseline {exp:.6f} by {abs(avg-exp):.6f}: check library versions (docs/TROUBLESHOOTING.md)"); fails += 1
        else:
            warn("no baseline recorded yet (run once with --record on a known-good machine)")
    except Exception as e:  # noqa: BLE001
        bad(f"clinical prediction failed: {e}"); fails += 1
    if a.image:
        f = Path(a.image)
        try:
            r = post_multipart(f"http://127.0.0.1:{P['mammography']}/api/mammo/analyze", {}, {"file": (f.name, f.read_bytes())})
            ok(f"mammography -> probability {r['probability']:.4f}, decision {r['decision']} "
               f"(threshold {r['threshold_name']}={r['threshold']:.5f}), box {'yes' if r.get('box_normalized') else 'no'}")
        except Exception as e:  # noqa: BLE001
            bad(f"mammography failed: {e}"); fails += 1
    else:
        warn("mammography prediction skipped (pass --image FILE; no sample image is shipped: RSNA data cannot be redistributed)")
    if a.chat:
        try:
            r = post_multipart(f"http://127.0.0.1:{P['backend']}/api/chat",
                               {"sessionId": "smoke", "message": "Estimate the risk for this patient.", "language": "en",
                                "clinical": json.dumps(patient)})
            kinds = [x["tool"] for x in r.get("results", [])]
            (ok if "clinical_risk" in kinds and not r.get("error") else bad)(f"chat -> tools {kinds}, error={r.get('error')}")
            fails += 0 if "clinical_risk" in kinds and not r.get("error") else 1
        except Exception as e:  # noqa: BLE001
            bad(f"chat failed: {e}"); fails += 1
    say("  => " + ("all good" if fails == 0 else f"{fails} check(s) failed"))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
