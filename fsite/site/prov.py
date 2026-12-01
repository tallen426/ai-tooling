"""Number provenance for the site.

Every number the site shows is produced by `Reg`, which returns an HTML span carrying an id and records,
for that id, the committed file the value comes from (path + sha256), a locator that finds the value in the
file, and the format applied. `resolve()` re-reads the file through the locator and re-formats the value;
`fsite.site.check` calls it for every span in the built HTML, so a number that is typed by hand, stale, or
pointed at the wrong row fails the build.

Locator kinds
  cell   one row of a table (parquet/csv) selected by key columns, one column
  json   a path into a JSON file
  agg    an aggregate over the rows of a table that match `where` (count, mean, sum, nunique, count_cmp)
  expr   a named row expression (e.g. signed error = p50 / actual - 1)
  const  literal text that must appear verbatim in a file (rule texts, fixed protocol settings)
"""
from __future__ import annotations

import hashlib
import html
import json
import math
from functools import lru_cache
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]

QUARTER_NAMES = {"03": "Q1", "06": "Q2", "09": "Q3", "12": "Q4"}


def _qlabel(v) -> str:
    s = str(v)[:10]
    return f"{QUARTER_NAMES[s[5:7]]} {s[2:4]}"


FMT = {
    "mm": lambda v: f"{v:,.0f}",            # $mm or millions, no decimals
    "mm1": lambda v: f"{v:,.1f}",
    "eps": lambda v: f"{v:.2f}",
    "pct1": lambda v: f"{v * 100:.1f}%",
    "spct1": lambda v: f"{v * 100:+.1f}%",
    "pct0": lambda v: f"{v * 100:.0f}%",
    "x2": lambda v: f"{v:.2f}",
    "x3": lambda v: f"{v:.3f}",
    "skill": lambda v: f"{v:+.2f}",
    "int": lambda v: f"{int(round(v)):,}",
    "date": lambda v: str(pd.Timestamp(v).date()) if not isinstance(v, str) else v[:10],
    "q": _qlabel,
    "hex8": lambda v: str(v)[:8],
    "hex12": lambda v: str(v)[:12],
    "str": lambda v: str(v),
    "hours": lambda v: f"{v:,.0f}",
    "yesno": lambda v: "yes" if v else "no",
}

# Row expressions available to `expr` locators. Kept small and named so the checker recomputes them.
EXPR = {
    "signed_err": lambda r: r["p50"] / r["actual"] - 1,
    "signed_err_cons": lambda r: r["consensus"] / r["actual"] - 1,
    "band_width": lambda r: (r["p90"] - r["p10"]) / r["p50"],
}


def sha256(rel: str) -> str:
    return _sha(rel, (ROOT / rel).stat().st_mtime_ns)


@lru_cache(maxsize=None)
def _sha(rel: str, _mtime: int) -> str:
    return hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()


@lru_cache(maxsize=None)
def _table(rel: str) -> pd.DataFrame:
    p = ROOT / rel
    return pd.read_parquet(p) if p.suffix == ".parquet" else pd.read_csv(p)


@lru_cache(maxsize=None)
def _json(rel: str):
    return json.loads((ROOT / rel).read_text())


def _norm(v):
    if isinstance(v, pd.Timestamp):
        return v.isoformat()
    if hasattr(v, "item"):
        return v.item()
    return v


def _match(df: pd.DataFrame, where: dict) -> pd.DataFrame:
    m = pd.Series(True, index=df.index)
    for k, v in where.items():
        col = df[k]
        if isinstance(v, list):
            m &= col.astype(str).isin([str(x) for x in v])
        elif isinstance(v, bool) or v is None:
            m &= (col.isna() if v is None else col.fillna(not v).astype(bool) == v)
        else:
            m &= col.astype(str) == str(v)
    return df[m]


