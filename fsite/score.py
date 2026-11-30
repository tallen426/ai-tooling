"""Phase 2 scoring engine (rules R1, R2, R5, R6 in DECISIONS.md).

Outputs (data/scores/):
  forecast_scores.parquet : one row per scored forecast x metric, with actual, every baseline, APE, skill,
                            pinball, CRPS, coverage, PIT, direction, market reaction
  summary.json            : aggregates for the headline record and appendices, each with n
"""
from __future__ import annotations

import json
import re
import warnings
from itertools import permutations

import numpy as np
import pandas as pd
import scoringrules as sr
from scipy import stats

from .provenance import ROOT

WH = ROOT / "data" / "warehouse"
OUT = ROOT / "data" / "scores"
VENDOR = ROOT / "data" / "vendor" / "consensus.csv"  # ticker,quarter_end,metric,value,as_of_utc,source
Z90 = stats.norm.ppf(0.9)
Z75 = stats.norm.ppf(0.75)
QEND = {"first": "03-31", "second": "06-30", "third": "09-30", "fourth": "12-31"}


# ---------------- baselines ----------------

def _hist(actuals, ticker, metric, before):
    h = actuals[(actuals["ticker"] == ticker) & (actuals["metric"] == metric) &
                (pd.to_datetime(actuals["known_at"], utc=True) < before)]
    return h.sort_values("quarter_end")


def seasonal_naive(actuals, t, m, q, before):
    h = _hist(actuals, t, m, before)
    prior = (pd.Timestamp(q) - pd.DateOffset(years=1) + pd.offsets.MonthEnd(0)).strftime("%Y-%m-%d")
    x = h[h["quarter_end"] == prior]
    return (float(x.iloc[0]["value"]), None) if not x.empty else (None, "no same-quarter-last-year actual known")


def ets(actuals, t, m, q, before):
    h = _hist(actuals, t, m, before)
    if h.empty:
        return None, "no history"
    qe = pd.to_datetime(h["quarter_end"])
    run_start = 0
    for i in range(1, len(qe)):  # last contiguous quarterly run
        if (qe.iloc[i] - qe.iloc[i - 1]).days > 100:
            run_start = i
    h = h.iloc[run_start:]
    last = pd.Timestamp(h["quarter_end"].iloc[-1])
    steps = round((pd.Timestamp(q) - last).days / 91.3)
    if len(h) < 8:
        return None, f"insufficient history ({len(h)} < 8)"
    if steps < 1:
        return None, "target already known"
    from statsforecast import StatsForecast
    from statsforecast.models import AutoETS
    df = pd.DataFrame({"unique_id": "x", "ds": pd.to_datetime(h["quarter_end"]).values, "y": h["value"].values})
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        f = StatsForecast(models=[AutoETS(season_length=4)], freq="QE").forecast(df=df, h=steps)
    return float(f["AutoETS"].iloc[-1]), None


def consensus(cons, vendor, t, m, q, before):
    if vendor is not None:
        v = vendor[(vendor["ticker"] == t) & (vendor["quarter_end"] == q) & (vendor["metric"] == m) &
                   (pd.to_datetime(vendor["as_of_utc"], utc=True) < before)]
        if m == "eps_diluted" and "basis" in v:
            v = v[v["basis"].str.upper() == "GAAP"]  # R7
        if not v.empty:
            r = v.sort_values("as_of_utc").iloc[-1]
            return float(r["value"]), f"vendor:{r['source']}", None
    if m == "eps_diluted":
        return None, None, "R7: public EPS consensus is adjusted-basis; awaiting vendor GAAP consensus"
    if m != "revenue":
        return None, None, "no public consensus for this KPI"
    c = cons[(cons["ticker"] == t) & (cons["quarter_end"] == q) & (cons["metric"] == ("eps" if m == "eps_diluted" else m))
             & (cons["status"] == "OK") & cons["primary"]]
    if c.empty:
        return None, None, "no capture before print"
    r = c.iloc[0]
    v = float(r["value"]) / (1e6 if m == "revenue" else 1)
    return v, f"wayback:{r['page']}@{pd.Timestamp(r['snapshot_ts']).strftime('%Y-%m-%d')}", None


EVENTS = pd.read_parquet(WH / "earnings_events.parquet")


