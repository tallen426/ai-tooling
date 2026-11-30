"""Tie-out: every historical figure in each sec-model-builder model must match the EDGAR XBRL fact
it claims to come from, to the reported unit.

For each `<T>_model.xlsx`:
  1. Every MODEL hardcode in an actual (non-E) column must have a SOURCES row. Otherwise: UNSOURCED_HARDCODE.
  2. MODEL cell × scale × sign must equal SOURCES 'Value as filed'. Otherwise: MODEL_VS_SOURCES (a hand edit).
  3. For XBRL-sourced rows, 'Value as filed' must equal the fact with the same concept, period and dimensions
     in that accession's XBRL instance (as originally reported), within half the reported unit
     (0.5 × 10^-decimals). Otherwise: VALUE_MISMATCH, SIGN_FLIP or FACT_NOT_FOUND.
Non-XBRL rows (KPIs quoted from press releases or filing text, guidance) are counted, not tested here.
They are checked against the Ex-99.1 text in the guidance/KPI step.

Usage: python -m fsite.tieout [TICKER ...]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import openpyxl
import pandas as pd

from .edgar import SMB, companyfacts, coverage, instance_path, parse_instance
from .provenance import ROOT

OUT = ROOT / "data" / "tieout"
ACC_RE = re.compile(r"^\d{10}-\d{2}-\d{6}$")
NUM_RE = re.compile(r"^=?\s*\+?\s*(-?\d+(?:\.\d+)?)")


def _num(v):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(v)
    return None


def _embedded_constant(formula: str) -> float | None:
    m = NUM_RE.match(formula or "")
    return float(m.group(1)) if m else None


def _norm_dims(s) -> str:
    if s is None or (isinstance(s, float) and pd.isna(s)) or str(s).strip() in ("", "None", "nan"):
        return ""
    parts = re.split(r"\s*[;|]\s*|\s*,\s*(?=[\w-]+:[\w-]+=)", str(s).strip())
    return ";".join(sorted(p.strip() for p in parts if p.strip()))


_CF: dict[str, pd.DataFrame] = {}


def _companyfacts(ticker: str, cik: int) -> pd.DataFrame:
    if ticker not in _CF:
        _CF[ticker] = companyfacts(ticker, cik)
    return _CF[ticker]


def tie_ticker(ticker: str, cik: int) -> pd.DataFrame:
    path = SMB / "output" / ticker / f"{ticker}_model.xlsx"
    wb = openpyxl.load_workbook(path, read_only=False, data_only=False)
    model, src = wb["MODEL"], wb["SOURCES"]
    hdr = [c.value for c in model[3]]
    est_cols = {i + 1 for i, h in enumerate(hdr) if isinstance(h, str) and h.strip().endswith("E")}

    rows = list(src.iter_rows(values_only=True))
    cols = rows[0]
    S = pd.DataFrame(rows[1:], columns=cols)
    out = []
    sourced = set(S["Cell"].dropna())

    # 1. unsourced hardcodes in actual columns
    for row in model.iter_rows(min_row=6):
        for c in row:
            if c.column < 3 or c.column in est_cols:
                continue
            if _num(c.value) is not None and c.coordinate not in sourced:
                label = str(model.cell(c.row, 2).value or "")
                chk = "ASSUMPTION_INPUT" if "assumption" in label.lower() else "UNSOURCED_HARDCODE"
                out.append({"ticker": ticker, "cell": c.coordinate, "line_item": label,
                            "period": hdr[c.column - 1], "check": chk, "model_value": c.value})

    by_acc: dict[str, pd.DataFrame] = {}
    for _, r in S.iterrows():
        how = str(r["How entered"] or "")
        cell = r["Cell"]
        mc = model[cell] if cell else None
        mv = mc.value if mc is not None else None
        filed = _num(r["Value as filed"])
        scale, sign = _num(r["Scale"]) or 1.0, _num(r["Sign"]) or 1.0
        base = {"ticker": ticker, "cell": cell, "line_item": r["Line item"], "period": r["Period"], "section": r["Section"],
                "concept": r["XBRL concept"], "context": r["Context"], "dims": _norm_dims(r["Dimension / locator"]),
                "accession": r["Accession"], "form": r["Form"], "how": how, "value_as_filed": filed}
        if how.startswith("Hardcode (guidance)") or r["Section"] == "GUIDANCE":
            out.append({**base, "check": "NOT_TESTED_GUIDANCE"})
            continue

        # 2. model cell vs SOURCES
        m_num = _num(mv) if how == "Hardcode" else _embedded_constant(mv if isinstance(mv, str) else None)
        if m_num is None and _num(mv) is not None:
            m_num = _num(mv)
        if filed is not None and m_num is not None:
            mx = m_num * scale * sign
            if abs(mx - filed) > max(0.5 * scale, 1e-9):
                ratio = filed / mx if mx else float("inf")
                # SOURCES records scale 1 for a figure filed in thousands (or raw shares): the model value is
                # right once the unit is fixed, but the provenance record is wrong. A 10:1 / 20:1 etc. ratio on
                # a per-share or share-count row is a stock-split restatement (breaks "as originally reported").
                if any(abs(ratio - k) <= 1e-3 * k for k in (1e3, 1e6, 1e9)):
                    chk = "SOURCES_SCALE_LABEL"
                elif any(abs(ratio - k) <= 1e-3 * k or abs(ratio - 1 / k) <= 1e-3 / k for k in (2, 3, 4, 5, 10, 15, 20, 50)):
                    chk = "SPLIT_ADJUSTED"
                else:
                    chk = "MODEL_VS_SOURCES"
                out.append({**base, "check": chk, "model_value": mv, "model_x_scale": mx, "ratio": ratio})
        elif filed is not None and m_num is None:
            out.append({**base, "check": "MODEL_CELL_UNREADABLE", "model_value": mv})

        # 3. SOURCES vs XBRL instance
        concept, acc = str(r["XBRL concept"] or ""), str(r["Accession"] or "")
        if concept.startswith("kpi:") or not ACC_RE.match(acc):
            out.append({**base, "check": "NOT_XBRL"})
            continue
        if acc not in by_acc:
            ip = instance_path(ticker, cik, acc)
            by_acc[acc] = parse_instance(str(ip)) if ip else None
        facts = by_acc[acc]
        ctxs = str(r["Context"])
        if facts is None:
            # The claimed accession (S-1, 6-K) carries no XBRL financials. Try company facts from any filing:
            # a match proves the number, but not "as originally reported" in the claimed document.
            if base["dims"]:
                out.append({**base, "check": "NO_XBRL_IN_CLAIMED_FILING"})
                continue
            cf = _companyfacts(ticker, cik)
            s, _, e = ctxs.partition("..")
            m = cf[(cf["concept"] == concept) & (cf["end"] == (e or s)) &
                   ((cf["start"] == s) if e else cf["start"].isna())] if filed is not None else cf.iloc[0:0]
            k_hit = next((k for k in (1, 1e3, 1e6) if not m.empty and
                          ((m["val"] - filed * k).abs() <= max(1e-6 * abs(filed * k), 0.5)).any()), None)
            if k_hit is not None:
                out.append({**base, "check": "OK_IN_LATER_FILING" if k_hit == 1 else "OK_IN_LATER_FILING_SCALE_LABEL",
                            "ratio": k_hit, "alt_tag": ",".join(sorted(set(m["accession"])))[:120]})
            else:
                out.append({**base, "check": "NO_XBRL_IN_CLAIMED_FILING"})
            continue
        if " less " in ctxs:
            # Derived period, e.g. "2024-01-01..2024-06-30 less 2024-04-01..2024-06-30 (Q1 = 6M YTD - Q2)"
            a_ctx, b_ctx = ctxs.split(" less ")[0].strip(), ctxs.split(" less ")[1].split(" (")[0].strip()
            fa = facts[(facts["concept"] == concept) & (facts["dims"] == base["dims"])]
            va, vb = fa[fa["period"] == a_ctx]["val"], fa[fa["period"] == b_ctx]["val"]
            if va.empty or vb.empty:
                out.append({**base, "check": "FACT_NOT_FOUND"})
            elif filed is not None and abs((va.iloc[0] - vb.iloc[0]) - filed) <= max(1e-6 * abs(filed), 0.5):
                out.append({**base, "check": "OK_DERIVED", "xbrl_value": va.iloc[0] - vb.iloc[0]})
            else:
                out.append({**base, "check": "VALUE_MISMATCH", "xbrl_value": va.iloc[0] - vb.iloc[0]})
            continue
        hit = facts[(facts["concept"] == concept) & (facts["period"] == ctxs) & (facts["dims"] == base["dims"])]
        if hit.empty:
            # Filers often add ConsolidationItemsAxis=OperatingSegments to segment facts: same fact.
            want = set(base["dims"].split(";")) - {""}
            eq = facts[(facts["concept"] == concept) & (facts["period"] == ctxs)]
            eq = eq[eq["dims"].map(lambda d: set(d.split(";")) - {""} - {x for x in d.split(";") if "ConsolidationItemsAxis=" in x} == want)]
            if not eq.empty and filed is not None and ((eq["val"] - filed).abs() <= max(1e-6 * abs(filed), 0.5)).any():
                out.append({**base, "check": "OK_EXTRA_CONSOLIDATION_AXIS", "xbrl_value": eq.iloc[0]["val"]})
                continue
            # Same number filed under another tag/context? Distinguishes a tagging choice from a wrong number.
            alt = facts[(facts["val"] - (filed or 0)).abs() <= max(1e-6 * abs(filed or 0), 0.005)] if filed is not None else facts.iloc[0:0]
            alt = alt[alt["period"] == str(r["Context"])] if not alt.empty else alt
            if not alt.empty:
                a = alt.iloc[0]
                out.append({**base, "check": "VALUE_UNDER_OTHER_TAG", "xbrl_value": a["val"],
                            "alt_tag": f'{a["concept"]} [{a["dims"]}]'})
            else:
                out.append({**base, "check": "FACT_NOT_FOUND"})
            continue
        x = hit.iloc[0]
        dec = x["decimals"]
        tol = 0.5 * 10 ** (-int(dec)) if dec not in (None, "INF") and str(dec).lstrip("-").isdigit() else 1e-9
        vals = hit["val"].unique()
        if filed is not None and any(abs(filed - v) <= tol for v in vals):
            out.append({**base, "check": "OK", "xbrl_value": x["val"], "decimals": dec})
        elif filed is not None and any(abs(filed + v) <= tol for v in vals):
            out.append({**base, "check": "SIGN_FLIP", "xbrl_value": x["val"], "decimals": dec})
        else:
            out.append({**base, "check": "VALUE_MISMATCH", "xbrl_value": x["val"], "decimals": dec})
    return pd.DataFrame(out)


def main(tickers: list[str]) -> None:
    cov = coverage()
    OUT.mkdir(parents=True, exist_ok=True)
    for t in tickers or sorted(cov):
        try:
            df = tie_ticker(t, cov[t])
        except Exception as e:  # report, never hide
            print(f"{t}: ERROR {type(e).__name__}: {e}", flush=True)
            continue
        df.to_csv(OUT / f"{t}.csv", index=False)
        print(t, df["check"].value_counts().to_dict(), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
