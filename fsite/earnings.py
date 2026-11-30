"""Earnings events: one row per (ticker, fiscal quarter) with the release filing, its acceptance time,
the Ex-99.1 press release (with provenance) and the conservative print time.

print_utc = earliest of
  * EDGAR acceptance of the 8-K Item 2.02 (BABA: the results 6-K), and
  * 00:00 US/Eastern on the release's dateline date, when the dateline is earlier than the acceptance date
    (the release crossed the wire before the 8-K was accepted, e.g. the evening before).
Using midnight of the dateline day is deliberately conservative: it can only make a forecast look LATER
relative to the print, never earlier.
"""
from __future__ import annotations

import html
import json
import re
from datetime import datetime, time, timezone
from zoneinfo import ZoneInfo

import pandas as pd

from .edgar import coverage, submissions
from .provenance import ROOT, fetch

ET = ZoneInfo("America/New_York")
WH = ROOT / "data" / "warehouse"
MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December"
# A dateline is the release date followed by a wire-service tag or dash, e.g.
# "MENLO PARK, Calif., October 21, 2026 /PRNewswire/ --" or "SAN FRANCISCO--(BUSINESS WIRE)--Oct. 29, 2026--".
DATELINE = re.compile(rf"\b({MONTHS})\s+(\d{{1,2}}),\s+(20\d\d)\s*(?:/\s*PRNewswire|--|—|–|-\s|\(GLOBE|/\s*Globe|\s*\(BUSINESS)")


def text_of(path) -> str:
    s = open(path, errors="ignore").read()
    s = re.sub(r"(?is)<(script|style).*?</\1>", " ", s)
    s = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</tr>|</li>", "\n", s)
    s = html.unescape(re.sub(r"<[^>]+>", " ", s))
    s = re.sub(r"[ \t\xa0]+", " ", s)
    return re.sub(r"\n\s*\n+", "\n", s)


def ex99_path(ticker, cik, accession):
    """The EX-99.1 document, identified by its declared Type in the filing index (file names vary)."""
    folder = accession.replace("-", "")
    idx = fetch(f"https://www.sec.gov/Archives/edgar/data/{cik}/{folder}/{accession}-index.htm",
                source="edgar.filing_index", as_of=accession, relpath=f"edgar/filings/{ticker}/{folder}/{accession}-index.htm")
    page = idx.read_text(errors="ignore")
    docs = []
    for tr in re.findall(r"(?is)<tr[^>]*>(.*?)</tr>", page):
        cells = [re.sub(r"<[^>]+>", "", c).strip() for c in re.findall(r"(?is)<td[^>]*>(.*?)</td>", tr)]
        href = re.search(r'href="([^"]+)"', tr)
        if len(cells) >= 4 and href:
            docs.append((cells[3].upper(), href.group(1).split("/")[-1].replace("ix?doc=", "")))
    pick = [n for t, n in docs if t in ("EX-99.1", "EX-99")] or [n for t, n in docs if t.startswith("EX-99")]
    pick = [n for n in pick if n.lower().endswith((".htm", ".html", ".txt"))]
    if not pick:
        return None
    n = pick[0]
    return fetch(f"https://www.sec.gov/Archives/edgar/data/{cik}/{folder}/{n}", source="edgar.ex99_1",
                 as_of=accession, relpath=f"edgar/filings/{ticker}/{folder}/{n}")


def _quarter_for(sub: pd.DataFrame, row) -> str | None:
    """Fiscal quarter end = report date of the first 10-Q/10-K filed on/after the 8-K, within 75 days."""
    periodic = sub[sub["form"].isin(["10-Q", "10-K", "20-F", "40-F"]) & (sub["filed"] >= row["filed"])]
    periodic = periodic[pd.to_datetime(periodic["filed"]) <= pd.to_datetime(row["filed"]) + pd.Timedelta(days=75)]
    if periodic.empty:
        return None
    rd = periodic.sort_values("filed").iloc[0]["report_date"]
    # the quarter must end before the release
    return rd if rd and rd < row["filed"] else None


def _baba_quarter(text: str) -> str | None:
    m = re.search(rf"({MONTHS.upper()}) QUARTER (20\d\d)[^.]{{0,80}}?RESULTS", text.upper())
    if not m:
        return None
    mon = MONTHS.upper().split("|").index(m.group(1)) + 1
    end = pd.Timestamp(int(m.group(2)), mon, 1) + pd.offsets.MonthEnd(0)
    return end.strftime("%Y-%m-%d")


