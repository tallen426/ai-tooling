"""Point-in-time public consensus from Wayback captures made BEFORE each print.

Priority (fixed before scoring, never chosen per quarter):
  1. Yahoo Finance analysis page: revenue + EPS average estimate and analyst count for "Current Qtr. (Mon YYYY)".
  2. WSJ research & ratings: EPS "Qn YYYY Estimate Trends  Current: $x" (calendar fiscal years only).
A capture qualifies only if it was made after the previous quarter's print (so "current quarter" is the target
quarter), before this quarter's print, and its quarter label matches the target quarter. Otherwise the
quarter/metric is recorded as MISSING. Nothing is substituted or interpolated.
"""
from __future__ import annotations

import re
import time
from datetime import datetime, timezone

import pandas as pd

from .earnings import text_of
from .provenance import ROOT
from .wayback import PAGES, cdx, fetch_snapshot

WH = ROOT / "data" / "warehouse"
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
CAL_FY = {"META", "GOOGL", "DASH", "ABNB", "AMZN", "APP", "BKNG", "CART", "EXPE", "MELI", "NFLX", "PINS",
          "RBLX", "RDDT", "SHOP", "TOST", "TTD", "U", "UBER"}


def _num(s: str):
    s = s.strip().replace(",", "")
    mult = {"T": 1e12, "B": 1e9, "M": 1e6, "k": 1e3}.get(s[-1:], 1)
    try:
        return float(s.rstrip("TBMk")) * mult
    except ValueError:
        return None


def parse_yahoo(text: str, qend: pd.Timestamp) -> dict:
    out = {}
    label = f"Current Qtr. ({MON[qend.month - 1]} {qend.year})"
    for metric, head in (("revenue", "Revenue Estimate"), ("eps", "Earnings Estimate")):
        i = text.find(head)
        if i < 0:
            continue
        seg = text[i:i + 900]
        if label not in seg:
            out[metric] = {"status": "LABEL_MISMATCH", "label_seen": (re.search(r"Current Qtr\. \(([^)]+)\)", seg) or [None, None])[1]}
            continue
        n = re.search(r"No\. of Analysts\s+(\d+)", seg)
        a = re.search(r"Avg\. Estimate\s+(-?[\d.,]+[TBMk]?)", seg)
        if a:
            out[metric] = {"status": "OK", "value": _num(a.group(1)), "n_analysts": int(n.group(1)) if n else None}
    return out


def parse_wsj(text: str, qend: pd.Timestamp) -> dict:
    q = (qend.month - 1) // 3 + 1
    m = re.search(rf"Q{q} {qend.year} Estimate Trends Current:\s*\$\s*(-?[\d.]+)", text)
    return {"eps": {"status": "OK", "value": float(m.group(1)), "n_analysts": None}} if m else {}


PARSERS = {"yahoo_analysis": parse_yahoo, "wsj_research": parse_wsj}


def build(tickers=None, since_q="2024-09-30"):
    ev = pd.read_parquet(WH / "earnings_events.parquet").sort_values(["ticker", "print_utc"])
    if tickers:
        ev = ev[ev["ticker"].isin(tickers)]
    rows, fetch_failed = [], []
    part = WH / "consensus_parts"
    part.mkdir(exist_ok=True)
    for t, g in ev.groupby("ticker"):
        if (part / f"{t}.parquet").exists() and not tickers:
            rows.extend(pd.read_parquet(part / f"{t}.parquet").to_dict("records"))
            continue
        g = g.reset_index(drop=True)
        caps = {}
        for page in PARSERS:
            if page == "wsj_research" and t not in CAL_FY:
                caps[page] = []
                continue
            try:
                caps[page] = cdx(PAGES[page].format(T=t, t=t.lower()), "20240601", "20261231")
            except RuntimeError as e:
                print(t, page, "CDX FAILED", e, flush=True)
                caps[page] = None
            time.sleep(1.5)
        for i, e in g.iterrows():
            if e["quarter_end"] < since_q or i == 0:
                continue
            lo, hi = g.loc[i - 1, "print_utc"], e["print_utc"]
            qend = pd.Timestamp(e["quarter_end"])
            got = {}
            for page, parser in PARSERS.items():
                if caps[page] is None:
                    continue
                window = [c for c in caps[page]
                          if lo < datetime.strptime(c[0], "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc) < hi]
                # latest capture first; fall back to earlier ones in the window if the latest fails to parse
                for ts, orig in list(reversed(window))[:5]:
                    try:
                        p = fetch_snapshot(t, page, ts, orig)
                    except Exception as ex:  # recorded, never silently dropped
                        fetch_failed.append({"ticker": t, "quarter_end": e["quarter_end"], "page": page, "ts": ts,
                                             "error": type(ex).__name__})
                        continue
                    parsed = parser(re.sub(r"\s+", " ", text_of(p)), qend)
                    ok = {k: v for k, v in parsed.items() if v.get("status") == "OK" and (page, k) not in got}
                    for k, v in ok.items():
                        cap = datetime.strptime(ts, "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc)
                        got[(page, k)] = {**v, "page": page, "snapshot_ts": cap,
                                  "snapshot_url": f"https://web.archive.org/web/{ts}/{orig}",
                                  "hours_before_print": round((hi - cap).total_seconds() / 3600, 1),
                                  "raw_path": str(p.relative_to(ROOT))}
                    if all((page, k) in got for k in ("revenue", "eps") if not (page == "wsj_research" and k == "revenue")):
                        break
            for metric in ("revenue", "eps"):
                base = {"ticker": t, "quarter_end": e["quarter_end"], "print_utc": hi, "metric": metric}
                found = [got[(pg, metric)] for pg in PARSERS if (pg, metric) in got]  # PARSERS order = priority
                if not found:
                    failed_here = any(f["ticker"] == t and f["quarter_end"] == e["quarter_end"] for f in fetch_failed)
                    rows.append({**base, "status": "FETCH_FAILED" if failed_here else "MISSING", "primary": True})
                for j, v in enumerate(found):
                    rows.append({**base, **v, "status": "OK", "primary": j == 0,
                                 "stale_gt_30d": v["hours_before_print"] > 720})
        pd.DataFrame([r for r in rows if r["ticker"] == t]).to_parquet(part / f"{t}.parquet", index=False)
        print(t, sum(1 for r in rows if r["ticker"] == t and r["status"] == "OK"), "/",
              sum(1 for r in rows if r["ticker"] == t), flush=True)
    df = pd.DataFrame(rows)
    df.to_parquet(WH / "consensus.parquet", index=False)
    pd.DataFrame(fetch_failed).to_csv(WH / "consensus_fetch_failed.csv", index=False)
    return df


if __name__ == "__main__":
    import sys
    build(sys.argv[1:] or None)
