"""Flagship external drivers, each stamped with the time it became public (known_at).

GOOGL  paid clicks / CPC / impressions / CPI change, TAC rate (10-Q/10-K MD&A text); Cloud revenue backlog
       (XBRL RPO, Google Cloud member) vs capex (XBRL PaymentsToAcquirePropertyPlantAndEquipment, YTD);
       PPI search & textual advertising sales (ALFRED vintages).
META   DAP, ad impressions growth, average price per ad growth (Ex-99.1); capex (XBRL);
       PPI display & other advertising sales (ALFRED vintages).
DASH   BLS CPI food away from home (ALFRED, in macro.py); search-interest proxy = English Wikipedia pageviews
       for DoorDash / Uber Eats / Instacart (Wikimedia REST API, monthly, user agent only).
       App download/usage panels: no free point-in-time source exists -> recorded as MISSING, not substituted.
"""
from __future__ import annotations

import re

import pandas as pd

from .earnings import text_of
from .edgar import instance_path, parse_instance, submissions
from .macro import as_of_dates, vintage
from .provenance import ROOT, fetch

WH = ROOT / "data" / "warehouse"
CIK = {"GOOGL": 1652044, "META": 1326801, "DASH": 1792789}
PCT = r"\(?(-?\d+(?:\.\d+)?)\)?\s?%"


def _pct(s: str) -> float:
    v = float(re.sub(r"[()%\s]", "", s))
    return -v if "(" in s else v


def _primary_docs(ticker, since="2023-01-01"):
    s = submissions(ticker, CIK[ticker])
    s = s[s["form"].isin(["10-Q", "10-K"]) & (s["filed"] >= since)]
    for _, r in s.iterrows():
        folder = r["accession"].replace("-", "")
        p = fetch(r["url"], source="edgar.primary_doc", as_of=r["accession"],
                  relpath=f"edgar/filings/{ticker}/{folder}/{r['url'].split('/')[-1]}")
        yield r, re.sub(r"\s+", " ", text_of(p))


def googl_text_kpis() -> pd.DataFrame:
    rows = []
    pat = {
        "paid_clicks_yoy": rf"Paid clicks change\s+{PCT}",
        "cpc_yoy": rf"Cost-per-click change\s+{PCT}",
        "network_impressions_yoy": rf"Impressions change\s+{PCT}",
        "cpi_yoy": rf"Cost-per-impression change\s+{PCT}",
    }
    for r, t in _primary_docs("GOOGL"):
        base = {"ticker": "GOOGL", "period_end": r["report_date"], "known_at": r["accepted_utc"], "form": r["form"],
                "accession": r["accession"], "source_url": r["url"]}
        for k, rx in pat.items():
            m = re.search(rx.replace(PCT, r"(\(?-?\d+(?:\.\d+)?\)?\s?%)"), t)
            if m:  # first column = three months ended (10-K: full year)
                rows.append({**base, "driver": k, "value": _pct(m.group(1)), "unit": "pct_yoy",
                             "basis": "FY" if r["form"] == "10-K" else "3M", "quote": t[m.start(): m.end() + 40]})
        m = re.search(r"TAC rate (?:increased|decreased|remained)[^.]*?from ([\d.]+)% to ([\d.]+)% from the three months", t)
        if m:
            rows.append({**base, "driver": "tac_rate", "value": float(m.group(2)), "unit": "pct",
                         "basis": "3M", "quote": m.group(0)[:200]})
        m = re.search(r"\$ ?([\d.]+) billion of remaining performance obligations[^,]*, of which \$ ?([\d.]+) billion related to Google Cloud", t)
        if m:
            rows.append({**base, "driver": "cloud_backlog", "value": float(m.group(2)) * 1e9, "unit": "usd",
                         "basis": "instant", "quote": m.group(0)[:220]})
    return pd.DataFrame(rows)


def meta_text_kpis() -> pd.DataFrame:
    ev = pd.read_parquet(WH / "earnings_events.parquet")
    rows = []
    for _, e in ev[ev["ticker"] == "META"].iterrows():
        t = re.sub(r"\s+", " ", text_of(ROOT / e["ex99_path"]))
        base = {"ticker": "META", "period_end": e["quarter_end"], "known_at": e["print_utc"], "form": e["form"],
                "accession": e["accession"], "source_url": e["ex99_url"]}
        for k, rx, unit in [
            ("dap", r"DAP was ([\d.]+) billion on average", "people_bn"),
            ("ad_impressions_yoy", r"Ad impressions delivered across our Family of Apps (increased|decreased) by ([\d.]+)%", "pct_yoy"),
            ("price_per_ad_yoy", r"Average price per ad (increased|decreased) by ([\d.]+)%", "pct_yoy"),
        ]:
            m = re.search(rx, t)
            if m:
                v = float(m.group(1)) if k == "dap" else float(m.group(2)) * (-1 if m.group(1) == "decreased" else 1)
                rows.append({**base, "driver": k, "value": v, "unit": unit, "basis": "3M", "quote": m.group(0)})
    return pd.DataFrame(rows)


