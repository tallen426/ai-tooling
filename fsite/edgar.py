"""SEC EDGAR loaders: submissions (with acceptance datetimes), XBRL company facts, and filing XBRL instances.

All downloads go through provenance.fetch. Parsed tables are written to data/warehouse/*.parquet.
"""
from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from functools import lru_cache
from pathlib import Path

import pandas as pd

from .provenance import ROOT, RAW, fetch

SMB = Path.home() / "Claude/sec-model-builder"
WH = ROOT / "data" / "warehouse"


def coverage() -> dict[str, int]:
    """Ticker -> CIK for every sec-model-builder model (read from its state.json)."""
    out = {}
    for st in sorted(SMB.glob("output/*/state.json")):
        t = st.parent.name
        if t in {"TEST"}:
            continue
        try:
            cik = json.loads(st.read_text()).get("cik")
        except Exception:
            continue
        if cik:
            out[t] = int(cik)
    return out


def submissions(ticker: str, cik: int, refresh: bool = False) -> pd.DataFrame:
    url = f"https://data.sec.gov/submissions/CIK{cik:010d}.json"
    p = fetch(url, source="edgar.submissions", as_of="latest", relpath=f"edgar/submissions/{ticker}.json", refresh=refresh)
    j = json.loads(p.read_text())
    frames = [pd.DataFrame(j["filings"]["recent"])]
    for extra in j["filings"].get("files", []):
        u = f"https://data.sec.gov/submissions/{extra['name']}"
        q = fetch(u, source="edgar.submissions", as_of="latest", relpath=f"edgar/submissions/{extra['name']}", refresh=refresh)
        frames.append(pd.DataFrame(json.loads(q.read_text())))
    df = pd.concat(frames, ignore_index=True)
    df["ticker"], df["cik"] = ticker, cik
    df["accepted_utc"] = pd.to_datetime(df["acceptanceDateTime"], utc=True)
    df["url"] = [f"https://www.sec.gov/Archives/edgar/data/{cik}/{a.replace('-', '')}/{d}"
                 for a, d in zip(df["accessionNumber"], df["primaryDocument"])]
    keep = ["ticker", "cik", "form", "accessionNumber", "filingDate", "reportDate", "accepted_utc", "items",
            "primaryDocument", "url", "isXBRL"]
    return df[keep].rename(columns={"accessionNumber": "accession", "filingDate": "filed", "reportDate": "report_date"})


def companyfacts(ticker: str, cik: int, refresh: bool = False) -> pd.DataFrame:
    url = f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json"
    p = fetch(url, source="edgar.companyfacts", as_of="latest", relpath=f"edgar/companyfacts/{ticker}.json", refresh=refresh)
    j = json.loads(p.read_text())
    rows = []
    for tax, concepts in j.get("facts", {}).items():
        for concept, body in concepts.items():
            for unit, facts in body.get("units", {}).items():
                for f in facts:
                    rows.append((ticker, f"{tax}:{concept}", unit, f.get("start"), f["end"], f["val"], f["accn"],
                                 f.get("fy"), f.get("fp"), f.get("form"), f.get("filed"), f.get("frame")))
    return pd.DataFrame(rows, columns=["ticker", "concept", "unit", "start", "end", "val", "accession", "fy", "fp",
                                       "form", "filed", "frame"])


# ---------- XBRL instance (for dimensional facts, which companyfacts omits) ----------

_NS_XBRLI = "http://www.xbrl.org/2003/instance"
_NS_XBRLDI = "http://xbrl.org/2006/xbrldi"


def instance_path(ticker: str, cik: int, accession: str) -> Path | None:
    """Locate and download the XBRL instance for a filing. Inline-XBRL filings expose an extracted
    instance as *_htm.xml in the filing folder."""
    folder = accession.replace("-", "")
    idx = fetch(f"https://www.sec.gov/Archives/edgar/data/{cik}/{folder}/index.json", source="edgar.filing_index",
                as_of=accession, relpath=f"edgar/filings/{ticker}/{folder}/index.json")
    names = [i["name"] for i in json.loads(idx.read_text())["directory"]["item"]]
    names = [n for n in names if "filingfees" not in n.lower()]  # EX-FILING FEES is XBRL, but not financials
    cands = [n for n in names if n.endswith("_htm.xml")] or \
            [n for n in names if re.search(r"\d{8}\.xml$", n) and not re.search(r"_(cal|def|lab|pre)\.xml$", n)]
    if not cands:
        return None
    n = cands[0]
    return fetch(f"https://www.sec.gov/Archives/edgar/data/{cik}/{folder}/{n}", source="edgar.xbrl_instance",
                 as_of=accession, relpath=f"edgar/filings/{ticker}/{folder}/{n}")


@lru_cache(maxsize=64)
def parse_instance(path: str) -> pd.DataFrame:
    """Facts from an XBRL instance: concept, period, dimensions (sorted 'axis=member;...'), unit, decimals, value."""
    tree = ET.parse(path)
    root = tree.getroot()
    nsmap = {}
    for _, (prefix, uri) in ET.iterparse(path, events=["start-ns"]):
        nsmap.setdefault(uri, prefix)
    ctx = {}
    for c in root.findall(f"{{{_NS_XBRLI}}}context"):
        per = c.find(f"{{{_NS_XBRLI}}}period")
        inst = per.find(f"{{{_NS_XBRLI}}}instant")
        if inst is not None:
            period = inst.text.strip()
        else:
            period = per.find(f"{{{_NS_XBRLI}}}startDate").text.strip() + ".." + per.find(f"{{{_NS_XBRLI}}}endDate").text.strip()
        dims = []
        for m in c.iter(f"{{{_NS_XBRLDI}}}explicitMember"):
            dims.append(f"{m.get('dimension')}={m.text.strip()}")
        for m in c.iter(f"{{{_NS_XBRLDI}}}typedMember"):
            dims.append(f"{m.get('dimension')}={''.join(m.itertext()).strip()}")
        ctx[c.get("id")] = (period, ";".join(sorted(dims)))
    rows = []
    for el in root:
        cref = el.get("contextRef")
        if not cref or cref not in ctx or el.text is None:
            continue
        uri, local = el.tag[1:].split("}")
        prefix = nsmap.get(uri, uri)
        try:
            val = float(el.text.strip())
        except ValueError:
            continue
        period, dims = ctx[cref]
        rows.append((f"{prefix}:{local}", period, dims, el.get("unitRef"), el.get("decimals"), val))
    return pd.DataFrame(rows, columns=["concept", "period", "dims", "unit", "decimals", "val"]).drop_duplicates()