def guidance_mid(gflag, gall, t, m, q, before):
    if t in ("META", "DASH"):
        x = gflag[(gflag["ticker"] == t) & (gflag["metric"] == {"revenue": "revenue", "marketplace_gov": "gov",
                                                                  "adj_ebitda": "adj_ebitda"}.get(m, "_")) &
                  (gflag["target_period"] == q) & (pd.to_datetime(gflag["released_utc"], utc=True) < before)]
        if not x.empty:
            return float(x.sort_values("released_utc").iloc[-1]["mid"]) / 1e6, None
        return None, "company does not guide this metric"
    if m != "revenue":
        return None, "not guided / not parsed"
    yr, mo = q[:4], q[5:7]
    qn = {"03": "1", "06": "2", "09": "3", "12": "4"}[mo]
    word = {"1": "first", "2": "second", "3": "third", "4": "fourth"}[qn]
    pat = re.compile(rf"(Q{qn}\s*{yr}|{qn}Q{yr[2:]}|{word} quarter (of )?{yr})", re.I)
    # Search the full text of releases made before the freeze (newest first), in a window after each
    # target-quarter label. Sentence splitting drops tables and bullet lists, so it is not used here.
    from .earnings import text_of
    ev = EVENTS[(EVENTS["ticker"] == t) & (pd.to_datetime(EVENTS["print_utc"], utc=True) < before)]
    for _, e in ev.sort_values("print_utc", ascending=False).head(2).iterrows():
        txt = re.sub(r"\s+", " ", text_of(ROOT / e["ex99_path"]))
        for mq in pat.finditer(txt):
            win = txt[mq.start(): mq.start() + 450]
            if re.search(r"in millions", txt[max(0, mq.start() - 200): mq.start() + 450], re.I):
                win = "In millions " + win
            v = _revenue_range(win, pat)
            if v is not None:
                return v, None
    return None, "no quarter-labelled revenue range in releases"


UNIT = {"b": 1e3, "billion": 1e3, "m": 1.0, "million": 1.0}


def _revenue_range(sentence: str, qpat) -> float | None:
    """Midpoint ($mm) of the revenue range that follows the target-quarter label; the range must be bound to
    the word 'revenue' (not gross bookings, GOV, EBITDA)."""
    q = qpat.search(sentence)
    tail = sentence[q.start():] if q else sentence
    m = re.search(r"revenue[^$]{0,40}\$\s?([\d.,]+)\s?(b|m|billion|million)?\s?(?:-|–|to|and)\s?\$?\s?([\d.,]+)\s?(b|m|billion|million)\b",
                  tail, re.I)
    if m:
        u = UNIT[(m.group(4) or m.group(2)).lower()]
        lo, hi = float(m.group(1).replace(",", "")) * UNIT[(m.group(2) or m.group(4)).lower()], float(m.group(3).replace(",", "")) * u
        return (lo + hi) / 2
    m = re.search(r"revenue\s+\$\s?([\d,]+(?:\.\d+)?)\s+\$\s?([\d,]+(?:\.\d+)?)", tail, re.I)
    if m and re.search(r"in millions", sentence, re.I):  # "Low High / Revenue $2,055 $2,085" tables
        return (float(m.group(1).replace(",", "")) + float(m.group(2).replace(",", ""))) / 2
    return None


# ---------------- distribution scores ----------------

def two_piece(p10, p50, p90):
    return max((p50 - p10) / Z90, 1e-9), max((p90 - p50) / Z90, 1e-9)


def pit_2pn(y, mu, s1, s2):
    w1 = s1 / (s1 + s2)
    return w1 * 2 * stats.norm.cdf((y - mu) / s1) if y <= mu else w1 + (1 - w1) * (2 * stats.norm.cdf((y - mu) / s2) - 1)


def pinball(y, q, tau):
    return max(tau * (y - q), (tau - 1) * (y - q))


# ---------------- market reaction ----------------

def excess_return(prices, ticker, print_utc):
    et = pd.Timestamp(print_utc).tz_convert("America/New_York")
    p = prices[prices["symbol"] == ticker].set_index("date")["adjclose"]
    b = prices[prices["symbol"] == "SPY"].set_index("date")["adjclose"]
    days = sorted(p.index)
    d = et.date()
    before_open = et.hour < 9 or (et.hour == 9 and et.minute < 30)
    if before_open:  # reaction = close(prev) -> close(print day or next session)
        after = [x for x in days if x >= d]
    else:
        after = [x for x in days if x > d]
    if not after:
        return None
    d1 = after[0]
    d0 = days[days.index(d1) - 1]
    return float((p[d1] / p[d0] - 1) - (b[d1] / b[d0] - 1)), str(d1)


# ---------------- main ----------------