def _calendar_quarter(text: str) -> str | None:
    """Foreign filers on calendar years (SHOP pre-2025): "Fourth-Quarter and Full-Year 2023 Financial Results"."""
    m = re.search(r"(First|Second|Third|Fourth)[- ]Quarter[^.]{0,40}?(20\d\d)[^.]{0,40}?Results", text, re.I)
    if not m:
        return None
    q = ["first", "second", "third", "fourth"].index(m.group(1).lower()) + 1
    return (pd.Timestamp(int(m.group(2)), 3 * q, 1) + pd.offsets.MonthEnd(0)).strftime("%Y-%m-%d")


def events(ticker: str, cik: int, since: str = "2023-01-01") -> pd.DataFrame:
    sub = submissions(ticker, cik)
    sub = sub[sub["filed"] >= since]
    if ticker == "BABA":
        cand = sub[sub["form"] == "6-K"]
    elif ticker == "SHOP":
        cand = sub[((sub["form"] == "8-K") & sub["items"].fillna("").str.contains("2.02")) | (sub["form"] == "6-K")]
    else:
        cand = sub[(sub["form"] == "8-K") & sub["items"].fillna("").str.contains("2.02")]
    rows = []
    for _, r in cand.sort_values("accepted_utc").iterrows():
        p = ex99_path(ticker, cik, r["accession"])
        if p is None:
            continue
        t = text_of(p)
        if ticker == "BABA":
            q = _baba_quarter(t[:4000])
            if not q:
                continue
        elif r["form"] == "6-K":
            q = _calendar_quarter(t[:3000])
            if not q:
                continue
        else:
            q = _quarter_for(sub, r)
            if q is None and rows:
                # periodic report not filed yet (e.g. WMT's 10-Q lags its release): next quarter after the last event
                last = pd.Timestamp(rows[-1]["quarter_end"]) if rows[-1]["quarter_end"] else None
                if last is not None and (pd.Timestamp(r["filed"]) - last).days < 200:
                    q = (last + pd.offsets.MonthEnd(3)).strftime("%Y-%m-%d")
                    if q >= r["filed"]:
                        q = None
        dl = DATELINE.search(t[:3000])
        dateline = datetime.strptime(" ".join(dl.groups()), "%B %d %Y").date() if dl else None
        acc_utc = r["accepted_utc"].to_pydatetime()
        print_utc, basis = acc_utc, "edgar_acceptance"
        if dateline and dateline < acc_utc.astimezone(ET).date():
            print_utc = datetime.combine(dateline, time(0, 0), ET).astimezone(timezone.utc)
            basis = "dateline_midnight_et (release dated before 8-K acceptance)"
        rows.append({"ticker": ticker, "quarter_end": q, "form": r["form"], "accession": r["accession"],
                     "accepted_utc": acc_utc, "dateline": dateline, "print_utc": print_utc, "print_basis": basis,
                     "filing_url": r["url"], "ex99_path": str(p.relative_to(ROOT)),
                     "ex99_url": f"https://www.sec.gov/Archives/edgar/data/{cik}/{r['accession'].replace('-', '')}/{p.name}"})
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    # one event per quarter: the earliest release (later 2.02 8-Ks, e.g. recasts, are not prints)
    return df.dropna(subset=["quarter_end"]).sort_values("print_utc").drop_duplicates("quarter_end", keep="first")


def build_all(since="2023-01-01"):
    WH.mkdir(parents=True, exist_ok=True)
    out = []
    for t, cik in coverage().items():
        if t == "ANT":
            continue  # no public quarterly prints
        try:
            # flagships: longer history so ETS baselines and the 8-quarter backtest have >= 8 prior points
            e = events(t, cik, "2020-01-01" if t in ("META", "GOOGL", "DASH") else since)
            print(t, len(e), flush=True)
            out.append(e)
        except Exception as ex:
            print(t, "ERROR", type(ex).__name__, ex, flush=True)
    df = pd.concat(out, ignore_index=True)
    df.to_parquet(WH / "earnings_events.parquet", index=False)
    return df


if __name__ == "__main__":
    build_all()
