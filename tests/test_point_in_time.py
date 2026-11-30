"""Point-in-time integrity of the raw data layer. Every row must be knowable at the time it claims."""
from pathlib import Path

import pandas as pd
import pytest

WH = Path(__file__).resolve().parents[1] / "data" / "warehouse"
NOW = pd.Timestamp.now(tz="UTC")


def load(name):
    p = WH / name
    if not p.exists():
        pytest.skip(f"{name} not built")
    return pd.read_parquet(p)


def test_events_print_not_after_acceptance_and_after_quarter_end():
    e = load("earnings_events.parquet")
    assert (pd.to_datetime(e["print_utc"], utc=True) <= pd.to_datetime(e["accepted_utc"], utc=True)).all()
    assert (pd.to_datetime(e["quarter_end"]).dt.tz_localize("UTC") < pd.to_datetime(e["print_utc"], utc=True)).all()
    assert not e.duplicated(["ticker", "quarter_end"]).any()


def test_consensus_captured_before_print_and_after_previous_print():
    c = load("consensus.parquet")
    ok = c[c["status"] == "OK"]
    assert (pd.to_datetime(ok["snapshot_ts"], utc=True) < pd.to_datetime(ok["print_utc"], utc=True)).all()
    e = load("earnings_events.parquet").sort_values(["ticker", "print_utc"])
    e["prev_print"] = e.groupby("ticker")["print_utc"].shift(1)
    m = ok.merge(e[["ticker", "quarter_end", "prev_print"]], on=["ticker", "quarter_end"], how="left")
    assert (pd.to_datetime(m["snapshot_ts"], utc=True) > pd.to_datetime(m["prev_print"], utc=True)).all()
    # every target quarter either has a value or is explicitly MISSING
    assert set(c["status"]) <= {"OK", "MISSING", "FETCH_FAILED"}


def test_guidance_released_before_target_quarter_print():
    g = load("guidance_flagship.parquet")
    e = load("earnings_events.parquet")[["ticker", "quarter_end", "print_utc"]]
    q = g[g["target_period"].str.match(r"\d{4}-\d{2}-\d{2}")]
    m = q.merge(e, left_on=["ticker", "target_period"], right_on=["ticker", "quarter_end"], how="inner")
    assert (pd.to_datetime(m["released_utc"], utc=True) < pd.to_datetime(m["print_utc"], utc=True)).all()


def test_alfred_vintages_hold_no_observation_after_vintage_date():
    v = load("macro_vintages.parquet")
    assert (pd.to_datetime(v["date"]) <= pd.to_datetime(v["vintage_as_of"])).all()


def test_drivers_known_after_period_and_not_in_future():
    d = load("flagship_drivers.parquet")
    k = pd.to_datetime(d["known_at"], utc=True)
    assert (k >= pd.to_datetime(d["period_end"]).dt.tz_localize("UTC")).all()
    assert (k <= NOW).all()