def run(u: pd.DataFrame | None = None, suffix: str = "", sets: dict | None = None):
    OUT.mkdir(parents=True, exist_ok=True)
    u = pd.read_parquet(WH / "universe.parquet") if u is None else u
    a = pd.read_parquet(WH / "actuals.parquet")
    cons = pd.read_parquet(WH / "consensus.parquet")
    gflag = pd.read_parquet(WH / "guidance_flagship.parquet")
    gall = pd.read_parquet(WH / "guidance.parquet")
    prices = pd.read_parquet(WH / "prices_daily.parquet")
    ev = pd.read_parquet(WH / "earnings_events.parquet")
    vendor = pd.read_csv(VENDOR) if VENDOR.exists() else None
    rows = []
    for _, r in u[u["role"] == "scored"].iterrows():
        t, m, q, fz = r["entity"], r["metric"], r["quarter"], pd.Timestamp(r["frozen_at"])
        act = a[(a["ticker"] == t) & (a["metric"] == m) & (a["quarter_end"] == q)]
        e = ev[(ev["ticker"] == t) & (ev["quarter_end"] == q)]
        base = {k: r[k] for k in ["file", "entity", "quarter", "evidence_class", "official", "headline", "metric",
                                  "p10", "p50", "p90", "frozen_at", "sha256"]}
        if act.empty:
            rows.append({**base, "status": "NO_ACTUAL"})
            continue
        y = float(act.iloc[0]["value"])
        rec = {**base, "status": "SCORED", "actual": y, "actual_source": act.iloc[0]["source_url"],
               "actual_approx": bool(act.iloc[0]["approx"]),
               "print_utc": e.iloc[0]["print_utc"] if not e.empty else None,
               "filing_url": e.iloc[0]["filing_url"] if not e.empty else None}
        # baselines (all point-in-time: known strictly before the freeze)
        cv, csrc, cwhy = consensus(cons, vendor, t, m, q, fz)
        gv, gwhy = guidance_mid(gflag, gall, t, m, q, fz)
        sv, swhy = seasonal_naive(a, t, m, q, fz)
        tv, twhy = ets(a, t, m, q, fz)
        rec.update({"consensus": cv, "consensus_source": csrc, "consensus_missing": cwhy,
                    "guidance_mid": gv, "guidance_missing": gwhy, "seasonal_naive": sv, "seasonal_missing": swhy,
                    "ets": tv, "ets_missing": twhy})
        mine_ape = abs(r["p50"] - y) / abs(y)
        rec["ape"] = mine_ape
        for b in ("consensus", "guidance_mid", "seasonal_naive", "ets"):
            bv = rec[b]
            rec[f"ape_{b}"] = abs(bv - y) / abs(y) if bv is not None else None
            rec[f"skill_{b}"] = 1 - mine_ape / rec[f"ape_{b}"] if bv is not None and rec[f"ape_{b}"] > 0 else None
        # distribution
        s1, s2 = two_piece(r["p10"], r["p50"], r["p90"])
        smp = r.get("samples") if "samples" in r.index else None
        has_s = smp is not None and len(smp) > 0
        rec["dist_method"] = "posterior_samples" if has_s else "two_piece_normal_from_p10_p50_p90"
        rec["crps"] = float(sr.crps_ensemble(y, np.asarray(smp))) if has_s else float(sr.crps_2pnormal(y, s1, s2, r["p50"]))
        rec["crps_rel"] = rec["crps"] / abs(y)
        rec["pinball_mean"] = np.mean([pinball(y, r[k], tau) for k, tau in (("p10", .1), ("p50", .5), ("p90", .9))])
        rec["pinball_rel"] = rec["pinball_mean"] / abs(y)
        rec["in_80"] = bool(r["p10"] <= y <= r["p90"])
        if has_s:
            x = np.asarray(smp)
            rec["in_50"] = bool(np.quantile(x, .25) <= y <= np.quantile(x, .75))
            rec["pit"] = float((x <= y).mean())
        else:
            rec["in_50"] = bool(r["p50"] - Z75 * s1 <= y <= r["p50"] + Z75 * s2)
            rec["pit"] = float(pit_2pn(y, r["p50"], s1, s2))
        rec["miss_flag"] = not rec["in_80"]
        # direction vs consensus
        if cv is not None:
            mine_side, act_side = np.sign(r["p50"] - cv), np.sign(y - cv)
            rec["direction_hit"] = bool(mine_side != 0 and mine_side == act_side)
            rec["variant_pct"] = (r["p50"] / cv - 1)
            rec["surprise_pct"] = (y / cv - 1)
        # market linkage (revenue variant vs earnings-day excess return)
        if m == "revenue" and cv is not None and not e.empty:
            xr = excess_return(prices, t, e.iloc[0]["print_utc"])
            if xr:
                rec["excess_return"], rec["reaction_day"] = xr
                rec["market_sign_match"] = bool(np.sign(r["p50"] - cv) == np.sign(xr[0]) and xr[0] != 0)
        rows.append(rec)
    df = pd.DataFrame(rows)
    df.to_parquet(OUT / f"forecast_scores{suffix}.parquet", index=False)
    fam = df["metric"].map(lambda m: "revenue" if m == "revenue" else "eps" if m == "eps_diluted" else "kpi")
    sets = {"headline": df["headline"], "appendix_file_time_official": df["official"] & ~df["headline"],
            "appendix_all_preprint_freezes_incl_headline": df["official"] | ~df["official"]} if sets is None else \
        {k: f(df) for k, f in sets.items()}
    # Percentage errors are reported per metric family; pooling near-zero GAAP EPS with revenue is meaningless.
    summary = {k: {"all": summarise(df[mask]), **{f: summarise(df[mask & (fam == f)]) for f in ("revenue", "eps", "kpi")}}
               for k, mask in sets.items()}
    (OUT / f"summary{suffix}.json").write_text(json.dumps(summary, indent=1, default=str))
    return df, summary


