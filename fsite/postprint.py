"""Score forecasts after their prints (R10).

    uv run python -m fsite.postprint            # refresh EDGAR, classify, score, test, rebuild site, commit
    uv run python -m fsite.postprint --offline  # no network: classify and score from what is already on disk
    uv run python -m fsite.postprint --no-commit

Steps: refresh EDGAR submissions for companies with unclassified forecasts -> earnings events -> actuals -> consensus
captures -> upgrade + verify every manifest's OTS proof -> classify newly printed forecasts and append them to the
ledger (classes already assigned are never changed) -> universe -> scores -> tests -> site -> commit.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pandas as pd

from . import ledger, otsproof
from .ledger import LEDGER, MANIFESTS, OTS_STATUS, TWIN, UNCLASSIFIED
from .provenance import ROOT

WH = ROOT / "data" / "warehouse"


def step(msg):
    print(f"== {msg}", flush=True)


def add_unseen_twin_rows(led: pd.DataFrame) -> pd.DataFrame:
    """Twin frozen files not yet in the ledger (frozen after Phase 0) join as unclassified rows."""
    if not (TWIN / "data/forecasts").exists():
        return led
    have = set(led["file"])
    rows = [r for p in sorted((TWIN / "data/forecasts").glob("*.json"))
            if f"data/forecasts/{p.name}" not in have and (r := ledger.new_row(p))]
    if rows:
        print(f"   {len(rows)} new twin freezes added to the ledger, unclassified")
        led = pd.concat([led, pd.DataFrame(rows).astype(str)], ignore_index=True).fillna("")
    return led


def refresh(tickers: list[str]):
    from . import actuals, consensus, earnings
    from .edgar import coverage, submissions
    cov = coverage()
    for t in tickers:
        if t in cov:
            submissions(t, cov[t], refresh=True)
    step("earnings events")
    earnings.build_all()
    step("actuals (first reported)")
    u = pd.read_parquet(WH / "universe.parquet")
    actuals.build(sorted(set(u["entity"]) | {t for t in tickers if t in cov}))
    step("consensus captures (Wayback, before each print)")
    for t in tickers:
        (WH / "consensus_parts" / f"{t}.parquet").unlink(missing_ok=True)
    consensus.build()


def verify_ots(network: bool) -> dict:
    status = json.loads(OTS_STATUS.read_text()) if OTS_STATUS.exists() else {}
    for p in sorted(MANIFESTS.glob("*.json")):
        ots = Path(str(p) + ".ots")
        if not ots.exists():
            status[p.name] = {"status": "NO_PROOF"}
            continue
        if status.get(p.name, {}).get("status") == "VERIFIED":
            continue
        if network:
            otsproof.upgrade(ots)
            Path(str(ots) + ".bak").unlink(missing_ok=True)
        status[p.name] = otsproof.verify(p, ots, network=network)
        print(f"   {p.name}: {status[p.name]['status']}")
    OTS_STATUS.write_text(json.dumps(status, indent=1, sort_keys=True) + "\n")
    return status


def classify_new(led: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    ev = pd.read_parquet(WH / "earnings_events.parquet")
    pr = {(t, q): r for (t, q), r in ev.set_index(["ticker", "quarter_end"]).iterrows()}
    done = []
    for i, r in led[led["class"] == UNCLASSIFIED].iterrows():
        e = pr.get((r["entity"], r["quarter"]))
        if e is None:
            continue
        print_utc = ledger._utc(e["print_utc"])
        evd = ledger.evidence_for(r.to_dict())
        cls, t = ledger.classify(print_utc, evd["verified"], evd["git"], evd["filetime"])
        lead = (pd.Timestamp(print_utc) - pd.Timestamp(t)).total_seconds() / 3600 if t else None
        led.loc[i, ["class", "print_form", "print_accession", "print_accepted_utc", "print_url", "lead_hours",
                    "evidence_utc", "evidence_source", "print_utc"]] = [
            cls, e["form"], e["accession"], ledger._utc(e["accepted_utc"]), e["filing_url"],
            "" if lead is None else f"{lead:.1f}", t or "",
            {"PRE-PRINT (verified)": evd["verified_source"], "PRE-PRINT (git only)": "git",
             "PRE-PRINT (file-time only)": "file time"}.get(cls, ""), print_utc]
        done.append(f"{r['entity']} {r['quarter']} {Path(r['file']).name}: {cls}" + (f", lead {lead:.0f}h" if lead else ""))
    return led, done


def run(cmd):
    print("   $", " ".join(cmd), flush=True)
    return subprocess.run([sys.executable, *cmd], cwd=ROOT).returncode


def main(argv):
    offline, commit = "--offline" in argv, "--no-commit" not in argv
    old = ledger.load()
    for c in ("evidence_utc", "evidence_source", "print_utc"):
        if c not in old.columns:
            old[c] = ""
    led = add_unseen_twin_rows(old.copy())
    pending = sorted(set(led.loc[led["class"] == UNCLASSIFIED, "entity"]))
    if not offline:
        step(f"refresh EDGAR for {len(pending)} companies with unclassified forecasts")
        refresh(pending)
    step("OpenTimestamps: upgrade and verify")
    verify_ots(not offline)
    step("classify newly printed forecasts")
    led, done = classify_new(led)
    for d in done:
        print("  ", d)
    ledger.save(led, old)
    step("universe, scores, attribution")
    for mod in ("fsite.universe", "fsite.score"):
        if run(["-m", mod]):
            sys.exit(f"{mod} failed")
    step("tests")
    if run(["-m", "pytest", "-q"]):
        sys.exit("tests failed: nothing committed")
    step("site")
    if run(["-m", "fsite.site"]):
        sys.exit("site build or provenance gate failed: nothing committed")
    if commit:
        from .prereg import TRAILER, git
        git("add", "-A", "phase0", "prereg", "data/warehouse", "data/scores", "data/manifest.jsonl")
        if git("diff", "--cached", "--quiet", check=False).returncode:
            git("commit", "-q", "-m", f"postprint: {len(done)} forecasts classified and scored{TRAILER}")
            print("committed", git("rev-parse", "--short", "HEAD").stdout.strip())
    print(f"done: {len(done)} newly classified")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