def value(loc: dict):
    """Re-derive the raw value a locator points at."""
    k = loc["kind"]
    if k == "const":
        txt = (ROOT / loc["file"]).read_text()
        if loc["text"] not in txt:
            raise LookupError(f"const text {loc['text']!r} not in {loc['file']}")
        return loc["text"]
    if k == "filehash":
        return sha256(loc["file"])
    if k == "jcount":
        x = _json(loc["file"])
        for p in loc["path"]:
            x = x[p]
        inc = [i for i in x if not isinstance(i, dict) or all(i.get(a) == b for a, b in loc.get("where", {}).items())
               and not any(i.get(a) == b for a, b in loc.get("exclude", {}).items())]
        return len(inc)
    if k == "json":
        x = _json(loc["file"])
        for p in loc["path"]:
            x = x[p]
        return x
    df = _table(loc["file"])
    if k in ("cell", "expr"):
        rows = _match(df, loc["where"])
        if len(rows) != 1:
            raise LookupError(f"{loc['file']} {loc['where']}: {len(rows)} rows, need exactly 1")
        r = rows.iloc[0]
        return _norm(r[loc["col"]]) if k == "cell" else float(EXPR[loc["expr"]](r))
    if k == "agg":
        rows = _match(df, loc.get("where", {}))
        if "notna" in loc:
            rows = rows[rows[loc["notna"]].notna()]
        a = loc["agg"]
        if a == "count":
            return int(len(rows))
        if a == "nunique":
            return int(rows[loc["col"]].nunique())
        if a == "mean":
            return float(rows[loc["col"]].mean())
        if a == "sum":
            return float(rows[loc["col"]].sum())
        if a == "count_cmp":  # rows where col_a < col_b (both present)
            x, y = rows[loc["a"]], rows[loc["b"]]
            ok = x.notna() & y.notna()
            return int((x[ok] < y[ok]).sum())
        if a == "count_true":
            return int(rows[loc["col"]].fillna(False).astype(bool).sum())
        raise ValueError(a)
    raise ValueError(k)


def fmt(v, f: str) -> str:
    return FMT[f](v)


class Reg:
    """Registry of displayed values. One instance per site build."""

    def __init__(self):
        self.items: dict[str, dict] = {}

    def _add(self, loc: dict, f: str, link: str | None = None, cls: str = "") -> str:
        v = value(loc)
        if v is None or (isinstance(v, float) and math.isnan(v)):
            return '<span class="na">–</span>'
        text = fmt(v, f)
        nid = f"n{len(self.items) + 1}"
        self.items[nid] = {"text": text, "fmt": f, "file": loc["file"], "sha256": sha256(loc["file"]), "loc": loc}
        title = html.escape(f"{loc['file']} · {loc['kind']}")
        inner = html.escape(text)
        if link:
            inner = f'<a href="{html.escape(link)}" rel="noopener">{inner}</a>'
        c = f' class="{cls}"' if cls else ""
        return f'<span data-n="{nid}" title="{title}"{c}>{inner}</span>'

    # --- convenience wrappers -------------------------------------------------------------------
    def cell(self, file, where, col, f, link=None, cls=""):
        return self._add({"kind": "cell", "file": file, "where": where, "col": col}, f, link, cls)

    def expr(self, file, where, expr, f, cls=""):
        return self._add({"kind": "expr", "file": file, "where": where, "expr": expr}, f, None, cls)

    def json(self, file, path, f, link=None):
        return self._add({"kind": "json", "file": file, "path": list(path)}, f, link)

    def agg(self, file, agg, f, where=None, col=None, a=None, b=None, notna=None):
        loc = {"kind": "agg", "file": file, "agg": agg, "where": where or {}}
        for k, v in (("col", col), ("a", a), ("b", b), ("notna", notna)):
            if v is not None:
                loc[k] = v
        return self._add(loc, f)

    def jcount(self, file, path, where=None, exclude=None):
        return self._add({"kind": "jcount", "file": file, "path": list(path), "where": where or {}, "exclude": exclude or {}}, "int")

    def filehash(self, file):
        return self._add({"kind": "filehash", "file": file}, "hex12")

    def const(self, text, file="DECISIONS.md"):
        return self._add({"kind": "const", "file": file, "text": text}, "str")

    def raw(self, loc):
        """The raw value, for logic in the generator (never displayed directly)."""
        return value(loc)

    def dump(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        files = sorted({i["file"] for i in self.items.values()})
        path.write_text(json.dumps({"files": {f: sha256(f) for f in files}, "values": self.items}, indent=0, default=_norm))


def check_item(nid: str, item: dict, shown: str) -> str | None:
    """Return an error string, or None if the displayed text is reproduced from its file."""
    if shown != item["text"]:
        return f"{nid}: page shows {shown!r} but registry has {item['text']!r}"
    if not (ROOT / item["file"]).exists():
        return f"{nid}: source file missing: {item['file']}"
    if sha256(item["file"]) != item["sha256"]:
        return f"{nid}: {item['file']} changed since the page was generated"
    try:
        again = fmt(value(item["loc"]), item["fmt"])
    except Exception as e:  # noqa: BLE001
        return f"{nid}: locator failed: {e}"
    if again != shown:
        return f"{nid}: {item['file']} gives {again!r}, page shows {shown!r}"
    return None


def chart_file(name: str, rows: list[dict], inputs: list[str], generator: str) -> dict:
    """Chart data with its provenance header. The checker regenerates and compares it."""
    return {"_provenance": {"generator": generator, "inputs": {f: sha256(f) for f in inputs}},
            "rows": [{k: _norm(v) for k, v in r.items()} for r in rows]}
