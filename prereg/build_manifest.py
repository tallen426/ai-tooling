"""Hash every forecast that targets a quarter not yet reported, into a manifest for OpenTimestamps.

Primary track: digital-twin frozen forecasts (quarter > latest reported).
Secondary track: every sec-model-builder DRIVERS workbook in output/ (hash snapshot of today's state;
scoring later decides which quarter each covers).
Only hashes leave the machine (the .ots request sends the manifest's sha256 digest).
"""
import hashlib, json, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path

TWIN = Path.home() / "Claude/digital-twin"
SMB = Path.home() / "Claude/sec-model-builder"
REPORTED_THROUGH = "2026-09-30"  # last quarter end reported by every SEC filer in coverage, as of the stamp date


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main(out):
    rows = []
    for p in sorted((TWIN / "data/forecasts").glob("*_frozen.json")):
        d = json.loads(p.read_text())
        q = d.get("quarter")
        if not q or q <= REPORTED_THROUGH:
            continue
        rows.append({"track": "twin", "path": f"digital-twin/{p.relative_to(TWIN)}", "entity": d["entity"],
                     "quarter": q, "frozen_at_self": d.get("frozen_at"), "sha256": sha(p)})
    for p in sorted((SMB / "output").glob("*/*_model_forecast*.xlsx")):
        rows.append({"track": "drivers", "path": f"sec-model-builder/{p.relative_to(SMB)}",
                     "entity": p.parent.name, "quarter": None, "frozen_at_self": None, "sha256": sha(p)})
    twin_head = subprocess.run(["git", "-C", str(TWIN), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    manifest = {
        "created_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "purpose": "Pre-registration of forecasts for quarters not yet reported. Hashes only.",
        "digital_twin_commit": twin_head,
        "n": len(rows),
        "files": rows,
    }
    out.write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n")
    print(f"{out}: {len(rows)} files, sha256 {sha(out)}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
