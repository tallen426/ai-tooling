"""Provenance store: every input file is fetched through `fetch`, which keeps the raw bytes and appends
one manifest row (source URL, retrieval time, as-of date, sha256, local path).

Nothing downstream may read a raw input except through a manifest row, so every number on the site can be
traced to a URL and a hash. CI checks this (tests/test_provenance.py).
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
MANIFEST = ROOT / "data" / "manifest.jsonl"

# SEC asks automated clients to identify themselves. Set SEC_USER_AGENT to "<name> <contact>" locally;
# the default is a generic research identifier.
USER_AGENT = os.environ.get("SEC_USER_AGENT", "forecast-site research-bot research@example.org")
_last_call: dict[str, float] = {}
MIN_INTERVAL = {"sec.gov": 0.12, "archive.org": 2.0, "default": 0.5}  # SEC fair access: <=10 req/s


@dataclass
class ManifestRow:
    source: str          # e.g. "edgar.companyfacts"
    url: str
    retrieved_utc: str
    as_of: str           # the date the content speaks for (filing date, vintage date, snapshot time)
    sha256: str
    path: str            # relative to repo root
    bytes: int
    note: str = ""


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _throttle(url: str) -> None:
    host = "sec.gov" if "sec.gov" in url else "archive.org" if "archive.org" in url else "default"
    wait = MIN_INTERVAL[host] - (time.time() - _last_call.get(host, 0))
    if wait > 0:
        time.sleep(wait)
    _last_call[host] = time.time()


def fetch(url: str, *, source: str, as_of: str, relpath: str, note: str = "", refresh: bool = False,
          headers: dict | None = None, json_body: dict | None = None) -> Path:
    """Download `url` to data/raw/<relpath> and record it. If the file exists and refresh is False,
    the existing bytes are reused and no new manifest row is written."""
    dest = RAW / relpath
    if dest.exists() and not refresh:
        return dest
    if os.environ.get("FSITE_OFFLINE"):
        raise FileNotFoundError(f"offline rebuild: {relpath} not in data/raw (re-run online to fetch {url})")
    _throttle(url)
    h = {"User-Agent": USER_AGENT, "Accept-Encoding": "gzip, deflate"}
    h.update(headers or {})
    r = None
    for attempt in range(6):
        try:
            r = (requests.post(url, headers=h, json=json_body, timeout=90) if json_body is not None
                 else requests.get(url, headers=h, timeout=90))
        except (requests.ConnectionError, requests.Timeout):
            time.sleep(min(120, 5 * 2 ** attempt))
            continue
        if r.status_code in (429, 503, 502, 504):
            time.sleep(min(120, 5 * 2 ** attempt))
            continue
        r.raise_for_status()
        break
    if r is None or r.status_code != 200:
        raise requests.ConnectionError(f"giving up on {url}")
    body = r.content
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".part")
    tmp.write_bytes(body)
    # manifest row first, then the atomic rename: a raw file never exists without its provenance row
    record(ManifestRow(source=source, url=url, retrieved_utc=_now(), as_of=as_of,
                       sha256=hashlib.sha256(body).hexdigest(), path=str(dest.relative_to(ROOT)),
                       bytes=len(body), note=(note + (" POST " + json.dumps(json_body, sort_keys=True) if json_body else "")).strip()))
    os.replace(tmp, dest)
    return dest


def record(row: ManifestRow) -> None:
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    with open(MANIFEST, "a") as fh:
        fh.write(json.dumps(asdict(row), sort_keys=True) + "\n")


def load_manifest() -> list[dict]:
    if not MANIFEST.exists():
        return []
    return [json.loads(l) for l in MANIFEST.read_text().splitlines() if l.strip()]


def latest_row(path: Path) -> dict | None:
    rel = str(Path(path).resolve().relative_to(ROOT))
    rows = [r for r in load_manifest() if r["path"] == rel]
    return rows[-1] if rows else None
