"""Copy the published twin dashboards and workbooks into the built site (runs after `observable build`).

dist/twins/<t>/index.html  a read-only copy of the twin dashboard, run by site/twins_rt/rt.js on the snapshot in data.js
dist/models/<T>_model.xlsx the clean workbook
"""
from __future__ import annotations

import html
import json
import re
import shutil

from .prov import ROOT

PUB = ROOT / "published"
DIST = ROOT / "site" / "dist"
RT = ROOT / "site" / "twins_rt"

# Content tag for the runtime files, so a browser holding an older copy picks up changes at once.
import hashlib
RTV = hashlib.sha256((RT / "rt.css").read_bytes() + (RT / "rt.js").read_bytes()).hexdigest()[:10]

TITLES = {"ADMKT": "US advertising market", "ANT": "Anthropic"}


def manifest() -> dict:
    return json.loads((PUB / "manifest.json").read_text())


def wrap(t: str, m: dict, model: str | None) -> str:
    page = (PUB / "twins" / t.lower() / "page.html").read_text()
    page = re.sub(r"<script(?![^>]*\bsrc=)([^>]*)>", r'<script type="text/tw"\1>', page)
    page = re.sub(r'<script([^>]*?)\bsrc="(?!\.\./_rt/)([^"]+)"([^>]*)>', r'<script type="text/tw" data-src="\2"\1\3>', page)
    name = TITLES.get(t, t)
    dl = f'<a class="rt-dl" href="../../{model}" download>Download the {t} model (.xlsx)</a>' if model else ""
    gaps = f' · {len(m["missing"])} panel(s) not in this snapshot' if m["missing"] else ""
    if m.get("missing_scripts"):
        gaps += " · Thesis and valuation tabs not in this snapshot"
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(name)} twin · Thomas Allen</title>
<link rel="stylesheet" href="../_rt/rt.css?v={RTV}">
<script src="../_rt/d3.min.js"></script><script src="./data.js?v={m.get("as_of")}"></script><script src="../_rt/rt.js?v={RTV}"></script>
</head><body>
<div class="rt-bar"><a href="../../coverage.html">← Coverage</a><span><b>{html.escape(name)}</b> digital twin</span>
<span class="rt-meta">Read-only snapshot as of {m["as_of"]}{gaps} · Personal research, not investment advice</span>{dl}</div>
<div id="dash-root">
{page}
</div></body></html>
"""


def build() -> dict:
    man = manifest()
    out = DIST / "twins"
    if out.exists():
        shutil.rmtree(out)
    (out / "_rt").mkdir(parents=True)
    shutil.copy(RT / "rt.js", out / "_rt" / "rt.js")
    shutil.copy(RT / "rt.css", out / "_rt" / "rt.css")
    shutil.copy(ROOT / "site" / "node_modules" / "d3" / "dist" / "d3.min.js", out / "_rt" / "d3.min.js")
    for t, m in man["dashboards"].items():
        d = out / t.lower()
        d.mkdir()
        src = PUB / "twins" / t.lower()
        for f in src.rglob("*"):
            if f.is_file() and f.name != "page.html":
                (d / f.relative_to(src)).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(f, d / f.relative_to(src))
        hashed = sorted((DIST / "_file" / "models").glob(f"{t}_model.*.xlsx"))
        (d / "index.html").write_text(wrap(t, m, str(hashed[0].relative_to(DIST)) if hashed else None))
    return man
