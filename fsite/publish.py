"""Snapshot the public artefacts the site links to: twin dashboards and one clean workbook per name.

    uv run python -m fsite.publish            # refresh published/ from ~/Claude/digital-twin and ~/Claude/sec-model-builder

The site build never reads the twin or model repos directly; it reads published/, which is committed, so the build is
reproducible in CI. published/manifest.json records, for every artefact, its source path, the source's SHA-256 and what
was removed. This script only reads the two source repos.

What is removed before publishing
- Dashboards: Street / consensus fields, consensus-derived errors and sell-side ratings and price targets (the site shows
  no external consensus figures). Everything else the twin shows is kept.
- Workbooks: only MODEL, DRIVERS, SCENARIOS, FORECAST PLAN, GUIDANCE, SOURCES (and company-specific simulation tabs) are
  kept. EVIDENCE and REVIEW tabs, which can quote sell-side and vendor material, are dropped, and any remaining text cell
  that quotes consensus, a broker or a price target is blanked.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "published"
DT = Path.home() / "Claude" / "digital-twin"
SMB = Path.home() / "Claude" / "sec-model-builder" / "output"

# ticker -> (page html, data dirs in priority order). Local snapshots: the live dashboards on claude.ai can be newer.
DASHBOARDS = {
    "META": ("data/dashboard_meta/index.html", ["data/dashboard_meta"]),
    "GOOGL": ("skills/company-digital-twin/assets/reference_pages/googl.html", ["data/dashboard_googl", "data/dashboard_googl_search"]),
    "DASH": ("data/dashboard/index.html", ["data/dashboard"]),
    "ANT": ("data/dashboard_ant/index.html", ["data/dashboard_ant"]),
    "ADMKT": ("data/dashboard_admkt_pub/index.html", ["data/dashboard_admkt_pub"]),
    "AAPL": ("data/dashboard_aapl/index.html", ["data/dashboard_aapl"]),
    "ABNB": ("data/dashboard_abnb/index.html", ["data/dashboard_abnb"]),
    "AMZN": ("skills/company-digital-twin/assets/reference_pages/amzn.html", ["data/dashboard_amzn"]),
    "BABA": ("data/dashboard_baba/index.html", ["data/dashboard_baba"]),
    "CART": ("_sync/sync10/CART_index_2026-11-06.html", ["data/dashboard_cart", "data/dashboard_cart/dash", "data/dashboard_cart/deal", "data/dashboard_cart/stock"]),
    "EXPE": ("data/dashboard_expe_page/index.html", ["data/dashboard_expe"]),
    "MSFT": ("dashboards/msft/index.html", ["data/dashboard_msft"]),
    "NFLX": ("data/dashboard_nflx/index.html", ["data/dashboard_nflx"]),
    "PINS": ("data/dashboard_pins/index.html", ["data/dashboard_pins"]),
    "RDDT": ("data/dashboard_rddt/index.html", ["data/dashboard_rddt"]),
    "TTD": ("data/dashboard_ttd_page.html", ["data/dashboard_ttd"]),
    "U": ("dashboards/U_index.html", ["data/dashboard_u"]),
    "UBER": ("data/dashboard_uber/index.html", ["data/dashboard_uber"]),
}
KEEP_SHEETS = {"MODEL", "DRIVERS", "SCENARIOS", "FORECAST PLAN", "GUIDANCE", "SOURCES", "AGENTIC SIM"}

# Field names that carry Street figures or are computed from them.
CONS_FIELD = re.compile(r"(consensus|^street|_street|street_src|cons_source|^err_cons$|_cons$|^cons_|rating$|^pt_|price_target|target_price)", re.I)
# Text that quotes Street figures, brokers or price targets.
BROKER = r"(?:GS|MS|JPM|BofA|UBS|Citi|Jefferies|Wedbush|Evercore|Bernstein|Barclays|Goldman(?: Sachs)?|Morgan Stanley|JPMorgan|Wells Fargo)"
CONS_TEXT = re.compile(
    r"consensus|(?<!not a )price target|analyst targets?|\bvs\.? (?:the )?street\b|\bstreet (?:\$|estimate|expect|at|about|figure)"
    r"|MarketBeat|FactSet|Visible Alpha|sell-side"
    rf"|\b{BROKER}\b[^.;]{{0,25}}\$\d|\$\d[^.;]{{0,25}}\bper {BROKER}\b|\bper {BROKER}\b", re.I)


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def needed(html: str) -> set[str]:
    ids = {x for s in re.findall(r'data-source="([^"]+)"', html) for x in s.split()}
    ids |= set(re.findall(r"dash\.data\(\s*'([^']+)'", html)) | set(re.findall(r'dash\.data\(\s*"([^"]+)"', html))
    ids |= {x for grp in re.findall(r"inputs\s*:\s*\[([^\]]*)\]", html) for x in re.findall(r"'([^']+)'", grp)}
    return ids - set(re.findall(r"dash\.calc\(\s*'([^']+)'", html))


def redact(obj, removed: set[str]):
    """Drop Street fields and sell-side rows; returns the cleaned object."""
    if isinstance(obj, list):
        out = []
        for r in obj:
            if isinstance(r, dict) and (str(r.get("t", "")).lower() == "street" or str(r.get("kind", "")).lower() in ("street", "consensus")):
                removed.add("rows:street")
                continue
            out.append(redact(r, removed))
        return out
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if CONS_FIELD.search(k):
                removed.add(k)
                out[k] = None
            else:
                out[k] = redact(v, removed)
        return out
    return obj


def dashboard(t: str, html_rel: str, dirs: list[str]) -> dict:
    html_p = DT / html_rel
    html = html_p.read_text()
    dest = OUT / "twins" / t.lower()
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    data, sources, removed = {}, {}, set()
    for d in dirs:
        for f in sorted((DT / d).glob("*.json")):
            k = f.stem
            if k in data:
                continue
            if k in ("consensus", "street") or k.startswith("mm_recent"):
                removed.add(f"dataset:{k}")
                data[k] = []
                continue
            data[k] = redact(json.loads(f.read_text()), removed)
            sources[k] = {"path": str(f.relative_to(DT)), "sha256": sha(f)}
    need = needed(html)
    missing = sorted(need - set(data))
    data = {k: v for k, v in data.items() if k in need}
    (dest / "page.html").write_text(html)
    (dest / "data.js").write_text("window.__TW_DATA=" + json.dumps(data, separators=(",", ":"), allow_nan=False, default=str) + ";\n")
    asof = max(dt.datetime.fromtimestamp((DT / s["path"]).stat().st_mtime) for s in sources.values()) if sources else None
    return {"ticker": t, "page": {"path": html_rel, "sha256": sha(html_p)}, "datasets": {k: sources[k] for k in data if k in sources},
            "missing": missing, "removed": sorted(removed), "as_of": asof.date().isoformat() if asof else None}


def workbook(t: str) -> dict | None:
    import openpyxl
    src = SMB / t / f"{t}_model_forecast.xlsx"
    if not src.exists():
        return None
    wb = openpyxl.load_workbook(src)
    dropped = [s for s in wb.sheetnames if s not in KEEP_SHEETS]
    for s in dropped:
        del wb[s]
    blanked = []
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for c in row:
                v = c.value
                if isinstance(v, str) and not v.startswith("=") and CONS_TEXT.search(v):
                    blanked.append(f"{ws.title}!{c.coordinate}")
                    c.value = "[removed: quotes Street figures]"
                elif isinstance(v, str) and v.startswith("=") and any(f"{d}!" in v or f"'{d}'!" in v for d in dropped):
                    raise SystemExit(f"{t}: formula {ws.title}!{c.coordinate} refers to a dropped sheet")
    wb.properties.creator = "Thomas Allen"
    wb.properties.lastModifiedBy = "Thomas Allen"
    dest = OUT / "models" / f"{t}_model.xlsx"
    dest.parent.mkdir(parents=True, exist_ok=True)
    wb.save(dest)
    return {"ticker": t, "source": {"path": str(src.relative_to(SMB.parent)), "sha256": sha(src)}, "sheets": wb.sheetnames,
            "dropped_sheets": dropped, "blanked_cells": blanked, "as_of": dt.datetime.fromtimestamp(src.stat().st_mtime).date().isoformat(),
            "bytes": dest.stat().st_size}


def main(argv):
    OUT.mkdir(exist_ok=True)
    man = {"generated": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat(), "dashboards": {}, "workbooks": {}}
    for t, (h, d) in DASHBOARDS.items():
        man["dashboards"][t] = dashboard(t, h, d)
        m = man["dashboards"][t]
        print(f"twin  {t:6s} {len(m['datasets']):3d} datasets  missing={m['missing']}  removed={len(m['removed'])}")
    for f in sorted(SMB.glob("*/*_model_forecast.xlsx")):
        t = f.parent.name
        if f.name != f"{t}_model_forecast.xlsx":
            continue
        w = workbook(t)
        man["workbooks"][t] = w
        print(f"model {t:6s} sheets={w['sheets']} blanked={len(w['blanked_cells'])}")
    from .thesis import build as theses
    (OUT / "theses.json").write_text(json.dumps(theses(), indent=1, default=float))
    (OUT / "manifest.json").write_text(json.dumps(man, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
