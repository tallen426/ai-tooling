"""Actuals as first reported, from primary sources, with known_at (when the figure became public).

XBRL metrics: taken from the 10-Q/10-K for that period (as first reported). Q4 of flow metrics = FY (10-K)
minus 9M YTD (Q3 10-Q). Capex is a YTD cash-flow item: quarter = YTD - prior YTD of the same fiscal year.
Q4 EPS is not tagged: approximated as FY EPS - (Q1+Q2+Q3 EPS) and flagged `approx`.
known_at for XBRL = filing acceptance (conservative: the release came earlier).
Ex-99.1 metrics (META DAP; DASH orders, Marketplace GOV, Adjusted EBITDA): known_at = print time.
"""
from __future__ import annotations

import re

import pandas as pd

from .earnings import text_of
from .edgar import coverage, instance_path, parse_instance, submissions
from .provenance import ROOT

WH = ROOT / "data" / "warehouse"
REV = ["us-gaap:Revenues", "us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax", "us-gaap:SalesRevenueNet",
       "us-gaap:RevenueFromContractWithCustomerIncludingAssessedTax"]
SPEC = {  # metric -> (concepts, member token or None, kind)
    "revenue": (REV, None, "flow"),
    "eps_diluted": (["us-gaap:EarningsPerShareDiluted", "us-gaap:IncomeLossFromContinuingOperationsPerDilutedShare"], None, "eps"),
    "ad_revenue": (REV, "AdvertisingMember", "flow"),
    "search_revenue": (REV, "GoogleSearchOtherMember", "flow"),
    "youtube_revenue": (REV, "YouTubeAdvertisingRevenueMember", "flow"),
    "cloud_revenue": (REV, "GoogleCloudMember", "flow"),
    "capex": (["us-gaap:PaymentsToAcquirePropertyPlantAndEquipment"], None, "ytd"),
}
EPS_PREF = {"APP": ["us-gaap:IncomeLossFromContinuingOperationsPerDilutedShare", "us-gaap:EarningsPerShareDiluted"]}
XBRL_METRICS = {"revenue": "all", "eps_diluted": "all", "ad_revenue": ["META"],
                "search_revenue": ["GOOGL"], "youtube_revenue": ["GOOGL"], "cloud_revenue": ["GOOGL"], "capex": ["GOOGL"]}


def _days(period: str) -> int:
    a, b = period.split("..")
    return (pd.Timestamp(b) - pd.Timestamp(a)).days


def _pick(f: pd.DataFrame, concepts, member, period_pred):
    x = f[f["period"].map(period_pred)]
    for c in concepts:
        y = x[x["concept"] == c]
        if member is None:
            y = y[y["dims"] == ""]
        else:
            y = y[y["dims"].str.contains(member)]
            if not y.empty:  # fewest axes = the plain member fact
                y = y.assign(nd=y["dims"].str.count(";")).sort_values("nd").head(1)
        if not y.empty:
            return float(y.iloc[0]["val"]), c
    return None, None


def xbrl_history(ticker: str, metric: str, since: str = "2019-01-01") -> pd.DataFrame:
    cik = coverage()[ticker]
    concepts, member, kind = SPEC[metric]
    if metric == "eps_diluted" and ticker in EPS_PREF:
        concepts = EPS_PREF[ticker]
    s = submissions(ticker, cik)
    s = s[s["form"].isin(["10-Q", "10-K"]) & (s["filed"] >= since)].sort_values("accepted_utc")
    rows, ytd = [], {}
    for _, r in s.iterrows():
        ip = instance_path(ticker, cik, r["accession"])
        if ip is None:
            continue
        f = parse_instance(str(ip))
        end = r["report_date"]
        base = {"ticker": ticker, "metric": metric, "quarter_end": end, "known_at": r["accepted_utc"],
                "accession": r["accession"], "source_url": r["url"], "approx": False}
        if kind in ("flow", "eps"):
            q, c = _pick(f, concepts, member, lambda p: ".." in p and p.endswith(end) and 80 <= _days(p) <= 100)
            if q is not None:
                rows.append({**base, "value": q, "concept": c})
                continue
            if r["form"] == "10-K":  # Q4 = FY - 9M
                fy, c = _pick(f, concepts, member, lambda p: ".." in p and p.endswith(end) and 350 <= _days(p) <= 380)
                prior = [x for x in rows if x["quarter_end"] < end and
                         (pd.Timestamp(end) - pd.Timestamp(x["quarter_end"])).days < 300]
                if fy is not None and len(prior) == 3:
                    rows.append({**base, "value": fy - sum(x["value"] for x in prior), "concept": c,
                                 "approx": kind == "eps"})
        else:  # ytd cash-flow: the longest-duration fact ending at the period end is the YTD figure
            x = f[(f["concept"].isin(concepts)) & (f["dims"] == "") & f["period"].str.endswith(end)
                  & f["period"].str.contains(r"\.\.")]
            if x.empty:
                continue
            x = x.assign(d=x["period"].map(_days)).sort_values("d").iloc[-1]
            start, v = x["period"].split("..")[0], float(x["val"])
            q = v - ytd["v"] if ytd.get("start") == start else v
            rows.append({**base, "value": q, "concept": x["concept"]})
            ytd.update(start=start, v=v)
    df = pd.DataFrame(rows)
    return df.drop_duplicates(["quarter_end"], keep="first") if not df.empty else df


