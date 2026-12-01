"""Pre-register new frozen forecasts (R10): freeze copy, chained manifest, commit, OpenTimestamps, Wayback, ledger.

    uv run python -m fsite.prereg --dry-run        # show what would be registered, change nothing
    uv run python -m fsite.prereg                  # register; OTS stamp + Save Page Now (network: hashes and public URLs only)
    uv run python -m fsite.prereg --no-network     # register and commit only (git-only evidence); stamp later
    uv run python -m fsite.prereg --publish        # also push, only if prereg/PUBLISH_APPROVED exists (Thomas's decision)

The digital-twin repo is only read. Forecasts whose quarter has already printed are refused (they could only ever be POST-PRINT).
Commits reuse the author of this repository's latest commit.
"""
from __future__ import annotations

import csv
import hashlib
import json
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

from . import otsproof
from .ledger import FROZEN, MANIFESTS, TWIN, manifests
from .provenance import ROOT, USER_AGENT

SMB = Path.home() / "Claude/sec-model-builder"
REG = ROOT / "prereg" / "registrations.csv"
SPN_LOG = ROOT / "prereg" / "spn_log.csv"
APPROVAL = ROOT / "prereg" / "PUBLISH_APPROVED"
EXCLUDED_COPY = {"BABA"}  # R6: hashed, not copied into the scored set
SPN_PAGES = {"yahoo_analysis": "https://finance.yahoo.com/quote/{T}/analysis/",
             "wsj_research": "https://www.wsj.com/market-data/quotes/{T}/research-ratings"}
TRAILER = "\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def registered() -> set[str]:
    return {f["sha256"] for _, m in manifests() for f in m["files"]}


def printed(entity: str, quarter: str, network: bool) -> str | None:
    """Time of a results filing for this quarter, if one exists (refreshed from EDGAR when online)."""
    ev = pd.read_parquet(ROOT / "data/warehouse/earnings_events.parquet")
    hit = ev[(ev["ticker"] == entity) & (ev["quarter_end"] == quarter)]
    if len(hit):
        return str(hit.iloc[0]["print_utc"])
    if not network:
        return None
    from .edgar import coverage, submissions
    cik = coverage().get(entity)
    if not cik or entity == "BABA":
        return None
    sub = submissions(entity, cik, refresh=True)
    forms = sub[(sub["form"] == "8-K") & sub["items"].fillna("").str.contains("2.02")]
    nxt = (pd.Timestamp(quarter) + pd.offsets.MonthEnd(3)).strftime("%Y-%m-%d")
    after = forms[(forms["filed"] > quarter) & (forms["filed"] <= nxt)]
    return str(after["accepted_utc"].min()) if len(after) else None


def discover(network: bool) -> tuple[list[dict], list[dict]]:
    have = registered()
    from .ledger import UNCLASSIFIED, load
    led = load()
    scored = set(led.loc[led["class"] != UNCLASSIFIED, "sha256"])  # already printed and classified: nothing to register
    new, refused = [], []
    for p in sorted((TWIN / "data/forecasts").glob("*_frozen.json")):
        h = sha(p)
        if h in have or h in scored:
            continue
        try:
            d = json.loads(p.read_text())
        except Exception:
            continue
        if not isinstance(d, dict) or "targets" not in d or not d.get("quarter"):
            continue
        row = {"track": "twin", "path": f"digital-twin/{p.relative_to(TWIN)}", "entity": d["entity"],
               "quarter": d["quarter"], "frozen_at_self": d.get("frozen_at"), "sha256": h}
        pr = printed(d["entity"], d["quarter"], network)
        (refused if pr else new).append({**row, **({"printed_utc": pr} if pr else {})})
    for p in sorted((SMB / "output").glob("*/*_model_forecast*.xlsx")):
        h = sha(p)
        if h not in have:
            new.append({"track": "drivers", "path": f"sec-model-builder/{p.relative_to(SMB)}", "entity": p.parent.name,
                        "quarter": None, "frozen_at_self": None, "sha256": h})
    return new, refused


def git(*args, check=True):
    who = subprocess.run(["git", "-C", str(ROOT), "log", "-1", "--format=%an%x00%ae"], capture_output=True, text=True).stdout.strip()
    name, mail = who.split("\x00")
    return subprocess.run(["git", "-c", f"user.name={name}", "-c", f"user.email={mail}", "-C", str(ROOT), *args],
                          check=check, capture_output=True, text=True)


