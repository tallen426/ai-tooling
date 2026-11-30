"""ALFRED vintages (not revised FRED series) for every macro series the twins use.

For each as-of date we store the series exactly as it was published on that date
(alfredgraph.csv?vintage_date=YYYY-MM-DD). As-of dates = every live freeze date in the ledger plus
print_date - 7 days for each flagship backtest quarter (Phase 3 forecast dates).
"""
from __future__ import annotations

import io
import re
from pathlib import Path

import pandas as pd

from .provenance import ROOT, fetch

WH = ROOT / "data" / "warehouse"
TWIN = Path.home() / "Claude/digital-twin"


def twin_series() -> list[str]:
    ids = set()
    for p in (TWIN / "ontology").rglob("*.yaml"):
        ids |= set(re.findall(r"series:\s*['\"]?([A-Z][A-Z0-9_]{3,})\b", p.read_text(errors="ignore")))
    ids.add("CUSR0000SEFV")  # BLS CPI food away from home (SA): DASH flagship driver
    ids.add("CUUR0000SEFV")  # NSA counterpart
    return sorted(ids)


def vintage(series: str, as_of: str) -> pd.DataFrame:
    url = f"https://alfred.stlouisfed.org/graph/alfredgraph.csv?id={series}&vintage_date={as_of}"
    p = fetch(url, source="alfred.vintage", as_of=as_of, relpath=f"alfred/{series}/{as_of}.csv")
    df = pd.read_csv(io.StringIO(p.read_text()))
    if df.shape[1] < 2:
        return pd.DataFrame()
    df.columns = ["date", "value"]
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    df["series"], df["vintage_as_of"] = series, as_of
    return df.dropna(subset=["value"])


def as_of_dates() -> list[str]:
    led = pd.read_csv(ROOT / "phase0" / "ledger_all_freezes.csv")
    dates = set(pd.to_datetime(led["frozen_at_self"].dropna(), utc=True).dt.strftime("%Y-%m-%d"))
    ev = pd.read_parquet(WH / "earnings_events.parquet")
    fl = ev[ev["ticker"].isin(["META", "GOOGL", "DASH"]) & (ev["quarter_end"] >= "2024-09-30")]
    dates |= set((pd.to_datetime(fl["print_utc"]) - pd.Timedelta(days=7)).dt.strftime("%Y-%m-%d"))
    return sorted(d for d in dates if d <= pd.Timestamp.now().strftime("%Y-%m-%d"))


def build():
    out, failed = [], []
    for s in twin_series():
        for d in as_of_dates():
            try:
                v = vintage(s, d)
                if v.empty:
                    failed.append((s, d, "empty"))
                out.append(v)
            except Exception as e:
                failed.append((s, d, type(e).__name__))
    df = pd.concat(out, ignore_index=True)
    df.to_parquet(WH / "macro_vintages.parquet", index=False)
    pd.DataFrame(failed, columns=["series", "as_of", "error"]).to_csv(WH / "macro_vintages_failed.csv", index=False)
    print(len(df), "rows;", df["series"].nunique(), "series;", df["vintage_as_of"].nunique(), "as-of dates;",
          len(failed), "failed")


if __name__ == "__main__":
    build()


# ---------- BLS series not on ALFRED (NSA CPI components; NSA CPI is never revised) ----------
BLS_ONLY = ["CUUR0000SEFV01", "CUUR0000SEFV02"]
# Publication date is not in the API: known_at = month end + 20 days (CPI publishes ~10-15 days after the month),
# with the 2025 shutdown overrides used by the twin. Flagged known_at_estimated.
CPI_OVERRIDES = {"2025-09": "2025-10-24", "2025-10": None}


def bls_series(series: str, start=2017, end=None) -> pd.DataFrame:
    import json
    end = end or pd.Timestamp.now().year
    url = "https://api.bls.gov/publicAPI/v1/timeseries/data/"
    rows = []
    for y0 in range(start, end + 1, 10):  # v1 POST: up to 10 years per request
        y1 = min(y0 + 9, end)
        p = fetch(url, source="bls.api_v1", as_of=pd.Timestamp.now().strftime("%Y-%m-%d"),
                  relpath=f"bls/{series}_{y0}_{y1}_post.json",
                  json_body={"seriesid": [series], "startyear": str(y0), "endyear": str(y1)})
        for d in json.loads(p.read_text())["Results"]["series"][0]["data"]:
            if not d["period"].startswith("M") or d["period"] == "M13" or d["value"] in ("-", ""):
                continue
            month = f"{d['year']}-{d['period'][1:]}"
            if month in CPI_OVERRIDES and CPI_OVERRIDES[month] is None:
                continue
            ke = CPI_OVERRIDES.get(month) or (pd.Timestamp(month + "-01") + pd.offsets.MonthEnd(0) + pd.Timedelta(days=20)).strftime("%Y-%m-%d")
            rows.append({"series": series, "date": month + "-01", "value": float(d["value"]), "known_at": ke,
                         "known_at_estimated": month not in CPI_OVERRIDES, "source_url": url + f"{series} (POST {y0}-{y1})"})
    return pd.DataFrame(rows).drop_duplicates(["series", "date"])


def build_bls():
    df = pd.concat([bls_series(s) for s in BLS_ONLY], ignore_index=True)
    df.to_parquet(WH / "bls_nsa_series.parquet", index=False)
    print(df.groupby("series")["date"].agg(["min", "max", "count"]).to_string())
