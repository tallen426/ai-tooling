"""Wayback Machine: find and fetch public consensus pages captured BEFORE each print.

Rules (from the brief): store the snapshot URL and timestamp; if no capture precedes the print for a quarter,
the quarter is marked missing. Never substitute a later capture or another source.
"""
from __future__ import annotations

import time
from datetime import datetime, timezone

import requests

from .provenance import USER_AGENT, fetch

CDX = "https://web.archive.org/cdx/search/cdx"

# Public estimate pages. Each must show the CURRENT-quarter consensus for revenue and/or EPS.
PAGES = {
    "yahoo_analysis": "finance.yahoo.com/quote/{T}/analysis",
    "wsj_research": "wsj.com/market-data/quotes/{T}/research-ratings",
    "marketwatch_est": "marketwatch.com/investing/stock/{t}/analystestimates",
    "stockanalysis_fc": "stockanalysis.com/stocks/{t}/forecast/",
    "zacks_detailed": "zacks.com/stock/quote/{T}/detailed-earning-estimates",
    "nasdaq_earnings": "nasdaq.com/market-activity/stocks/{t}/earnings",
}


def cdx(url_pattern: str, frm: str, to: str, tries: int = 6) -> list[tuple[str, str]]:
    """(timestamp, original) for 200-status captures, one per day, in [frm, to] (YYYYMMDDhhmmss prefixes)."""
    params = {"url": url_pattern, "from": frm, "to": to, "output": "json", "filter": "statuscode:200",
              "fl": "timestamp,original", "collapse": "timestamp:8", "matchType": "prefix"}
    err = None
    for i in range(tries):
        try:
            r = requests.get(CDX, params=params, headers={"User-Agent": USER_AGENT}, timeout=120)
            if r.status_code == 200:
                rows = r.json() if r.text.strip() else []
                return [(a, b) for a, b in rows[1:]]
            err = f"HTTP {r.status_code}"
        except Exception as e:  # timeouts are common on CDX
            err = f"{type(e).__name__}"
        time.sleep(min(60, 5 * 2 ** i))
    raise RuntimeError(f"CDX failed for {url_pattern}: {err}")


def snapshot_before(ticker: str, page: str, print_utc: datetime, window_days: int = 75):
    """Latest capture of `page` strictly before the print, within window_days. None if none exists."""
    start = datetime.fromtimestamp(print_utc.timestamp() - window_days * 86400, timezone.utc)
    pat = PAGES[page].format(T=ticker, t=ticker.lower())
    caps = cdx(pat, start.strftime("%Y%m%d%H%M%S"), print_utc.strftime("%Y%m%d%H%M%S"))
    caps = [c for c in caps if datetime.strptime(c[0], "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc) < print_utc]
    return caps[-1] if caps else None


def fetch_snapshot(ticker: str, page: str, ts: str, original: str):
    """Download the raw capture (id_ = original bytes, no Wayback toolbar) with provenance."""
    url = f"https://web.archive.org/web/{ts}id_/{original}"
    as_of = datetime.strptime(ts, "%Y%m%d%H%M%S").strftime("%Y-%m-%dT%H:%M:%SZ")
    return fetch(url, source=f"wayback.{page}", as_of=as_of, relpath=f"wayback/{ticker}/{page}/{ts}.html",
                 note=f"capture of {original}")