def spn(entity: str) -> list[dict]:
    """Ask the Wayback Machine to capture the public consensus pages now (public URLs only)."""
    out = []
    for page, tmpl in SPN_PAGES.items():
        url = tmpl.format(T=entity)
        rec = {"requested_utc": now(), "entity": entity, "page": page, "url": url}
        try:
            r = requests.get(f"https://web.archive.org/save/{url}", headers={"User-Agent": USER_AGENT}, timeout=180)
            loc = r.headers.get("Content-Location") or r.url
            rec.update({"http": r.status_code, "capture": loc if "/web/" in loc else ""})
        except requests.RequestException as e:
            rec.update({"http": "", "capture": "", "error": type(e).__name__})
        out.append(rec)
        time.sleep(12)  # anonymous Save Page Now rate limit
    return out


def append_csv(path: Path, rows: list[dict]):
    if not rows:
        return
    old = pd.read_csv(path, dtype=str, keep_default_na=False) if path.exists() else pd.DataFrame()
    cols = list(dict.fromkeys(list(old.columns) + [k for r in rows for k in r]))
    pd.concat([old, pd.DataFrame(rows)], ignore_index=True).reindex(columns=cols).to_csv(path, index=False)


def main(argv):
    dry, network, publish = "--dry-run" in argv, "--no-network" not in argv, "--publish" in argv
    new, refused = discover(network and not dry)
    for r in refused:
        print(f"REFUSED (already printed {r['printed_utc']}): {r['path']}")
    twin = [r for r in new if r["track"] == "twin"]
    print(f"{len(twin)} new twin forecasts, {len(new) - len(twin)} changed DRIVERS workbooks to register")
    for r in twin:
        print(f"  {r['entity']:6} {r['quarter']}  {Path(r['path']).name}  {r['sha256'][:12]}")
    if dry or not new:
        return 0
    if git("status", "--porcelain", "--", "prereg").stdout.strip():
        sys.exit("prereg/ has uncommitted changes; commit or clean them first")
    # 1. freeze copies (byte-identical; never overwrite)
    for r in twin:
        if r["entity"] not in EXCLUDED_COPY:
            src = TWIN / r["path"].split("/", 1)[1]
            dst = FROZEN / src.name
            if dst.exists() and sha(dst) != r["sha256"]:
                sys.exit(f"{dst} exists with different content; a frozen copy is never overwritten")
            shutil.copyfile(src, dst)
            assert sha(dst) == r["sha256"]
    # 2. chained manifest
    prev = manifests()[-1][0] if manifests() else None
    created = now()
    mpath = MANIFESTS / f"{created[:10]}_{created[11:19].replace(':', '')}.json"
    m = {"created_utc": created, "purpose": "Pre-registration of forecasts for quarters not yet reported. Hashes only.",
         "previous_manifest": {"path": str(prev.relative_to(ROOT)), "sha256": sha(prev)} if prev else None,
         "digital_twin_commit": subprocess.run(["git", "-C", str(TWIN), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip(),
         "n": len(new), "files": new}
    mpath.write_text(json.dumps(m, indent=1, sort_keys=True) + "\n")
    # 3. commit
    git("add", "prereg/frozen", str(mpath.relative_to(ROOT)))
    git("commit", "-q", "-m", f"prereg: register {len(twin)} forecasts ({mpath.name}){TRAILER}")
    commit = git("rev-parse", "HEAD").stdout.strip()
    print(f"committed {commit[:12]}: {mpath.name} sha256 {sha(mpath)}")
    ots, caps = "not stamped (--no-network)", []
    if network:
        # 4. OpenTimestamps (only the manifest hash leaves the machine)
        otsproof.stamp(mpath)
        ots = "stamped (pending; postprint upgrades and verifies)"
        # 5. Wayback captures of public consensus pages
        for ent in sorted({r["entity"] for r in twin}):
            caps += spn(ent)
        append_csv(SPN_LOG, caps)
    # 7. registration ledger
    append_csv(REG, [{"registered_utc": created, "manifest": mpath.name, "commit": commit, "track": r["track"],
                      "entity": r["entity"], "quarter": r["quarter"] or "", "file": Path(r["path"]).name, "sha256": r["sha256"],
                      "ots": ots, "wayback": ";".join(c["capture"] for c in caps if c["entity"] == r["entity"] and c.get("capture"))}
                     for r in new])
    git("add", "prereg")
    git("commit", "-q", "-m", f"prereg: OTS proof, Wayback log and registration rows for {mpath.name}{TRAILER}")
    # 6. publish (off unless approved)
    if publish:
        if not APPROVAL.exists():
            print("NOT PUBLISHED: pushing needs Thomas's approval recorded in prereg/PUBLISH_APPROVED")
        else:
            r = git("push", check=False)
            print("pushed" if r.returncode == 0 else f"push failed: {r.stderr.strip()}")
    print(f"registered {len(new)} files; OTS: {ots}; Wayback captures: {sum(1 for c in caps if c.get('capture'))}/{len(caps)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
