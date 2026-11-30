"""Earnings-call transcripts published on company IR sites (stored locally only; never shown on the site).

Used for guidance a company gives only on the call. Today: Alphabet capex outlook (Alphabet gives no
quantitative revenue/EPS guidance). META and DASH guidance is in the release/shareholder letter (guidance.py).
known_at is set to 23:59 US/Eastern on the call date: later than the real call time, so it can only make a
forecast look less informed, never more.
"""
from __future__ import annotations

import io
import re
from datetime import datetime, time
from zoneinfo import ZoneInfo

import pandas as pd
from pypdf import PdfReader

from .provenance import ROOT, fetch

WH = ROOT / "data" / "warehouse"
ET = ZoneInfo("America/New_York")
BASE = "https://s206.q4cdn.com/479360582/files"
# Links taken from abc.xyz/investor event pages (2026-11-30). quarter_end -> (call date, URL)
GOOGL = {
    "2024-09-30": ("2024-10-29", f"{BASE}/doc_financials/2024/q3/2024-q3-earnings-transcript.pdf"),
    "2024-12-31": ("2025-02-04", f"{BASE}/doc_financials/2024/q4/2024-q4-earnings-transcript.pdf"),
    "2025-03-31": ("2025-04-24", f"{BASE}/doc_financials/2025/q1/2025-q1-earnings-transcript.pdf"),
    "2025-06-30": ("2025-07-23", f"{BASE}/doc_financials/2025/q2/2025-q2-earnings-transcript.pdf"),
    "2025-09-30": ("2025-10-29", f"{BASE}/doc_events/2025/Oct/29/2025_Q3_Earnings_Transcript.pdf"),
    "2025-12-31": ("2026-02-04", f"{BASE}/doc_events/2026/Feb/04/2025_Q4_Earnings_Transcript.pdf"),
    "2026-03-31": ("2026-04-29", f"{BASE}/doc_events/2026/Apr/29/Alphabet-2026_Q1_Earnings_Transcript.pdf"),
    "2026-06-30": ("2026-07-22", f"{BASE}/doc_events/2026/Jul/22/2026_Q2_Earnings_Transcript.pdf"),
    "2026-09-30": ("2026-10-28", f"{BASE}/doc_events/2026/Oct/28/2026_Q3_Earnings_Transcript.pdf"),
}
RANGE = re.compile(r"\$\s?([\d.]+)\s?(?:billion\s?)?(?:-|‑|–|to|and)\s?\$?\s?([\d.]+)\s?billion|\$\s?([\d.]+)\s?billion")


def pdf_text(path) -> str:
    r = PdfReader(io.BytesIO(open(path, "rb").read()))
    return re.sub(r"\s+", " ", " ".join((p.extract_text() or "") for p in r.pages))


def googl_capex_guidance() -> pd.DataFrame:
    rows = []
    for q, (call_date, url) in GOOGL.items():
        p = fetch(url, source="ir.transcript", as_of=call_date, relpath=f"transcripts/GOOGL/{q}.pdf",
                  headers={"User-Agent": "Mozilla/5.0 (research; forecast-site)"})
        t = pdf_text(p)
        known = datetime.combine(datetime.fromisoformat(call_date).date(), time(23, 59), ET).astimezone(ZoneInfo("UTC"))
        for s in re.split(r"(?<=[.!?])\s+", t):
            if not re.search(r"\b(capex|capital expenditures)\b", s, re.I):
                continue
            if not re.search(r"\b(expect|guidance|anticipate|outlook|plan|range)\b", s, re.I):
                continue
            m = RANGE.search(s)
            if not m:
                continue
            lo, hi = (m.group(1), m.group(2)) if m.group(1) else (m.group(3), m.group(3))
            fy = re.search(r"\b(20\d\d)\b", s)
            rows.append({"ticker": "GOOGL", "release_quarter_end": q, "known_at": known, "source_url": url,
                         "metric": "capex", "target_period": f"FY{fy.group(1)}" if fy else (f"FY{call_date[:4]}" if re.search(r"this year", s, re.I) else "unstated"),
                         "low": float(lo) * 1e9, "high": float(hi) * 1e9,
                         "mid": (float(lo) + float(hi)) / 2 * 1e9, "sentence": s[:500]})
    df = pd.DataFrame(rows)
    return df.drop_duplicates(["release_quarter_end", "target_period", "low", "high"])


def build():
    g = googl_capex_guidance()
    g.to_parquet(WH / "guidance_transcripts.parquet", index=False)
    print(g[["release_quarter_end", "target_period", "low", "high"]].to_string())


if __name__ == "__main__":
    build()
