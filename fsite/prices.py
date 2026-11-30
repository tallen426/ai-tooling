"""Daily prices for the earnings-day reaction window (tickers + SPY/QQQ benchmarks).

Source: Yahoo Finance public chart endpoint (unofficial; used for close-to-close returns only, never
displayed raw on the site). Split/dividend-adjusted closes are kept alongside raw closes.
Earnings-day excess return is computed in Phase 2 from these files:
  release after the close  -> close(print day) to close(next trading day)
  release before the open  -> close(previous trading day) to close(print day)
"""
from __future__ import annotations

import json
from datetime import datetime, timezone

import pandas as pd

from .edgar import coverage
from .provenance import ROOT, fetch

WH = ROOT / "data" / "warehouse"
BENCH = ["SPY", "QQQ"]


def daily(symbol: str, start="2022-12-01", end=None) -> pd.DataFrame:
    p1 = int(datetime.fromisoformat(start).replace(tzinfo=timezone.utc).timestamp())
    end = end or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    p2 = int(datetime.fromisoformat(end).replace(tzinfo=timezone.utc).timestamp())
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?period1={p1}&period2={p2}"
           f"&interval=1d&events=split%2Cdiv&includeAdjustedClose=true")
    p = fetch(url, source="yahoo.chart", as_of=end, relpath=f"prices/{symbol}_{start}_{end}.json",
              headers={"User-Agent": "Mozilla/5.0 (research; forecast-site)"})
    r = json.loads(p.read_text())["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    df = pd.DataFrame({"date": pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York").date,
                       "open": q["open"], "close": q["close"], "volume": q["volume"],
                       "adjclose": r["indicators"]["adjclose"][0]["adjclose"]})
    df["symbol"] = symbol
    return df.dropna(subset=["close"])


def build():
    out = []
    for s in [t for t in coverage() if t != "ANT"] + BENCH:
        try:
            out.append(daily(s))
        except Exception as e:
            print(s, "FAILED", type(e).__name__, e)
    df = pd.concat(out, ignore_index=True)
    df.to_parquet(WH / "prices_daily.parquet", index=False)
    print(df.groupby("symbol")["date"].agg(["min", "max", "count"]).to_string())


if __name__ == "__main__":
    build()