def summarise(d: pd.DataFrame) -> dict:
    d = d[d["status"] == "SCORED"]
    out = {"n_forecasts": int(len(d)), "n_company_quarters": int(d[["entity", "quarter"]].drop_duplicates().shape[0]),
           "entities": sorted(set(d["entity"]))}
    pt = {}
    for b in ("consensus", "guidance_mid", "seasonal_naive", "ets"):
        x = d[d[f"ape_{b}"].notna()]
        pt[b] = {"n": int(len(x)), "mape_mine": float(x["ape"].mean()) if len(x) else None,
                 "mape_baseline": float(x[f"ape_{b}"].mean()) if len(x) else None,
                 "skill_pooled": float(1 - x["ape"].sum() / x[f"ape_{b}"].sum()) if len(x) and x[f"ape_{b}"].sum() > 0 else None,
                 "beats": int((x["ape"] < x[f"ape_{b}"]).sum()), "loses": int((x["ape"] > x[f"ape_{b}"]).sum())}
    out["point"] = pt
    out["distribution"] = {"n": int(len(d)), "coverage80": float(d["in_80"].mean()) if len(d) else None,
                           "coverage50": float(d["in_50"].mean()) if len(d) else None,
                           "mean_crps_rel": float(d["crps_rel"].mean()) if len(d) else None,
                           "mean_pinball_rel": float(d["pinball_rel"].mean()) if len(d) else None,
                           "pit_values": [round(x, 4) for x in d["pit"]],
                           "pit_ks_p": float(stats.kstest(d["pit"], "uniform").pvalue) if len(d) >= 5 else None,
                           "coverage80_binom_ci": _ci(int(d["in_80"].sum()), len(d))}
    dd = d[d.get("direction_hit").notna()] if "direction_hit" in d else d.iloc[0:0]
    k, n = int(dd["direction_hit"].sum()) if len(dd) else 0, int(len(dd))
    out["direction"] = {"n": n, "hits": k, "hit_rate": k / n if n else None, "ci95": _ci(k, n),
                        "binom_p_one_sided": float(stats.binomtest(k, n, 0.5, alternative="greater").pvalue) if n else None,
                        "diebold_mariano": dm_test(d) if n >= 10 else f"n too small ({n} < 10)"}
    mm = d[d.get("market_sign_match").notna()] if "market_sign_match" in d else d.iloc[0:0]
    out["market"] = {"n": int(len(mm)), "sign_matches": int(mm["market_sign_match"].sum()) if len(mm) else 0,
                     "ci95": _ci(int(mm["market_sign_match"].sum()) if len(mm) else 0, int(len(mm)))}
    return out


def _ci(k, n):
    if not n:
        return None
    ci = stats.binomtest(k, n).proportion_ci(confidence_level=0.95, method="wilson")
    return [round(ci.low, 3), round(ci.high, 3)]


