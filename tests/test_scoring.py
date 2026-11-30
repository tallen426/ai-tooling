"""Scoring integrity: every scored actual was unknown at freeze time; baselines respect the freeze time."""
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_actuals_public_only_after_freeze_and_rules_applied():
    p = ROOT / "data/scores/forecast_scores.parquet"
    if not p.exists():
        pytest.skip("scores not built")
    d = pd.read_parquet(p)
    a = pd.read_parquet(ROOT / "data/warehouse/actuals.parquet")
    m = d.merge(a[["ticker", "metric", "quarter_end", "known_at"]], left_on=["entity", "metric", "quarter"],
                right_on=["ticker", "metric", "quarter_end"])
    assert (pd.to_datetime(m["known_at"], utc=True) > pd.to_datetime(m["frozen_at"], utc=True)).all()
    assert "BABA" not in set(d["entity"])                                   # R6
    assert d.loc[d["metric"] == "eps_diluted", "consensus_source"].fillna("").str.startswith("vendor").eq(
        d.loc[d["metric"] == "eps_diluted", "consensus"].notna()).all()      # R7
    assert not (d["headline"] & ~d["evidence_class"].isin(["PRE-PRINT (git only)", "PRE-PRINT (verified)"])).any()  # R1
