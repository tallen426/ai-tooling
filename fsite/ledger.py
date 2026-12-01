"""Forecast ledger maintenance under R1/R10: evidence collection, classification, append-only updates.

The ledger (phase0/ledger_all_freezes.csv) has one row per twin frozen forecast. A row's class is assigned once,
the first time a post-print run finds its print; rows already classified are never rewritten.
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from .provenance import ROOT

TWIN = Path.home() / "Claude/digital-twin"
LEDGER = ROOT / "phase0" / "ledger_all_freezes.csv"
FROZEN = ROOT / "prereg" / "frozen"
MANIFESTS = ROOT / "prereg" / "manifests"
OTS_STATUS = ROOT / "prereg" / "ots_status.json"
UNCLASSIFIED = "NOT REPORTED / NO SEC FILER"
CLASSES = ("PRE-PRINT (verified)", "PRE-PRINT (git only)", "PRE-PRINT (file-time only)", "POST-PRINT")


def _utc(ts) -> str:
    return pd.Timestamp(ts).tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ") if pd.Timestamp(ts).tzinfo else \
        pd.Timestamp(ts).tz_localize("UTC").strftime("%Y-%m-%dT%H:%M:%SZ")


def _git(repo: Path, *args) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True).stdout.strip()


def git_first_commit(repo: Path, rel: str, sha256: str) -> str | None:
    """UTC time of the earliest commit in `repo` whose blob at `rel` has exactly this content."""
    if not (repo / ".git").exists():
        return None
    for line in reversed(_git(repo, "log", "--format=%H|%cI", "--", rel).splitlines()):
        h, t = line.split("|")
        blob = subprocess.run(["git", "-C", str(repo), "show", f"{h}:{rel}"], capture_output=True).stdout
        if blob and hashlib.sha256(blob).hexdigest() == sha256:
            return _utc(datetime.fromisoformat(t))
    return None


def manifests() -> list[tuple[Path, dict]]:
    return [(p, json.loads(p.read_text())) for p in sorted(MANIFESTS.glob("*.json"))]


def ots_evidence(sha256: str) -> tuple[str | None, str | None]:
    """Earliest verified OTS evidence time for a file hash, from prereg/ots_status.json (written by postprint)."""
    st = json.loads(OTS_STATUS.read_text()) if OTS_STATUS.exists() else {}
    best = None
    for p, m in manifests():
        if any(f["sha256"] == sha256 for f in m["files"]):
            s = st.get(p.name, {})
            if s.get("status") == "VERIFIED" and (best is None or s["evidence_utc"] < best[0]):
                best = (s["evidence_utc"], f"ots:{p.name}@block{s['height']}")
    return best if best else (None, None)


def classify(print_utc: str, verified: str | None, git: str | None, filetime: str | None) -> tuple[str, str | None]:
    """Strongest class whose evidence predates the print (R1, R10). Returns (class, evidence time)."""
    for cls, t in (("PRE-PRINT (verified)", verified), ("PRE-PRINT (git only)", git), ("PRE-PRINT (file-time only)", filetime)):
        if t and t < print_utc:
            return cls, t
    times = [t for t in (verified, git, filetime) if t]
    return "POST-PRINT", min(times) if times else None


def evidence_for(row: dict) -> dict:
    """Collect every kind of evidence for one ledger row (twin-relative `file`)."""
    name = Path(row["file"]).name
    v, vsrc = ots_evidence(row["sha256"])
    gits = [t for t in (git_first_commit(TWIN, row["file"], row["sha256"]),
                        git_first_commit(ROOT, f"prereg/frozen/{name}", row["sha256"])) if t]
    ft = row.get("fs_birth_utc") or None
    return {"verified": v, "verified_source": vsrc, "git": min(gits) if gits else None, "filetime": ft}


def new_row(path: Path) -> dict | None:
    """A ledger row for a twin frozen file not yet in the ledger (same columns as phase0/build_ledger.py)."""
    try:
        d = json.loads(path.read_text())
    except Exception:
        return None
    if not isinstance(d, dict) or "targets" not in d or "quarter" not in d:
        return None
    st = os.stat(path)
    iso = lambda ts: datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")  # noqa: E731
    return {"file": f"data/forecasts/{path.name}", "entity": d["entity"], "quarter": d["quarter"], "run_id": d.get("run_id"),
            "structure": d.get("note", ""), "frozen_at_self": d.get("frozen_at"), "targets": ";".join(d["targets"]),
            "has_eps": any(k.startswith("eps") or k == "epads" for k in d["targets"]),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "fs_birth_utc": iso(getattr(st, "st_birthtime", st.st_mtime)), "fs_mtime_utc": iso(st.st_mtime),
            "class": UNCLASSIFIED}


def load() -> pd.DataFrame:
    return pd.read_csv(LEDGER, dtype=str, keep_default_na=False)


def save(new: pd.DataFrame, old: pd.DataFrame | None = None) -> None:
    """Append-only write: every row of `old` with a class other than UNCLASSIFIED must be unchanged in `new`."""
    old = load() if old is None else old
    check_append_only(old, new)
    new.to_csv(LEDGER, index=False, quoting=csv.QUOTE_MINIMAL)


def check_append_only(old: pd.DataFrame, new: pd.DataFrame) -> None:
    o = old[old["class"] != UNCLASSIFIED].set_index("file")
    n = new.set_index("file")
    missing = set(o.index) - set(n.index)
    if missing:
        raise RuntimeError(f"ledger rows removed: {sorted(missing)[:3]}")
    for f, r in o.iterrows():
        for c in o.columns:
            if str(n.at[f, c]) != str(r[c]):
                raise RuntimeError(f"ledger row {f} column {c} would change ({r[c]!r} -> {n.at[f, c]!r}): classes are final (R10)")
