"""Score the Phase 3 backtests with the Phase 2 engine (same baselines, same metrics; R5 scope).
Every row is labelled BACKTEST; the live ledger is never touched. Also writes the hindsight register."""
from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd
import yaml

from . import score
from .backtest import OUT as BT, TWIN
from .universe import FLAGSHIP

SCORED = {"revenue"} | {m for d in FLAGSHIP.values() for m in d.values()}


def universe() -> pd.DataFrame:
    rows = []
    for p in sorted(BT.glob("*_????-??-??.json")):
        rec = json.loads(p.read_text())
        if "skipped" in rec:
            continue
        frozen = pd.Timestamp(rec["as_of"] + " 23:59", tz="America/New_York").tz_convert("UTC")
        for metric, t in rec["targets"].items():
            if "missing" in t:
                continue
            rows.append({"file": f"BACKTEST:{rec['entity']}_{rec['quarter']}", "entity": rec["entity"], "quarter": rec["quarter"],
                         "evidence_class": "BACKTEST", "official": True, "headline": False,
                         "role": "scored" if metric in SCORED else "attribution_only", "metric": metric,
                         "target_key": metric, "frozen_at": frozen, "p10": t["p10"], "p50": t["p50"], "p90": t["p90"],
                         "samples": t["samples"], "sha256": None})
    return pd.DataFrame(rows)


DATE_PAT = re.compile(r"\b(?:Q([1-4])\s?'?(\d{2,4})|(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.? (\d{4})|(\d{1,2}) "
                      r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* (\d{2,4})|(20[12]\d)-(\d{2})-(\d{2}))")
MON = {m: i + 1 for i, m in enumerate(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])}


def _dates(text: str):
    out = []
    for m in DATE_PAT.finditer(text):
        g = m.groups()
        try:
            if g[0]:
                y = int(g[1]) + (2000 if len(g[1]) == 2 else 0)
                out.append(pd.Timestamp(y, 3 * int(g[0]), 1) + pd.offsets.MonthEnd(0))
            elif g[2]:
                out.append(pd.Timestamp(int(g[3]), MON[g[2]], 1))
            elif g[4]:
                y = int(g[6]) + (2000 if len(g[6]) == 2 else 0)
                out.append(pd.Timestamp(y, MON[g[5]], int(g[4])))
            elif g[7]:
                out.append(pd.Timestamp(int(g[7]), int(g[8]), int(g[9])))
        except ValueError:
            continue
    return out


def hindsight_register(first_as_of="2025-01-22") -> pd.DataFrame:
    """Ontology objects of the flagship twins whose text cites a dated fact after the earliest backtest as-of.
    Crude (date mentions in descriptions/rationales/priors), deliberately over-inclusive."""
    rows = []
    for ent in ("META", "GOOGL", "DASH"):
        for f in sorted((TWIN / "ontology" / "companies" / ent).glob("*.yaml")):
            doc = yaml.safe_load(f.read_text()) or {}
            for section in ("nodes", "edges", "objects", "leaves"):
                for o in doc.get(section, []) or []:
                    txt = json.dumps(o, default=str)
                    ds = [d for d in _dates(txt) if d > pd.Timestamp(first_as_of)]
                    if ds:
                        rows.append({"entity": ent, "file": f.name, "object": o.get("id") or o.get("leaf"),
                                     "latest_date_cited": max(ds).date(), "n_dates_after_first_as_of": len(ds),
                                     "excerpt": (o.get("description") or o.get("rationale") or "")[:220]})
    return pd.DataFrame(rows).sort_values(["entity", "latest_date_cited"], ascending=[True, False])


def main():
    u = universe()
    sets = {"backtest_all": lambda d: d["official"],
            **{f"backtest_{e}": (lambda e: (lambda d: d["entity"] == e))(e) for e in ("META", "GOOGL", "DASH")}}
    df, s = score.run(u, suffix="_backtest", sets=sets)
    score.attribution(u, suffix="_backtest")
    hr = hindsight_register()
    hr.to_csv(score.OUT / "hindsight_register.csv", index=False)
    for k, v in s.items():
        x = v["all"]
        print(k, x["n_forecasts"], {b: (y["n"], y["beats"], y["loses"], None if y["skill_pooled"] is None else round(y["skill_pooled"], 2))
                                    for b, y in x["point"].items()}, "cov80", x["distribution"]["coverage80"],
              "cov50", x["distribution"]["coverage50"], "dir", x["direction"]["hits"], "/", x["direction"]["n"])
    print("hindsight register objects:", len(hr))


if __name__ == "__main__":
    main()