def xbrl_drivers() -> pd.DataFrame:
    rows = []
    want = {"GOOGL": [("capex_ytd", "us-gaap:PaymentsToAcquirePropertyPlantAndEquipment", ""),
                      ("total_rpo", "us-gaap:RevenueRemainingPerformanceObligation", ""),
                      ("cloud_rpo", "us-gaap:RevenueRemainingPerformanceObligation",
                       "us-gaap:StatementBusinessSegmentsAxis=goog:GoogleCloudMember")],
            "META": [("capex_ytd", "us-gaap:PaymentsToAcquirePropertyPlantAndEquipment", "")]}
    for t, specs in want.items():
        s = submissions(t, CIK[t])
        s = s[s["form"].isin(["10-Q", "10-K"]) & (s["filed"] >= "2023-01-01")]
        for _, r in s.iterrows():
            f = parse_instance(str(instance_path(t, CIK[t], r["accession"])))
            for name, concept, dims in specs:
                x = f[(f["concept"] == concept) & (f["dims"] == dims) & f["period"].str.endswith(r["report_date"])]
                for _, fx in x.iterrows():
                    rows.append({"ticker": t, "driver": name, "period_end": r["report_date"], "period": fx["period"],
                                 "value": fx["val"], "unit": "usd", "known_at": r["accepted_utc"], "form": r["form"],
                                 "accession": r["accession"], "source_url": r["url"], "basis": "xbrl"})
    return pd.DataFrame(rows)


def wiki_pageviews(articles=("DoorDash", "Uber_Eats", "Instacart"), start="20220101", end=None) -> pd.DataFrame:
    end = end or pd.Timestamp.now().strftime("%Y%m01")
    rows = []
    for a in articles:
        url = (f"https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/all-access/user/"
               f"{a}/monthly/{start}/{end}")
        p = fetch(url, source="wikimedia.pageviews", as_of=end, relpath=f"wikimedia/{a}_{start}_{end}.json")
        import json
        for it in json.loads(p.read_text())["items"]:
            month = pd.Timestamp(it["timestamp"][:8])
            rows.append({"ticker": "DASH", "driver": f"wiki_views_{a.lower()}", "period_end": (month + pd.offsets.MonthEnd(0)).strftime("%Y-%m-%d"),
                         "value": it["views"], "unit": "views",
                         # monthly pageviews are available within ~1 day of month end
                         "known_at": (month + pd.offsets.MonthEnd(0) + pd.Timedelta(days=2)).tz_localize("UTC"),
                         "source_url": url, "basis": "month"})
    df = pd.DataFrame(rows)
    # only complete months that were public before now (no future known_at)
    return df[df["known_at"] <= pd.Timestamp.now(tz="UTC")]


def ppi_vintages() -> pd.DataFrame:
    out = []
    for sid, t in (("PCU519130519130101", "GOOGL"), ("PCU519130519130102", "META")):
        for d in as_of_dates():
            v = vintage(sid, d)
            v["ticker"] = t
            out.append(v)
    return pd.concat(out, ignore_index=True)


def build():
    parts = {"googl_text": googl_text_kpis(), "meta_text": meta_text_kpis(), "xbrl": xbrl_drivers(), "wiki": wiki_pageviews()}
    df = pd.concat(parts.values(), ignore_index=True)
    df["known_at"] = pd.to_datetime(df["known_at"], utc=True)
    df.to_parquet(WH / "flagship_drivers.parquet", index=False)
    ppi = ppi_vintages()
    ppi.to_parquet(WH / "ppi_ad_vintages.parquet", index=False)
    print(df.groupby(["ticker", "driver"]).agg(n=("value", "size"), first=("period_end", "min"), last=("period_end", "max")).to_string())
    print("PPI vintage rows:", len(ppi))
    missing = pd.DataFrame([{"ticker": "DASH", "driver": "app_downloads_mau_panel", "status": "MISSING",
                             "reason": "no free point-in-time source (Sensor Tower/data.ai are vendor data)"},
                            {"ticker": "META", "driver": "app_usage_panel", "status": "MISSING",
                             "reason": "no free point-in-time source"}])
    missing.to_csv(WH / "flagship_drivers_missing.csv", index=False)


if __name__ == "__main__":
    build()
