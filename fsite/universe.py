"""Scoring universe: frozen forecasts for reported quarters, with the R1/R2/R5/R6 rules applied.

Output columns: file, entity, quarter, evidence_class, official, headline, metric, target_key, p10, p50, p90, frozen_at.
  official  = last freeze in the strongest evidence class before the print (R2)
  headline  = official AND class in {verified, git only} (R1)
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd

from .provenance import ROOT

TWIN = Path.home() / "Claude/digital-twin"
STRENGTH = {"PRE-PRINT (verified)": 3, "PRE-PRINT (git only)": 2, "PRE-PRINT (file-time only)": 1}
EXCLUDED = {"BABA"}  # R6

# R5: target key -> canonical metric (per entity). Keys not listed are not scored.
GAAP_EPS = {"eps_diluted", "eps_d", "eps_cont"}
REVENUE = {"revenue.total", "revenue"}
FLAGSHIP = {
    "META": {"ad_rev.total": "ad_revenue", "dap": "dap"},
    "GOOGL": {"revenue.search": "search_revenue", "revenue.cloud": "cloud_revenue", "capex.total": "capex"},
    "DASH": {"orders.total": "orders", "gov.marketplace": "marketplace_gov", "adj_ebitda": "adj_ebitda"},
}
# Attribution drivers (not scored as metrics in their own right)
ATTRIB = {"META": {"other_rev.total": "other_revenue"}, "GOOGL": {"revenue.youtube": "youtube_revenue"},
          "DASH": {"gov_per_total_order": "gov_per_order", "nrm": "net_revenue_margin"}}


def canonical(entity: str, key: str):
    if key in REVENUE:
        return "revenue", "scored"
    if key in GAAP_EPS:
        return "eps_diluted", "scored"
    if key in FLAGSHIP.get(entity, {}):
        return FLAGSHIP[entity][key], "scored"
    if key in ATTRIB.get(entity, {}):
        return ATTRIB[entity][key], "attribution_only"
    return None, None


def build() -> pd.DataFrame:
    led = pd.read_csv(ROOT / "phase0" / "ledger_all_freezes.csv")
    led = led[led["class"].isin(STRENGTH) & ~led["entity"].isin(EXCLUDED)].copy()
    led["strength"] = led["class"].map(STRENGTH)
    led["frozen_at"] = pd.to_datetime(led["frozen_at_self"], utc=True)
    best = led.groupby(["entity", "quarter"])["strength"].transform("max")
    led["official"] = False
    cand = led[led["strength"] == best].sort_values("frozen_at")
    led.loc[cand.groupby(["entity", "quarter"]).tail(1).index, "official"] = True
    led["headline"] = led["official"] & (led["strength"] >= 2)
    rows = []
    for _, r in led.iterrows():
        local = ROOT / "prereg" / "frozen" / Path(r["file"]).name  # byte-identical copy (R10), lets CI run without the twin
        raw = (local if local.exists() else TWIN / r["file"]).read_bytes()
        if hashlib.sha256(raw).hexdigest() != r["sha256"]:
            raise RuntimeError(f"{r['file']}: content differs from the ledger hash")
        d = json.loads(raw)
        for key, q in d["targets"].items():
            metric, role = canonical(r["entity"], key)
            if metric is None:
                continue
            rows.append({"file": r["file"], "entity": r["entity"], "quarter": r["quarter"],
                         "evidence_class": r["class"], "official": r["official"], "headline": r["headline"],
                         "role": role, "metric": metric, "target_key": key, "frozen_at": r["frozen_at"],
                         "p10": q["p10"], "p50": q["p50"], "p90": q["p90"], "sha256": r["sha256"]})
    return pd.DataFrame(rows)


if __name__ == "__main__":
    u = build()
    u.to_parquet(ROOT / "data" / "warehouse" / "universe.parquet", index=False)
    s = u[u["role"] == "scored"]
    print(s.groupby(["headline", "entity"])["metric"].apply(lambda x: sorted(set(x))).to_string())
