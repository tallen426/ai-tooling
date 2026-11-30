"""Phase 3 leakage tests. Each FAILS if any input the backtest consumed post-dates its as-of date."""
import json
import re
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
BT = ROOT / "data" / "backtests"
TWIN = Path.home() / "Claude/digital-twin"
POINTS = sorted(p for p in BT.glob("*_????-??-??.json")) if BT.exists() else []


def _points():
    if not POINTS:
        pytest.skip("no backtest points yet")
    for p in POINTS:
        rec = json.loads(p.read_text())
        if "skipped" in rec:
            continue
        log = pd.read_parquet(BT / f"{rec['entity']}_{rec['quarter']}_consumed.parquet")
        yield rec, log


def test_no_consumed_row_after_as_of():
    for rec, log in _points():
        late = log[pd.to_datetime(log["effective_known_at"]) > pd.Timestamp(rec["as_of"])]
        assert late.empty, f"{rec['entity']} {rec['quarter']}: {len(late)} rows known after as-of {rec['as_of']}"


def test_target_quarter_actuals_never_consumed():
    for rec, log in _points():
        own = log[(log["entity"] == rec["entity"]) & (log["period_end"].str[:10] == rec["quarter"]) &
                  log["obs_kind"].isin(["reported", "derived"])]
        assert own.empty, f"{rec['entity']} {rec['quarter']}: the target quarter's own reported values were visible"


def test_reported_rows_only_after_their_edgar_print():
    ev = pd.read_parquet(ROOT / "data/warehouse/earnings_events.parquet")
    pr = ev.assign(qe=ev["quarter_end"]).set_index(["ticker", "qe"])["print_utc"]
    for rec, log in _points():
        hard = log[log["obs_kind"].isin(["reported", "derived"])]
        for (ent, pe), _ in hard.groupby(["entity", hard["period_end"].str[:10]]):
            if (ent, pe) in pr.index:
                p = pd.Timestamp(pr[(ent, pe)]).tz_convert("America/New_York").tz_localize(None).normalize()
                assert p <= pd.Timestamp(rec["as_of"]), f"{rec['entity']} {rec['quarter']}: {ent} {pe} printed {p} > as-of"


def _macro_map():
    m = {}
    for y in (TWIN / "ontology" / "macro").glob("*.yaml"):
        for ent, leaf, ser in re.findall(r"entity: (\w+), leaf: ([\w.]+), series: (\w+)", y.read_text()):
            m[(ent, leaf)] = ser
    m.update({("FX", "usd_per_cad"): "DEXCAUS"})
    return m


def test_macro_inputs_match_alfred_vintage_at_as_of():
    vint = pd.read_parquet(ROOT / "data/warehouse/macro_vintages.parquet")
    vint["date"] = pd.to_datetime(vint["date"])
    vint["value"] = vint["value"].astype(float)
    vint["m"] = vint["date"].dt.to_period("M")
    mm, checked = _macro_map(), 0
    for rec, log in _points():
        macro = log[log["entity"].isin(["US", "FX"])].copy()
        macro["series"] = [mm.get((e, l)) for e, l in zip(macro["entity"], macro["leaf"])]
        v = vint[vint["vintage_as_of"] == rec["as_of"]]
        macro = macro[macro["series"].isin(set(v["series"]))]
        if macro.empty:
            continue
        bad = macro[~macro["alfred_vintage"].fillna(False).astype(bool)]
        assert bad.empty, f"{rec['entity']} {rec['quarter']}: {len(bad)} macro rows not rebuilt from ALFRED, e.g. {bad.iloc[0].to_dict()}"
        macro["pe"] = pd.to_datetime(macro["period_end"].str[:10])
        macro["m"] = macro["pe"].dt.to_period("M")
        # store-row grain: more than one row per month means daily/weekly rows, compared with the same ALFRED observation
        grain = macro.groupby(["entity", "leaf", "m"]).size().groupby(level=[0, 1]).median().rename("per_month").reset_index()
        macro = macro.merge(grain, on=["entity", "leaf"])
        fine, coarse = macro[macro["per_month"] > 1], macro[macro["per_month"] <= 1]
        a = fine.merge(v[["series", "date", "value"]].rename(columns={"date": "pe", "value": "ref"}), on=["series", "pe"], how="left")
        mon = v.groupby(["series", "m"])["value"].mean().rename("ref").reset_index()
        b = coarse.merge(mon, on=["series", "m"], how="left")
        both = pd.concat([a, b], ignore_index=True)
        unpub = both[both["ref"].isna()]  # the store has a value ALFRED did not have yet at as-of: leakage
        assert unpub.empty, f"{rec['entity']} {rec['quarter']}: {len(unpub)} macro rows not published by {rec['as_of']}, e.g. {unpub.iloc[0][['series', 'pe']].tolist()}"
        # store leaves are USD per foreign unit; DEX??US / CCUS* series are quoted foreign per USD
        inv = both["leaf"].str.startswith("usd_per_") & (both["series"].str.fullmatch(r"DEX[A-Z]{2}US") | both["series"].str.startswith("CCUS"))
        ref = both["ref"].where(~inv, 1 / both["ref"])
        off = both[(both["value"] / ref - 1).abs() >= 0.005]
        assert off.empty, f"{rec['entity']} {rec['quarter']}: {len(off)} macro rows differ from ALFRED, e.g. {off.iloc[0][['series', 'pe', 'value']].tolist()}"
        checked += len(both)
    print("macro rows checked against ALFRED:", checked)


def test_backtest_baselines_respect_as_of():
    p = ROOT / "data/scores/forecast_scores_backtest.parquet"
    if not p.exists():
        pytest.skip("backtest not scored yet")
    d = pd.read_parquet(p)
    cons = d["consensus_source"].dropna()
    snap = pd.to_datetime(cons.str.extract(r"@(\d{4}-\d{2}-\d{2})")[0])
    asof = pd.to_datetime(d.loc[cons.index, "frozen_at"]).dt.tz_localize(None)
    assert (snap <= asof).all()