def _table_last(text: str, label: str):
    m = re.search(rf"{label}\s+((?:\$?\s?[\d,]+(?:\.\d+)?\s+){{3,}})", text)
    if not m:
        return None
    nums = re.findall(r"[\d,]+(?:\.\d+)?", m.group(1))
    return float(nums[-1].replace(",", "")) if nums else None


def ex99_history(ticker: str, metric: str) -> pd.DataFrame:
    ev = pd.read_parquet(WH / "earnings_events.parquet")
    ev = ev[ev["ticker"] == ticker]
    rows = []
    for _, e in ev.iterrows():
        t = re.sub(r"\s+", " ", text_of(ROOT / e["ex99_path"]))
        v = None
        if metric == "dap":
            m = re.search(r"DAP was ([\d.]+) billion", t)
            v = float(m.group(1)) * 1000 if m else None
        elif metric == "orders":
            v = _table_last(t, r"Total Orders(?! Y)")
            if v is None:
                m = re.search(r"Total Orders (?:increased|grew)[^.]*? to ([\d,.]+) (million|billion)", t)
                v = float(m.group(1).replace(",", "")) * (1000 if m and m.group(2) == "billion" else 1) if m else None
        elif metric == "marketplace_gov":
            v = _table_last(t, r"Marketplace GOV(?! Y)")
            if v is None:
                m = re.search(r"Marketplace GOV (?:increased|grew)[^.]*? to \$([\d.]+) billion", t)
                v = float(m.group(1)) * 1000 if m else None
        elif metric == "adj_ebitda":
            v = _table_last(t, r"Adjusted EBITDA(?! as)")
        if v is not None:
            rows.append({"ticker": ticker, "metric": metric, "quarter_end": e["quarter_end"], "value": v,
                         "known_at": e["print_utc"], "accession": e["accession"], "source_url": e["ex99_url"],
                         "approx": False, "concept": "ex99.1"})
    return pd.DataFrame(rows)


EX99 = {"META": ["dap"], "DASH": ["orders", "marketplace_gov", "adj_ebitda"]}


def build(tickers):
    out = []
    for t in tickers:
        since = "2019-01-01" if t in ("META", "GOOGL", "DASH") else "2021-01-01"
        for m, who in XBRL_METRICS.items():
            if who == "all" or t in who:
                out.append(xbrl_history(t, m, since))
        for m in EX99.get(t, []):
            out.append(ex99_history(t, m))
    df = pd.concat([d for d in out if not d.empty], ignore_index=True)
    # $ amounts in $mm (frozen forecasts are in $mm); EPS in $; DAP/orders in millions as extracted
    usd = df["metric"].isin(["revenue", "ad_revenue", "search_revenue", "youtube_revenue", "cloud_revenue", "capex"])
    df.loc[usd, "value"] = df.loc[usd, "value"] / 1e6
    df.to_parquet(WH / "actuals.parquet", index=False)
    return df


if __name__ == "__main__":
    u = pd.read_parquet(WH / "universe.parquet")
    d = build(sorted(set(u["entity"])))
    print(d.groupby(["ticker", "metric"])["quarter_end"].agg(["min", "max", "count"]).to_string())
