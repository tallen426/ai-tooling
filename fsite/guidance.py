"""Management guidance, extracted verbatim from earnings releases (EX-99.1), dated by the release print time.

Each row keeps the exact sentence (stored locally only: the site shows a summary and links to the filing),
plus a best-effort parse of metric, low/high and units. Parses are flagged for review; the sentence is
the source of truth. Guidance for metrics the company does not guide is simply absent (e.g. GOOGL gives
no quantitative revenue guidance), and the scoring engine then marks the guidance baseline as missing.
"""
from __future__ import annotations

import re

import pandas as pd

from .earnings import text_of
from .provenance import ROOT

WH = ROOT / "data" / "warehouse"

CUE = re.compile(r"\b(expect|expects|expected|anticipate|anticipates|outlook|guidance|forecast|we see|to be in the range|"
                 r"projects?|estimate[sd]? to)\b", re.I)
NUM = r"\$?\s?\d[\d,]*(?:\.\d+)?\s?(?:billion|million|bn|mm|m|b|%)?"
RANGE = re.compile(rf"({NUM})\s*(?:to|and|-|–|—)\s*({NUM})", re.I)
METRICS = [
    ("revenue", r"\b(total )?revenue[s]?\b"), ("gov", r"\bmarketplace gov\b|\bgross order value\b"),
    ("gross_bookings", r"\bgross bookings\b"), ("adj_ebitda", r"\badjusted ebitda\b"),
    ("total_expenses", r"\btotal expenses\b"), ("capex", r"\bcapital expenditures\b|\bcapex\b"),
    ("op_income", r"\boperating income\b"), ("eps", r"\b(earnings|eps|net income) per (diluted )?share\b|\beps\b"),
    ("tax_rate", r"\btax rate\b"), ("fcf", r"\bfree cash flow\b"),
]


def _to_num(s: str):
    s = s.lower().replace(",", "").replace("$", "").strip()
    mult = 1.0
    for k, m in (("billion", 1e9), ("bn", 1e9), ("million", 1e6), ("mm", 1e6)):
        if s.endswith(k):
            mult, s = m, s[: -len(k)].strip()
    if s.endswith("%"):
        return float(s[:-1]), "pct"
    if s.endswith("b"):
        mult, s = 1e9, s[:-1]
    elif s.endswith("m"):
        mult, s = 1e6, s[:-1]
    try:
        return float(s) * mult, "abs"
    except ValueError:
        return None, None


def sentences(text: str):
    flat = re.sub(r"\s*\n\s*", " ", text)
    return [x.strip() for x in re.split(r"(?<=[.;])\s+(?=[A-Z•])", flat) if 25 < len(x.strip()) < 900]


