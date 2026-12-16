"""Snapshot the public artefacts the site links to: twin dashboards and one clean workbook per name.

    uv run python -m fsite.publish                      # refresh published/ from ~/Claude/digital-twin and ~/Claude/sec-model-builder
    uv run python -m fsite.publish --bundle <dir>       # twins from an unpacked sync bundle (data/dashboard_<t>/), the live pages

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


# Evidence rows (data points, debates, notes) whose label or source is a Street estimate, a broker or an aggregator.
STREET_SRC = (r"consensus|\bstreet\b|price target|\bPT\b|analysts?\b|sell-side|sellside|\bratings?\b|downgrade|\bupgrade[sd]? (?:to|from)\b|initiat(?:es|ed|ion) (?:coverage|at)|broker"
              r"|MarketBeat|FactSet|Visible Alpha|Zacks|Yahoo Finance|LSEG|Refinitiv|Benzinga|TipRanks|StockAnalysis|Stock Analysis"
              r"|S&P Global|Simply Wall St|MarketScreener|Barchart|finanzen|TIKR|Investing\.com summary|AAII|NextEarningsDate"
              rf"|\b{BROKER}\b|Guggenheim|Wedbush|Melius|Truist|Phillip Securities|TD Cowen|Citizens|Deepwater|Needham|Oppenheimer|Mizuho|KeyBanc|Raymond James|Piper")
STREET_ROW = re.compile(STREET_SRC, re.I)
ROW_LABELS = ("t", "kind", "series", "metric", "driver", "source", "src", "title", "label", "name", "what", "headline", "lane")
# Datasets that are Street figures or computed from them (multiples on Street EPS); emptied.
EMPTY_DATASETS = {"consensus", "street", "mm_roll", "mm_prints"}


def street_row(r: dict) -> bool:
    if str(r.get("t", "")).lower() in ("street", "cons") or str(r.get("kind", "")).lower().startswith(("street", "consensus", "am_street")):
        return True
    return any(isinstance(r.get(k), str) and len(r[k]) < 400 and STREET_ROW.search(r[k]) for k in ROW_LABELS if k not in ("t", "kind"))


def redact(obj, removed: set[str], evidence: bool = False):
    """Drop Street fields and Street / sell-side rows, and scrub free text that quotes Street figures."""
    if isinstance(obj, list):
        out = []
        for r in obj:
            if isinstance(r, dict) and (street_row(r) if evidence else (str(r.get("t", "")).lower() in ("street", "cons")
                                       or str(r.get("kind", "")).lower().startswith(("street", "consensus", "am_street")))):
                removed.add("rows:street")
                continue
            out.append(redact(r, removed, evidence))
        return out
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if CONS_FIELD.search(k):
                removed.add(k)
                out[k] = None
            else:
                out[k] = redact(v, removed, evidence)
        return out
    if isinstance(obj, str) and len(obj) > 20 and CONS_TEXT.search(obj) and re.search(r"\d", obj):
        removed.add("text:street")
        return "[removed: quotes Street figures]"
    return obj


# Datasets of sourced evidence rows, where a row from a broker or aggregator is dropped whole.
EVIDENCE = re.compile(r"^(datapoints|debates|search_evidence|evidence|notes|claims|reference|muse|ai_evidence|print_q\d|preview|market|mkt_main|rx_main|mm_attr|ranges)$")


ID_FIXES = {"DASH": [("front.js", "pd-chart")]}


def dashboard_bundle(t: str, d: Path) -> dict:
    """A twin from a sync bundle folder: the live page, its scripts (page files and _blob/) and every dataset."""
    dest = OUT / "twins" / t.lower()
    if dest.exists():
        shutil.rmtree(dest)
    (dest / "_blob").mkdir(parents=True)
    texts, page_files = [], {}
    for f in sorted(d.iterdir()):
        if f.suffix in (".html", ".js") and f.is_file():
            page_files[f.name] = f
    for f in sorted((d / "_blob").glob("*")) if (d / "_blob").exists() else []:
        page_files["_blob/" + f.name] = f
    for rel, f in page_files.items():
        txt = f.read_text().replace("'/_blob/'", "'_blob/'").replace('"/_blob/', '"_blob/').replace("'/_blob/", "'_blob/")
        texts.append(txt)
        (dest / ("page.html" if rel == "index.html" else rel)).write_text(txt)
    # Hosting fix for a confirmed bug in the live page: the newer tier creates an element whose id the page already uses
    # (DASH: 'pd-chart' is both the Peers chart and the end-2027 price chart), so the Peers chart stays blank on claude.ai
    # too. The tier's copy gets its own id in the hosted page.
    patches = []
    for fname, ident in ID_FIXES.get(t, []):
        f = dest / fname
        txt = f.read_text()
        n = txt.count(f"'{ident}'")
        f.write_text(txt.replace(f"'{ident}'", f"'{ident}-tier'"))
        patches.append(f"{fname}: id {ident} -> {ident}-tier ({n} references)")
    texts = [f.read_text() for f in dest.rglob("*") if f.is_file()]
    alltext = "\n".join(texts)
    recs = json.loads((d / "_datasets.json").read_text())
    data, sources, removed, missing, upd = {}, {}, set(), [], []
    for r in recs:
        k, src = r["id"], (r["data"].get("source") or {})
        upd.append(r.get("updatedAt", "")[:10])
        f = d / f"{k}.json" if (d / f"{k}.json").exists() else d / src.get("name", f"{k}.json")
        if not f.exists():
            missing.append(k)
            continue
        # Live dashboards are published as they are (Thomas, 15 Dec 2026: keep their Street comparisons).
        data[k] = json.loads(f.read_text())
        sources[k] = {"path": f"{d.parent.parent.name}/{f.relative_to(d.parent.parent)}", "sha256": sha(f)}
    (dest / "data.js").write_text("window.__TW_DATA=" + json.dumps(data, separators=(",", ":"), allow_nan=False, default=str) + ";\n")
    have = {f.name for f in (d / "_blob").glob("*")} if (d / "_blob").exists() else set()
    ds_blobs = {(r["data"].get("source") or {}).get("url", "").rsplit("/", 1)[-1] for r in recs}
    loaded = set(re.findall(r"_blob/([a-f0-9]{32})", alltext)) | {i for grp in re.findall(r"\bU = \[([^\]]*)\]", alltext) for i in re.findall(r"[a-f0-9]{32}", grp)}
    missing_scripts = sorted(loaded - have - ds_blobs)
    return {"ticker": t, "missing_scripts": missing_scripts, "patches": patches, "page": {"path": f"{d.parent.parent.name}/{(d / 'index.html').relative_to(d.parent.parent)}", "sha256": sha(d / "index.html")},
            "datasets": sources, "missing": sorted(missing), "removed": sorted(removed), "as_of": max(u for u in upd if u) if upd else None,
            "source": "bundle"}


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


# Variants that are not the name's main forecast workbook: previews, evidence-only and single-engine side builds, work files.
SKIP_VARIANT = re.compile(r"PREVIEW|_ev\.xlsx$|_search_engine|^work_|~\$", re.I)


def latest_forecast(t: str) -> Path | None:
    """The newest forecast workbook for a name: refreshed copies are saved as '<T>_model_forecast (Q3 26 actuals, 10-Q).xlsx',
    '<T>_model_forecast_scenarios (...)', '<T>_model_forecast (rebuilt ...)' and so on beside the original."""
    c = [p for p in (SMB / t).glob(f"{t}_model_forecast*.xlsx") if not SKIP_VARIANT.search(p.name)]
    return max(c, key=lambda p: (p.stat().st_mtime, len(p.name))) if c else None


def workbook(t: str) -> dict | None:
    import openpyxl
    src = latest_forecast(t)
    if src is None:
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
    bundle = Path(argv[argv.index("--bundle") + 1]).expanduser() if "--bundle" in argv else None
    if bundle and bundle.suffix in (".tgz", ".gz"):
        import tarfile, tempfile
        tmp = Path(tempfile.mkdtemp(prefix=bundle.stem + "_")) / bundle.name.split(".")[0]
        with tarfile.open(bundle) as tf:
            tf.extractall(tmp, filter="data")
        man["bundle_sha256"] = sha(bundle)
        bundle = tmp
    twins = {p.name.removeprefix("dashboard_").upper(): p for p in sorted((bundle / "data").glob("dashboard_*"))} if bundle else {}
    man["bundle"] = bundle.name if bundle else None
    for t in sorted(set(DASHBOARDS) | set(twins)):
        man["dashboards"][t] = dashboard_bundle(t, twins[t]) if t in twins else dashboard(t, *DASHBOARDS[t])
        m = man["dashboards"][t]
        print(f"twin  {t:6s} {len(m['datasets']):3d} datasets  missing={m['missing']}  removed={len(m['removed'])}")
    for d in sorted(p for p in SMB.iterdir() if p.is_dir() and p.name.isupper() and p.name != "TEST"):
        t = d.name
        w = workbook(t)
        if w is None:
            continue
        man["workbooks"][t] = w
        print(f"model {t:6s} {Path(w['source']['path']).name}  sheets={w['sheets']} blanked={len(w['blanked_cells'])}")
    from . import thesis
    from .thesis import build as theses
    thesis.BUNDLE = bundle
    (OUT / "theses.json").write_text(json.dumps(theses(), indent=1, default=float))
    (OUT / "manifest.json").write_text(json.dumps(man, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