def dm_test(d):
    x = d[d["consensus"].notna()]
    e = (x["ape"] ** 2 - x["ape_consensus"] ** 2).values
    n = len(e)
    dbar, s = e.mean(), e.std(ddof=1)
    stat = dbar / (s / np.sqrt(n)) * np.sqrt((n + 1 - 2 + 0) / n)  # HLN small-sample correction, h=1
    return {"n": n, "stat": float(stat), "p_two_sided": float(2 * stats.t.sf(abs(stat), n - 1))}


# ---------------- error attribution (flagship revenue) ----------------

def shapley(f, x_hat: dict, x_act: dict):
    keys = list(x_hat)
    contrib = {k: 0.0 for k in keys}
    perms = list(permutations(keys))
    for p in perms:
        cur = dict(x_hat)
        prev = f(cur)
        for k in p:
            cur[k] = x_act[k]
            now = f(cur)
            contrib[k] += (now - prev) / len(perms)
            prev = now
    return contrib


def attribution(u: pd.DataFrame | None = None, suffix: str = ""):
    u = pd.read_parquet(WH / "universe.parquet") if u is None else u if u is None else u
    a = pd.read_parquet(WH / "actuals.parquet")
    def act(t, m, q):
        x = a[(a["ticker"] == t) & (a["metric"] == m) & (a["quarter_end"] == q)]
        return float(x.iloc[0]["value"]) if not x.empty else None
    rows = []
    for (f, t, q), g in u[u["entity"].isin(["META", "GOOGL", "DASH"])].groupby(["file", "entity", "quarter"]):
        p = {r["metric"]: r["p50"] for _, r in g.iterrows()}
        rev_act = act(t, "revenue", q)
        if "revenue" not in p or rev_act is None:
            continue
        if t == "DASH" and {"orders", "gov_per_order", "net_revenue_margin"} <= set(p):
            o, gv = act(t, "orders", q), act(t, "marketplace_gov", q)
            if None in (o, gv):
                continue
            xh = {"orders": p["orders"], "gov_per_order": p["gov_per_order"], "net_revenue_margin": p["net_revenue_margin"]}
            xa = {"orders": o, "gov_per_order": gv / o, "net_revenue_margin": rev_act / gv}
            fn = lambda x: x["orders"] * x["gov_per_order"] * x["net_revenue_margin"]
        elif t == "META" and {"dap", "ad_revenue", "other_revenue"} <= set(p):
            d, ad = act(t, "dap", q), act(t, "ad_revenue", q)
            if None in (d, ad):
                continue
            xh = {"dap": p["dap"], "ad_rev_per_dap": p["ad_revenue"] / p["dap"], "other_revenue": p["other_revenue"]}
            xa = {"dap": d, "ad_rev_per_dap": ad / d, "other_revenue": rev_act - ad}
            fn = lambda x: x["dap"] * x["ad_rev_per_dap"] + x["other_revenue"]
        elif t == "GOOGL" and {"search_revenue", "youtube_revenue", "cloud_revenue"} <= set(p):
            s, yt, c = act(t, "search_revenue", q), act(t, "youtube_revenue", q), act(t, "cloud_revenue", q)
            if None in (s, yt, c):
                continue
            xh = {"search": p["search_revenue"], "youtube": p["youtube_revenue"], "cloud": p["cloud_revenue"],
                  "rest": p["revenue"] - p["search_revenue"] - p["youtube_revenue"] - p["cloud_revenue"]}
            xa = {"search": s, "youtube": yt, "cloud": c, "rest": rev_act - s - yt - c}
            fn = lambda x: sum(x.values())
        else:
            continue
        identity_hat = fn(xh)
        contrib = shapley(fn, xh, xa)
        err = p["revenue"] - rev_act  # forecast minus actual
        for k, v in contrib.items():
            rows.append({"file": f, "entity": t, "quarter": q, "driver": k, "forecast_driver": xh[k], "actual_driver": xa[k],
                         "contribution_to_error": -v,  # error = forecast - actual; replacing with actual moves by v
                         "revenue_error": err, "identity_residual": p["revenue"] - identity_hat,
                         "share_of_error": (-v / err) if err else None})
    df = pd.DataFrame(rows)
    df.to_parquet(OUT / f"attribution{suffix}.parquet", index=False)
    return df


if __name__ == "__main__":
    df, s = run()
    at = attribution()
    for k, v in s.items():
        for f, x in v.items():
            print(k, f, x["n_forecasts"], {b: (y["n"], y["beats"], y["loses"], None if y["skill_pooled"] is None else round(y["skill_pooled"], 2)) for b, y in x["point"].items()},
                  "cov80", x["distribution"]["coverage80"])
