"""Phase 3: walk-forward backtest of the flagship twins (rule R8 in DECISIONS.md).

    uv run --group twin python -m fsite.backtest META 2026-09-30     # one point (one process per point)
    uv run --group twin python -m fsite.backtest all                 # every missing point, each in a subprocess

Each point re-estimates the twin on a GUARDED snapshot as of (print date - 7 days):
  * the store's known_at is not trusted for reported/derived company data: effective known_at =
    max(stored known_at, EDGAR print time of that quarter). Rows failing it are removed and counted.
  * every row the estimator actually reads is logged; the leakage tests (tests/test_backtest_leakage.py) fail
    if any logged row post-dates the as-of date.
Output: data/backtests/<entity>_<quarter>.json (quantiles, 1,000 posterior samples per target, the consumed-row
log summary, removed rows) - BACKTEST, never mixed with the live ledger.
"""
from __future__ import annotations

import datetime as dt
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TWIN = Path.home() / "Claude/digital-twin"
OUT = ROOT / "data" / "backtests"
WH = ROOT / "data" / "warehouse"
QUARTERS = ["2024-12-31", "2025-03-31", "2025-06-30", "2025-09-30", "2025-12-31", "2026-03-31", "2026-06-30", "2026-09-30"]
FLAGS = ["META", "GOOGL", "DASH"]
GRAPH = "g-7d71da5b6bc7"
# our metric -> twin leaf (or list of leaves summed per posterior draw)
TARGETS = {
    "META": {"revenue": "revenue.total", "ad_revenue": ["ad_rev.us_canada", "ad_rev.europe", "ad_rev.apac", "ad_rev.row"],
             "dap": "dap", "other_revenue": ["other_rev.us_canada", "other_rev.europe", "other_rev.apac", "other_rev.row"]},
    "GOOGL": {"revenue": "revenue.total", "search_revenue": "revenue.search", "youtube_revenue": "revenue.youtube",
              "cloud_revenue": "revenue.cloud", "capex": "capex.total"},
    "DASH": {"revenue": "revenue.total", "orders": "orders.total", "marketplace_gov": "gov.marketplace",
             "adj_ebitda": "adj_ebitda", "gov_per_order": "gov_per_total_order", "net_revenue_margin": "nrm"},
}


def as_of_for(entity: str, quarter: str) -> tuple[dt.date, pd.Timestamp]:
    ev = pd.read_parquet(WH / "earnings_events.parquet")
    e = ev[(ev["ticker"] == entity) & (ev["quarter_end"] == quarter)].iloc[0]
    p = pd.Timestamp(e["print_utc"]).tz_convert("America/New_York")
    return (p - pd.Timedelta(days=7)).date(), pd.Timestamp(e["print_utc"])


# Release-disclosed exogenous series: a value exists only once the release is out, whatever obs_kind says.
RELEASE_DISCLOSED = {"evidence_meta_legal"}
# Ontology-stated assumptions for those nodes in quarters not yet released (META ai_spend.yaml legal_disclosed:
# "Future quarters are an ASSUMPTION (0) unless a scenario sets them").
ONTOLOGY_ASSUMPTION = {("META", "legal_disclosed", "evidence_meta_legal"): 0.0}


