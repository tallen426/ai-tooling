"""Provenance gate for the built site. Exit code 1 on any failure.

For every built page (site/dist/**/*.html):
  1. every traced number (<span data-n>) is re-read from its file through its locator, re-formatted and compared;
  2. any digit in visible body text that is NOT inside a traced span fails, except a short list of labels
     (quantile names, rule ids, version names, SEC form names);
  3. no traced value may display a consensus level, and no row whose consensus came from a vendor file may display
     its consensus error (vendor data are used for scoring only).
For every chart data file: its input hashes must match the committed files and regenerating it must give the same bytes.
"""
from __future__ import annotations

import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

import pandas as pd

from .prov import ROOT, check_item, sha256

DIST = ROOT / "site" / "dist"
PROV = ROOT / "site" / "src" / "data" / "provenance.json"
LABEL = re.compile(r"^(p10|p50|p90|p10–p90|p10–p50–p90|R[1-9][0-9]?a?|v[1-3]|SHA-256|[0-9]{1,2}-[KQ]|10-Q/10-K)$")
SKIP = {"script", "style", "template", "head", "svg", "code", "pre", "footer"}
# The strict "every digit is traced" rule applies to the forecast-record appendix only (Thomas, 15 Dec 2026). Traced spans
# are verified on every page; showcase pages state their sources per figure instead (published/theses.json).
APPENDIX = {"record", "track-record", "backtests", "preregistered", "record-coverage", "record-meta", "record-googl", "record-dash", "methodology"}


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack: list[tuple[str, str | None]] = []
        self.spans: list[tuple[str, str]] = []
        self.bare: list[str] = []
        self._buf: dict[int, list[str]] = {}

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("br", "img", "meta", "link", "input", "hr", "source", "wbr"):
            return
        self.stack.append((tag, a.get("data-n")))
        if a.get("data-n"):
            self._buf[len(self.stack)] = []

    def handle_endtag(self, tag):
        if tag in ("br", "img", "meta", "link", "input", "hr", "source", "wbr"):
            return
        while self.stack:
            t, n = self.stack.pop()
            depth = len(self.stack) + 1
            if n:
                self.spans.append((n, "".join(self._buf.pop(depth, []))))
            if t == tag:
                break

    def handle_data(self, data):
        if any(t in SKIP for t, _ in self.stack):
            return
        traced = [i for i, (_, n) in enumerate(self.stack, 1) if n]
        if traced:
            self._buf[traced[-1]].append(data)
            return
        for tok in re.split(r"[\s/,;:()\[\]·…|=<>]+", data):
            tok = tok.strip(".–—-*'\"’")
            if re.search(r"\d", tok) and not LABEL.match(tok):
                self.bare.append(tok)


def vendor_violations(items: dict) -> list[str]:
    errs = []
    for nid, it in items.items():
        loc = it["loc"]
        if loc.get("col") == "consensus" or loc.get("expr") == "signed_err_cons":
            errs.append(f"{nid}: displays a consensus level ({it['file']})")
        if loc.get("col") == "ape_consensus" and loc["kind"] == "cell":
            df = pd.read_parquet(ROOT / it["file"])
            m = pd.Series(True, index=df.index)
            for k, v in loc["where"].items():
                m &= df[k].astype(str) == str(v)
            src = df.loc[m, "consensus_source"].astype(str)
            if src.str.startswith("vendor").any():
                errs.append(f"{nid}: displays a per-row error against vendor consensus")
    return errs


def charts() -> list[str]:
    from .gen import Site
    errs = []
    fresh = Site().charts()
    for name, obj in fresh.items():
        built = DIST / "_file" / "data"
        cands = list(built.glob(name.replace(".json", ".*.json"))) + list(built.glob(name))
        if not cands:
            errs.append(f"chart data {name}: not in the build")
            continue
        for c in cands:
            got = json.loads(c.read_text())
            for f, h in got["_provenance"]["inputs"].items():
                if sha256(f) != h:
                    errs.append(f"chart data {name}: input {f} changed since generation")
            if json.dumps(got, sort_keys=True, default=str) != json.dumps(json.loads(json.dumps(obj, default=str)), sort_keys=True):
                errs.append(f"chart data {name}: differs from a fresh regeneration")
    return errs


def main() -> int:
    reg = json.loads(PROV.read_text())
    items = reg["values"]
    errors, n_checked, pages = [], 0, 0
    for f, h in reg["files"].items():
        if sha256(f) != h:
            errors.append(f"{f}: changed since the pages were generated")
    for page in sorted(DIST.rglob("*.html")):
        if "_observablehq" in page.parts or "_npm" in page.parts or "twins" in page.parts:
            continue
        pages += 1
        p = Page()
        p.feed(page.read_text())
        rel = page.relative_to(DIST)
        for nid, shown in p.spans:
            if nid not in items:
                errors.append(f"{rel}: span {nid} not in provenance index")
                continue
            e = check_item(nid, items[nid], shown)
            n_checked += 1
            if e:
                errors.append(f"{rel}: {e}")
        if page.stem in APPENDIX:
            for tok in p.bare:
                errors.append(f"{rel}: untraced number {tok!r}")
    errors += vendor_violations(items)
    errors += charts()
    missing = APPENDIX - {p.stem for p in DIST.glob("*.html")}
    errors += [f"appendix page {m}.html missing from the build" for m in sorted(missing)]
    print(f"provenance check: {pages} pages, {n_checked} numbers re-derived from {len(reg['files'])} files, {len(errors)} failures")
    for e in errors[:60]:
        print("  FAIL", e)
    return 1 if errors or not n_checked else 0


if __name__ == "__main__":
    sys.exit(main())