def extract(events: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for _, e in events.iterrows():
        t = text_of(ROOT / e["ex99_path"])
        for s in sentences(t):
            if not CUE.search(s) or not re.search(r"\d", s):
                continue
            low = s.lower()
            if "forward-looking" in low or "safe harbor" in low or "were " in low[:40]:
                continue
            metric = next((m for m, rx in METRICS if re.search(rx, low)), None)
            if metric is None:
                continue
            m = RANGE.search(s)
            lo = hi = unit = None
            if m:
                (lo, u1), (hi, u2) = _to_num(m.group(1)), _to_num(m.group(2))
                unit = u2 or u1
                # "$47.5-50.5 billion": apply the trailing scale to the low end
                if lo is not None and hi is not None and hi > 1e5 and lo < 1e5 and unit == "abs":
                    lo *= hi / float(re.sub(r"[^\d.]", "", m.group(2).split()[0]) or 1)
            period = ("full_year" if re.search(r"full[- ]year|for (fiscal )?20\d\d|\b20\d\d (total|capital)", low)
                      else "next_quarter" if re.search(r"(first|second|third|fourth) quarter|next quarter|q[1-4]", low)
                      else "unspecified")
            rows.append({"ticker": e["ticker"], "release_quarter_end": e["quarter_end"], "released_utc": e["print_utc"],
                         "accession": e["accession"], "source_url": e["ex99_url"], "metric": metric, "period": period,
                         "low": lo, "high": hi, "unit": unit,
                         "mid": (lo + hi) / 2 if lo is not None and hi is not None else None,
                         "sentence": s, "parse_status": "auto"})
    return pd.DataFrame(rows)


if __name__ == "__main__":
    ev = pd.read_parquet(WH / "earnings_events.parquet")
    g = extract(ev)
    g.to_parquet(WH / "guidance.parquet", index=False)
    print(len(g), "guidance sentences")
    print(g.groupby(["ticker", "metric"]).size().unstack(fill_value=0).to_string())


# ---------- Exact parsers for the flagships (these feed the guidance-midpoint baseline) ----------
QWORD = {"first": 1, "second": 2, "third": 3, "fourth": 4}
SCALE = {"billion": 1e9, "million": 1e6}


def _amt(x: str, unit: str) -> float:
    return float(x.replace(",", "")) * SCALE[unit.lower()]


def _qend(q: int, y: int) -> str:
    return (pd.Timestamp(y, 3 * q, 1) + pd.offsets.MonthEnd(0)).strftime("%Y-%m-%d")


def flagship_points(events: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for _, e in events[events["ticker"].isin(["META", "DASH", "GOOGL"])].iterrows():
        t = re.sub(r"\s+", " ", text_of(ROOT / e["ex99_path"]))
        base = {"ticker": e["ticker"], "released_utc": e["print_utc"], "release_quarter_end": e["quarter_end"],
                "accession": e["accession"], "source_url": e["ex99_url"]}

        def add(metric, target, lo, hi, m):
            s0 = max(0, t.rfind(". ", 0, m.start()) + 2)
            s1 = t.find(". ", m.end())
            rows.append({**base, "metric": metric, "target_period": target, "low": lo, "high": hi,
                         "mid": (lo + hi) / 2, "sentence": t[s0: s1 + 1 if s1 > 0 else m.end()].strip()})

        if e["ticker"] == "META":
            for m in re.finditer(r"expect (first|second|third|fourth) quarter (20\d\d) total revenue to be in the range of "
                                 r"\$([\d.]+)\s*(?:-|–|to)\s*\$?([\d.]+) (billion)", t, re.I):
                add("revenue", _qend(QWORD[m.group(1).lower()], int(m.group(2))), _amt(m.group(3), m.group(5)),
                    _amt(m.group(4), m.group(5)), m)
            for m in re.finditer(r"expect full year (20\d\d) total expenses to be in the range of \$([\d.]+)\s*(?:-|–|to)\s*\$?([\d.]+) (billion)", t, re.I):
                add("total_expenses", f"FY{m.group(1)}", _amt(m.group(2), m.group(4)), _amt(m.group(3), m.group(4)), m)
            for m in re.finditer(r"(20\d\d) capital expenditures, including principal payments on finance leases, to be in the range of "
                                 r"\$([\d.]+)\s*(?:-|–|to)\s*\$?([\d.]+) (billion)", t, re.I):
                add("capex", f"FY{m.group(1)}", _amt(m.group(2), m.group(4)), _amt(m.group(3), m.group(4)), m)
        if e["ticker"] == "DASH":
            for m in re.finditer(r"Q([1-4])(?: (20\d\d))? \$([\d.,]+) (billion|million) ?(?:-|–|to) ?\$([\d.,]+) (billion|million) "
                                 r"\$([\d.,]+) (billion|million) ?(?:-|–|to) ?\$([\d.,]+) (billion|million)", t):
                if m.group(2):
                    q = _qend(int(m.group(1)), int(m.group(2)))
                else:  # year omitted: the first such quarter after the quarter just reported
                    rq = pd.Timestamp(e["quarter_end"])
                    q = next(_qend(int(m.group(1)), y) for y in (rq.year, rq.year + 1) if _qend(int(m.group(1)), y) > e["quarter_end"])
                add("gov", q, _amt(m.group(3), m.group(4)), _amt(m.group(5), m.group(6)), m)
                add("adj_ebitda", q, _amt(m.group(7), m.group(8)), _amt(m.group(9), m.group(10)), m)
        if e["ticker"] == "GOOGL":
            # Alphabet gives no quantitative revenue guidance in its release; capex outlook, if any, is on the call.
            for m in re.finditer(r"capital expenditures[^.]{0,80}?(?:of|approximately|to be)[^.$]{0,20}\$([\d.]+)(?:\s*(?:-|–|to)\s*\$?([\d.]+))? (billion)", t, re.I):
                hi = m.group(2) or m.group(1)
                add("capex", "stated", _amt(m.group(1), m.group(3)), _amt(hi, m.group(3)), m)
    return pd.DataFrame(rows).drop_duplicates(["ticker", "released_utc", "metric", "target_period"])


def build_flagship():
    ev = pd.read_parquet(WH / "earnings_events.parquet")
    g = flagship_points(ev)
    g.to_parquet(WH / "guidance_flagship.parquet", index=False)
    return g