class GuardedSnapshot:
    """Wraps twin.store.Snapshot: applies the EDGAR print-time clamp and logs every row returned."""

    def __init__(self, snap, prints: pd.DataFrame):
        self._snap, self.as_of, self.store = snap, snap.as_of, snap.store
        self.prints = prints  # ticker, quarter_end(date), print_utc
        self.log: list[pd.DataFrame] = []
        self.removed: list[pd.DataFrame] = []

    def latest(self, entity=None, leaf=None, source_id=None):
        df = self._snap.latest(entity, leaf, source_id)
        if df.empty:
            return df
        df = df.copy()
        df["effective_known_at"] = pd.to_datetime(df["known_at"])
        hard = df["obs_kind"].isin(["reported", "derived"]) | df["source_id"].isin(RELEASE_DISCLOSED)
        keys = df[hard][["entity", "period_end"]].assign(period_end=lambda x: pd.to_datetime(x["period_end"]))
        m = keys.merge(
            self.prints, left_on=["entity", "period_end"], right_on=["ticker", "quarter_end"], how="left")
        pr = pd.to_datetime(m["print_utc"], utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize()
        eff = np.maximum(pd.to_datetime(df.loc[hard, "known_at"]).values.astype("datetime64[ns]"),
                         pr.fillna(pd.Timestamp("1900-01-01")).values.astype("datetime64[ns]"))
        df.loc[hard, "effective_known_at"] = eff
        bad = df["effective_known_at"] > pd.Timestamp(self.as_of)
        if bad.any():
            self.removed.append(df[bad])
        df = df[~bad]
        df["assumption"] = False
        key = (entity, leaf, source_id)
        if key in ONTOLOGY_ASSUMPTION and len(df):
            last = max(pd.Timestamp(x) for x in df["period_end"])
            fill, q = [], last
            while q <= pd.Timestamp(self.as_of) + pd.offsets.QuarterEnd(3):
                q = q + pd.offsets.QuarterEnd(1)
                fill.append(q)
            add = pd.DataFrame([{**df.iloc[-1].to_dict(), "period_start": (x - pd.offsets.QuarterBegin(1, startingMonth=1)).date(),
                                 "period_end": x.date(), "known_at": self.as_of, "effective_known_at": pd.Timestamp(self.as_of),
                                 "value": ONTOLOGY_ASSUMPTION[key], "obs_kind": "soft", "assumption": True} for x in fill])
            df = pd.concat([df, add], ignore_index=True)
        self.log.append(df[["entity", "leaf", "period_end", "known_at", "effective_known_at", "obs_kind", "source_id", "value", "assumption"]])
        return df.drop(columns=["effective_known_at", "assumption"])

    def series(self, entity, leaf, source_id=None):
        return {r.period_end: r.value for r in self.latest(entity, leaf, source_id).itertuples()}


def run_point(entity: str, quarter: str, steps=15000, restarts=2, samples=1000, seed=0) -> dict:
    sys.path.insert(0, str(TWIN))
    import os
    os.chdir(TWIN)
    from twin.__main__ import cfg
    from twin.estimate.compile import compile_spec
    from twin.estimate.run import run
    from twin.ontology.graph import Graph
    from twin.store import Store
    c = cfg()
    g = Graph(c["ontology_dir"])
    assert g.version() == GRAPH, f"graph changed: {g.version()} != {GRAPH} (R8 fixes the graph)"
    store = Store(c["store_dir"])
    as_of, print_utc = as_of_for(entity, quarter)
    ev = pd.read_parquet(WH / "earnings_events.parquet")
    prints = ev[["ticker", "quarter_end", "print_utc"]].copy()
    prints["quarter_end"] = pd.to_datetime(prints["quarter_end"])
    snap = GuardedSnapshot(store.snapshot(as_of.isoformat()), prints)
    fqs = c.get("first_quarter", {}).get(entity)  # DASH uses the estimator default grid start
    fq = dt.date.fromisoformat(str(fqs)) if fqs else None
    t0 = time.time()
    spec = compile_spec(g, snap, entity, first_quarter=fq)
    qe = dt.date.fromisoformat(quarter)
    rec = {"entity": entity, "quarter": quarter, "as_of": str(as_of), "print_utc": str(print_utc), "graph": GRAPH,
           "label": "BACKTEST", "seed": seed, "steps": steps, "restarts": restarts}
    if qe not in spec.quarters or qe <= spec.last_reported:
        rec["skipped"] = f"grid ends {spec.quarters[-1]}, last reported {spec.last_reported}"
        return rec
    t = spec.quarters.index(qe)
    out = run(spec, method="svi", steps=steps, restarts=restarts, samples=samples, chains=1, seed=seed)
    post = out["post"]
    targets = {}
    for metric, leaf in TARGETS[entity].items():
        leaves = leaf if isinstance(leaf, list) else [leaf]
        sites = [f"{entity}__{l.replace('.', '_')}" for l in leaves]
        if not all(s in post for s in sites):
            targets[metric] = {"missing": f"site not in posterior: {[s for s in sites if s not in post]}"}
            continue
        x = sum(np.asarray(post[s])[:, t] for s in sites)
        targets[metric] = {"p10": float(np.quantile(x, .1)), "p50": float(np.median(x)), "p90": float(np.quantile(x, .9)),
                           "samples": [round(float(v), 6) for v in x]}
    log = pd.concat(snap.log, ignore_index=True) if snap.log else pd.DataFrame()
    removed = pd.concat(snap.removed, ignore_index=True) if snap.removed else pd.DataFrame()
    rec.update({
        "seconds": round(time.time() - t0, 1), "restart_losses": out["info"].get("restart_losses"),
        "n_obs": spec.obs_count, "targets": targets,
        "consumed": {"rows": int(len(log)), "max_effective_known_at": str(log["effective_known_at"].max()) if len(log) else None,
                     "by_kind": log["obs_kind"].value_counts().to_dict() if len(log) else {},
                     "by_source": log["source_id"].value_counts().head(25).to_dict() if len(log) else {}},
        "removed_by_print_clamp": {"rows": int(len(removed)),
                                   "examples": removed[["entity", "leaf", "period_end", "known_at"]].astype(str).head(15).to_dict("records") if len(removed) else []},
    })
    # full consumed-row log for the leakage tests
    OUT.mkdir(parents=True, exist_ok=True)
    log.astype({"period_end": str, "known_at": str, "effective_known_at": str}).to_parquet(OUT / f"{entity}_{quarter}_consumed.parquet", index=False)
    return rec


def main(argv):
    OUT.mkdir(parents=True, exist_ok=True)
    if argv[0] == "all":
        who = argv[1:] or FLAGS
        todo = [(e, q) for e in who for q in QUARTERS if not (OUT / f"{e}_{q}.json").exists()]
        for e, q in todo:
            print(f"== {e} {q}", flush=True)
            r = subprocess.run([sys.executable, "-m", "fsite.backtest", e, q], cwd=ROOT)
            if r.returncode:
                print(f"   FAILED {e} {q} (exit {r.returncode})", flush=True)
        return
    e, q = argv[0], argv[1]
    rec = run_point(e, q)
    (OUT / f"{e}_{q}.json").write_text(json.dumps(rec, default=str))
    print(e, q, rec.get("skipped") or {k: (v.get("p50") if isinstance(v, dict) else v) for k, v in rec["targets"].items()},
          rec.get("seconds"), "removed:", rec.get("removed_by_print_clamp", {}).get("rows"), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
