"""Quantify the three featured theses from twin outputs, model values and Thomas's (draft) assumptions.

Called by fsite.publish; writes published/theses.json. Inputs:
- site/content/theses.json: Thomas's view, the draft assumptions and the model values (rebuilt by hand)
- twin outputs in ~/Claude/digital-twin (paths and SHA-256 recorded per figure)
- data/warehouse/actuals.parquet: first-reported company figures

Each figure carries a basis: D disclosed by the company, T twin output, M model base case, A draft assumption,
C arithmetic on the others (the formula is in this file).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DT = Path.home() / "Claude" / "digital-twin"
CONTENT = ROOT / "site" / "content" / "theses.json"

SOURCES: dict[str, str] = {}


# When a sync bundle is given (fsite.publish --bundle), thesis inputs come from the live twins in it; otherwise from the
# local digital-twin repo. Local path -> bundle path (the live DASH twin holds the ad simulation as dataset ads_sim_fan).
BUNDLE: Path | None = None
BUNDLE_MAP = {"data/dashboard_meta/": "data/dashboard_meta/", "data/dashboard_googl_search/": "data/dashboard_googl/",
              "data/dashboard_googl/": "data/dashboard_googl/",
              "data/dashboard/": "data/dashboard_dash/", "data/forecasts/DASH_ads_2026-11-06.json": "data/dashboard_dash/ads_sim_fan.json"}


def load(rel: str):
    p, label = DT / rel, rel
    if BUNDLE is not None:
        for a, b in BUNDLE_MAP.items():
            if rel.startswith(a):
                p = BUNDLE / (b + rel[len(a):] if b.endswith("/") else b)
                label = f"{BUNDLE.name}/{p.relative_to(BUNDLE)}"
                break
    SOURCES[label] = hashlib.sha256(p.read_bytes()).hexdigest()
    obj = json.loads(p.read_text())
    if p.name == "ads_sim_fan.json":
        obj = {"fan": obj}
    return obj


def src(rel: str) -> str:
    """Display label for a twin input: the live twin (bundle) or the local repo file."""
    name = rel.rsplit("/", 1)[-1]
    t = {"dashboard_meta": "META", "dashboard_googl_search": "GOOGL", "dashboard_googl": "GOOGL", "dashboard": "DASH", "forecasts": "DASH"}[rel.split("/")[1]]
    if BUNDLE is not None:
        name = "ads_sim_fan.json" if "DASH_ads" in name else name
        return f"{t} live twin ({BUNDLE.name}): {name}"
    return f"digital-twin {rel}"


def rows(obj):
    return obj if isinstance(obj, list) else obj.get("rows", obj)


def twin_leaf(rel: str, leaf: str):
    """Latest-quarter p50 of a twin series leaf, with its quarter end."""
    rs = [r for r in rows(load(rel)) if r["leaf"] == leaf and r.get("p50") is not None]
    r = max(rs, key=lambda r: r["quarter"])
    return r["p50"], r["quarter"]


def qname(d: str) -> str:
    return f"Q{(int(d[5:7]) - 1) // 3 + 1} {d[2:4]}"


def bn(x, d=1):
    return f"${x:,.{d}f}bn"


def mm(x):
    return f"${x:,.0f}mm"


def pct(x, d=1, sign=False):
    return f"{x * 100:+.{d}f}%" if sign else f"{x * 100:.{d}f}%"


def fig(label, value, basis, src=""):
    return {"label": label, "value": value, "basis": basis, "src": src}


# --------------------------------------------------------------------------------------------------------------------
def meta(c):
    A = {k: v for k, v in c["assume"].items()}
    ae = load("data/dashboard_meta/ads_engine.json")
    fy = {(r["world"], r["year"]): r for r in ae if r["t"] == "fy"}
    br = {r["world"]: r for r in ae if r["t"] == "bridge"}
    w = A["thesis_world"]["value"]
    watch = {(r["world"], r["kpi"]): r for r in ae if r["t"] == "watch"}
    rec = load("data/dashboard_meta/ai_recsys.json")
    one_pct = next(r["annual_bn"] for r in rec if r["t"] == "grid" and r["price_pct"] == 1.0)
    brg = load("data/dashboard_meta/ai_bridge.json")
    recsys = sum(r["value"] for r in brg if r["t"] == "stack" and r["case"] == "base" and r["line"].startswith("Recsys"))
    req = next(r["value"] for r in brg if r["t"] == "req" and r["case"] == "mid")
    muse = load("data/dashboard_meta/muse.json")
    mads = {r["world"]: r["rev_ads"] for r in muse if r["t"] == "fy" and r["year"] == 2030 and r.get("model") == "ads"}

    b28, t28 = fy[("base", 2028)], fy[(w, 2028)]
    d_ad = (t28["ad_rev"] - b28["ad_rev"]) / 1e3
    d_eps = t28["eps"] - b28["eps"]
    eps_per_bn = d_eps / d_ad
    rank_share = (br["base"]["ctr"] + br["base"]["cvr"]) / br["base"]["total"]
    pw = watch[(w, "price_yoy")]
    rw = watch[(w, "rev_yoy")]
    muse_px = A["muse_intent_share"]["value"] * A["muse_cvr_lift"]["value"] * A["muse_passthrough"]["value"]
    muse_bn = muse_px * b28["ad_rev"] / 1e3
    muse_px_bull = A["muse_intent_share"]["value"] * A["muse_cvr_lift"]["bull"] * A["muse_passthrough"]["bull"]
    muse_bn_bull = muse_px_bull * b28["ad_rev"] / 1e3
    src_ae = src("data/dashboard_meta/ads_engine.json")
    pillars = [
        {"key": "engine", "title": "Ranking quality is the growth engine",
         "claim": f"In the twin's base case, click-through and conversion gains are {pct(rank_share, 0)} of ad-revenue growth from Q4 26 to Q4 30. "
                  f"If gains keep compounding at the pace Meta has disclosed, FY28 ad revenue is {bn(t28['ad_rev'] / 1e3)} against {bn(b28['ad_rev'] / 1e3)} in the base case "
                  f"({bn(d_ad, 1)} more), and FY28 EPS is ${t28['eps']:.2f} against ${b28['eps']:.2f} ({pct(d_eps / b28['eps'], 0, True)}).",
         "figures": [fig("Clicks + conversions, share of base-case ad growth Q4 26 to Q4 30", pct(rank_share, 0), "T", src_ae),
                     fig("FY28 ad revenue, base / AI compounding", f"{bn(b28['ad_rev'] / 1e3)} / {bn(t28['ad_rev'] / 1e3)}", "T", src_ae),
                     fig("FY28 EPS, base / AI compounding", f"${b28['eps']:.2f} / ${t28['eps']:.2f}", "T", src_ae),
                     fig("Disclosed: Facebook conversions (Q2 26 call)", "+15.7%", "D"),
                     fig("Disclosed: GEM conversion lifts per release (Meta Engineering)", "+3% to +5%", "D"),
                     fig("Long-run conversion gain, base prior / thesis world", "2.5% / 5% a year", "A",
                         "thesis world = the twin's own AI compounding world")],
         "assumption": A["thesis_world"]["note"],
         "signpost": f"Reported price per ad: in the thesis world its growth pulls away from the base case by {pw['separates_label']} and reaches "
                     f"{pct(pw['world_q4_27'])} in Q4 27 against {pct(pw['base_q4_27'])}. Ad revenue growth: {pct(rw['world_q4_27'])} against {pct(rw['base_q4_27'])}.",
         "link": ("ads", "Ads engine: eight worlds, the driver bridge and what to watch")},
        {"key": "price", "title": "Every point of price is worth $2.4bn a year",
         "claim": f"On a $237bn annualised ad base, each 1% of price is {bn(one_pct, 2)} a year. Price per ad rose 12–14% a year through 2026 while impressions grew 10–14%: "
                  "the ranking gains are already in the reported numbers, not only in management commentary.",
         "figures": [fig("Annual value of 1% ad price", bn(one_pct, 2), "T", src("data/dashboard_meta/ai_recsys.json")),
                     fig("Disclosed: impressions / price per ad growth, Q3 26", "+10% / +14%", "D"),
                     fig("Disclosed: impressions / price per ad growth, Q2 26", "+14% / +12%", "D")],
         "assumption": "",
         "signpost": "Price per ad growth holding above 10% through 1H 27 while impressions grow 10% or more.",
         "link": ("aispend", "AI spend: conversion × pass-through grid and the claims ledger")},
        {"key": "muse", "title": "Muse: intent data first, ads second",
         "claim": f"Ads inside Muse are small for years: {mm(mads['steady|ads'])} in FY30 in the twin's Steady world, {bn(mads['breakout|ads'] / 1e3, 2)} if Muse breaks out. "
                  f"The larger effect is Muse's commercial-intent data feeding ranking. If it lifts conversion {pct(A['muse_cvr_lift']['value'], 0)} on the "
                  f"{pct(A['muse_intent_share']['value'], 0)} of impressions with shopping intent and half reaches price, FY28 ad revenue rises {bn(muse_bn)} "
                  f"(about ${muse_bn * eps_per_bn:.2f} of EPS); at {pct(A['muse_cvr_lift']['bull'], 0)} and {pct(A['muse_passthrough']['bull'], 0)} pass-through, {bn(muse_bn_bull)}.",
         "figures": [fig("Muse in-agent ads FY30, Steady / Breakout", f"{mm(mads['steady|ads'])} / {bn(mads['breakout|ads'] / 1e3, 2)}", "T", src("data/dashboard_meta/muse.json")),
                     fig("Shopping-intent share of impressions", pct(A["muse_intent_share"]["value"], 0), "A"),
                     fig("Conversion lift on those impressions by FY28 (bull)", f"{pct(A['muse_cvr_lift']['value'], 0)} ({pct(A['muse_cvr_lift']['bull'], 0)})", "A"),
                     fig("FY28 ad revenue from intent data (bull)", f"{bn(muse_bn)} ({bn(muse_bn_bull)})", "C",
                         "share × lift × pass-through × base FY28 ad revenue; EPS at the twin's own ratio of EPS to ad revenue between worlds"),
                     fig("Disclosed: Muse set-ups in about six weeks / daily use", "10m+ / about 25%", "D")],
         "assumption": " ".join(A[k]["note"] for k in ("muse_intent_share", "muse_cvr_lift", "muse_passthrough")) +
                       " The twin does not yet model this channel; the Muse module itself is marked not approved.",
         "signpost": "Management attributing conversion gains to Muse signals; Muse daily use above 25% of set-ups; a shopping or ads surface inside Muse.",
         "link": ("muse", "Muse: three behaviour worlds × five business models")},
        {"key": "capex", "title": "Ranking gains alone nearly pay for the AI build",
         "claim": f"In 2028 the twin's AI revenue from ranking (price and engagement) is {bn(recsys)} in the base case, against {bn(req)} of revenue needed to earn the cost of capital "
                  f"on the AI capex: {pct(recsys / req, 0)} of the hurdle before Muse, business messaging or agents.",
         "figures": [fig("2028 ranking-driven AI revenue, base case", bn(recsys), "T", src("data/dashboard_meta/ai_bridge.json")),
                     fig("2028 revenue required by the AI capex (mid)", bn(req), "T", src("data/dashboard_meta/ai_bridge.json")),
                     fig("Share of the hurdle covered by ranking alone", pct(recsys / req, 0), "C")],
         "assumption": "", "signpost": "Capex guidance against reported price-per-ad growth: the hurdle tightens if capex rises while price growth fades.",
         "link": ("aispend", "AI spend: hurdle, revenue stack and ledger")},
    ]
    parts = [("users", "Users"), ("time", "Time spent"), ("ad_load", "Ad load"), ("ctr", "Click-through"), ("cvr", "Conversion"),
             ("value", "Value per conversion"), ("roas", "Advertiser ROAS")]
    bridge = [{"world": nm, "part": lab, "value": br[k][p]} for k, nm in (("base", "Base"), (w, "AI compounding")) for p, lab in parts]
    return {"pillars": pillars, "bridge": bridge,
            "headline": [fig("FY28 ad revenue, thesis vs base", bn(d_ad, 1), "T"), fig("FY28 EPS, thesis vs base", pct(d_eps / b28["eps"], 0, True), "T"),
                         fig("First tell", f"Price per ad, {pw['separates_label']}", "T")],
            "caveats": ["The ads engine's hindcast could not narrow the conversion and click settings (it kept their full prior width), so the thesis world rests on the "
                        "disclosed cadence of GEM releases rather than on the fit.",
                        "Muse figures come from a module marked not approved; every input there is a judgment."]}


# --------------------------------------------------------------------------------------------------------------------
def googl(c):
    A, M = c["assume"], c["model"]
    act = pd.read_parquet(ROOT / "data/warehouse/actuals.parquet")
    s = act[(act.ticker == "GOOGL") & (act.metric == "search_revenue")].sort_values("known_at").groupby("quarter_end").first()["value"]
    s.index = pd.to_datetime(s.index)
    cl = act[(act.ticker == "GOOGL") & (act.metric == "cloud_revenue")].sort_values("known_at").groupby("quarter_end").first()["value"]
    cl.index = pd.to_datetime(cl.index)
    q = lambda y, n: pd.Timestamp(y, 3 * n, 1) + pd.offsets.MonthEnd(0)
    lvl = {(y, n): s.get(q(y, n)) for y in (2024, 2025, 2026) for n in (1, 2, 3, 4)}
    nc = next(r for r in rows(load("data/dashboard_googl/nowcast.json")) if r["metric"] == "revenue.search" and r["quarter"] == "2026-12-31")
    lvl[(2026, 4)] = nc["p50"]
    nc_run = nc.get("run_id", "")[6:16]
    yoy = {(y, n): lvl[(y, n)] / lvl[(y - 1, n)] - 1 for y in (2025, 2026) for n in (1, 2, 3, 4)}
    stack = {n: (1 + yoy[(2025, n)]) * (1 + yoy[(2026, n)]) for n in (1, 2, 3, 4)}
    th = {n: (A["stack_1h27"]["value"] if n <= 2 else A["stack_2h27"]["value"]) / (1 + yoy[(2026, n)]) - 1 for n in (1, 2, 3, 4)}
    fan = {r["quarter"]: r for r in load("data/dashboard_googl_search/search_fan.json")}
    # Engine growth on its own run's 2026 base (reported where it has one): the Search engine's 2027 path can be older than the nowcast.
    eng_base = {n: fan[q(2026, n).strftime("%Y-%m-%d")].get("reported") or fan[q(2026, n).strftime("%Y-%m-%d")]["engine_p50"] for n in (1, 2, 3, 4)}
    eng = {n: fan[q(2027, n).strftime("%Y-%m-%d")]["engine_p50"] / eng_base[n] - 1 for n in (1, 2, 3, 4)}
    grid = {r["scenario"]: r for r in load("data/dashboard_googl_search/search_grid.json")}
    fy27_th = sum(lvl[(2026, n)] * (1 + th[n]) for n in (1, 2, 3, 4)) / 1e3
    fy27_eng = grid["Base"]["fy2027"] / 1e3
    fy27_bear = grid.get("Bear", {}).get("fy2027")
    surf = {r["key"]: r["p50"] for r in load("data/dashboard_googl_search/search_surface.json") if r["quarter"] == "2027-12-31"}
    up = surf["s_aio"] * A["aio_adload_uplift"]["value"] + surf["s_aim"] * (A["aim_adload_q4_27"]["value"] - surf["rel_aim"])
    run = lvl[(2026, 4)] * (1 + th[4]) * 4 / 1e3
    hc = [r for r in load("data/dashboard_googl_search/search_hindcast.json") if r["model"] == "engine" and not r["nowcast"]]
    hc_err = sum(r["err"] for r in hc) / len(hc)
    cloud_th = M["cloud_fy27_bn"]["value"] - M["tpu_fy27_model_bn"]["value"] + A["tpu_fy27_bn"]["value"]
    core = M["cloud_fy27_bn"]["value"] - M["tpu_fy27_model_bn"]["value"]
    cl_yoy = cl.get(q(2026, 3)) / cl.get(q(2025, 3)) - 1
    QN = {1: "Q1", 2: "Q2", 3: "Q3", 4: "Q4"}
    comp = [{"q": f"{QN[n]} 27", "lap": yoy[(2026, n)], "stack26": stack[n], "engine": eng[n], "thesis": th[n]} for n in (1, 2, 3, 4)]
    hist = [{"q": f"{QN[n]} {y % 100}", "yoy": yoy[(y, n)]} for y in (2025, 2026) for n in (1, 2, 3, 4)]
    src_a = "data/warehouse/actuals.parquet (first-reported 10-Q/10-K)"
    pillars = [
        {"key": "comps", "title": "The comps do the work in 2H 27",
         "claim": f"1H 27 laps Search growth of {pct(yoy[(2026, 1)])} and {pct(yoy[(2026, 2)])}; 2H 27 laps {pct(yoy[(2026, 3)])} and about {pct(yoy[(2026, 4)])}. "
                  f"Holding the two-year growth stack near today's level gives {pct(th[1])} in Q1 27 (the trough) rising to {pct(th[4])} by Q4 27. "
                  f"The twin's Search engine does not look at comps: it has {pct(eng[1])} and {pct(eng[4])}.",
         "figures": [fig("Search & other growth Q1 / Q2 / Q3 26", " / ".join(pct(yoy[(2026, n)]) for n in (1, 2, 3)), "D", src_a),
                     fig("Q4 26 growth (twin nowcast p50)", pct(yoy[(2026, 4)]), "T", src("data/dashboard_googl/nowcast.json") + f", run of {nc_run}"),
                     fig("Two-year stack held, 1H / 2H 27", f"{A['stack_1h27']['value']:.2f}x / {A['stack_2h27']['value']:.2f}x", "A"),
                     fig("FY27 Search & other, thesis / twin engine", f"{bn(fy27_th)} / {bn(fy27_eng)}", "C",
                         "thesis = 2026 quarterly levels × (1 + growth implied by the held stack)")],
         "comp_table": comp, "history": hist,
         "assumption": A["stack_1h27"]["note"] + " " + A["stack_2h27"]["note"],
         "signpost": f"Q1 27 Search growth at or above {pct(th[1], 0)} is the de-risking print: the twin's bear world also shows its slowdown after Q1 27, not in it.",
         "link": ("tree", "Driver tree")},
        {"key": "surfaces", "title": "AI surfaces monetise more ads per conversation",
         "claim": f"By Q4 27 the twin has AI Overviews on {pct(surf['s_aio'], 0)} of commercial queries and AI Mode on {pct(surf['s_aim'], 1)}, with AI Mode showing "
                  f"{surf['rel_aim']:.2f}x the ads of classic search. If follow-up turns add {A['aio_adload_uplift']['value']:.2f}x of ad load in Overviews and lift AI Mode to "
                  f"{A['aim_adload_q4_27']['value']:.2f}x, Search revenue is {pct(up)} higher at the same prices: about {bn(up * run)} a year at the Q4 27 run-rate.",
         "figures": [fig("AI Overviews / AI Mode share of commercial queries, Q4 27", f"{pct(surf['s_aio'], 0)} / {pct(surf['s_aim'])}", "T", src("data/dashboard_googl_search/search_surface.json")),
                     fig("AI Mode ad load vs classic, Q4 27: twin / thesis", f"{surf['rel_aim']:.2f}x / {A['aim_adload_q4_27']['value']:.2f}x", "T/A"),
                     fig("Extra Overviews ad load from follow-up turns", f"+{A['aio_adload_uplift']['value']:.2f}x", "A"),
                     fig("Search revenue uplift, % and $ a year", f"{pct(up)} / {bn(up * run)}", "C", "share × extra ad load, at classic CPC"),
                     fig("Disclosed: AI Overviews monetise at about parity; AI Mode below classic", "Q3 24–Q3 26 calls", "D")],
         "assumption": A["aio_adload_uplift"]["note"] + " " + A["aim_adload_q4_27"]["note"],
         "signpost": "Paid clicks growth recovering from +8% (Q3 26) while CPC growth holds; ad coverage in AI Mode above 50% by mid-2027 (the twin's bull trigger).",
         "link": ("nowcast", "Nowcast")},
        {"key": "cloud", "title": "Cloud is funded by backlog; TPUs are the upside",
         "claim": f"Cloud grew {pct(cl_yoy, 0)} in Q3 26 and ended the quarter with {bn(M['cloud_backlog_q3_26_bn']['value'])} of backlog. "
                  f"The model's base case books {bn(core)} of FY27 Cloud revenue before TPUs; with external TPU sales of {bn(A['tpu_fy27_bn']['value'], 0)} "
                  f"FY27 Cloud is {bn(cloud_th)}. Backlog alone covers {M['cloud_backlog_q3_26_bn']['value'] / cloud_th:.1f} years of that revenue.",
         "figures": [fig("Cloud revenue growth, Q3 26", pct(cl_yoy, 0), "D", src_a),
                     fig("Cloud backlog, 30 Sep 2026", bn(M["cloud_backlog_q3_26_bn"]["value"]), "D"),
                     fig("FY27 Cloud before TPUs (model base)", bn(core), "M"),
                     fig("External TPU revenue FY27: model placeholder / thesis", f"{bn(M['tpu_fy27_model_bn']['value'], 0)} / {bn(A['tpu_fy27_bn']['value'], 0)}", "M/A")],
         "assumption": A["tpu_fy27_bn"]["note"],
         "signpost": "TPU revenue disclosed separately, or Cloud growth holding above 50% through 2027 as new capacity lands.",
         "link": ("financials", "Financials")},
    ]
    return {"pillars": pillars,
            "headline": [fig("Q1 27 Search growth (trough)", pct(th[1]), "C"), fig("Q4 27 Search growth", pct(th[4]), "C"),
                         fig("AI-surface ad uplift", bn(up * run) + " a year", "C")],
            "caveats": [f"The Q4 26 base is the twin's latest nowcast (run of {nc_run}); the Search engine's 2027 path is from an earlier run, so its growth is measured on its own Q4 26 level.",
                        f"The Search engine under-forecast its own hindcast by {pct(-hc_err, 0)} on average: it is used here for structure (surfaces, ad loads), not as the point forecast.",
                        "FY27 Cloud comes from the model's base case rebuilt by hand; the workbook holds formulas without cached values."]}


# --------------------------------------------------------------------------------------------------------------------
def dash(c):
    A, M = c["assume"], c["model"]
    ads = load("data/forecasts/DASH_ads_2026-11-06.json")
    load_fy27 = {r["series"]: r["p50"] for r in ads["fan"] if r["metric"] == "ad_load" and r["year"] == 2027}
    deal = {r["item"]: r["value"] for r in load("data/dashboard/deal_sim_summary.json")}
    gq, eq = M["gov_q"]["value"], M["ebitda_q"]["value"]
    inv = {k: A["invest_1h27_bps"]["value"] / 1e4 * gq[k] if k in ("Q1 27", "Q2 27") else 0.0 for k in gq}
    path = [{"q": k, "base": eq[k] / gq[k], "thesis": (eq[k] - inv[k]) / gq[k]} for k in gq]
    gov27 = M["gov_fy27_mm"]["value"]
    d_rev = (A["ad_load_fy27"]["value"] - load_fy27["dash_sa"]) * gov27
    d_eb = d_rev * A["ad_margin"]["value"]
    par = {k: (load_fy27[k] - load_fy27["dash_sa"]) * gov27 for k in ("uber", "cart_sa")}
    eb27 = M["ebitda_fy27_mm"]["value"] - sum(inv.values()) + d_eb
    ser = "data/dashboard/series.json"
    nv_share, nv_q = twin_leaf(ser, "nv.gov_share")
    member_orders, _ = twin_leaf(ser, "share.orders.members")
    penetration, pen_q = twin_leaf(ser, "market.us_delivery_penetration")
    nv_pts = nv_share * A["nv_growth"]["value"]
    syn = deal["net_syn_p50"] + A["cart_basket_syn_mm"]["value"]
    src_ads = src("data/forecasts/DASH_ads_2026-11-06.json")
    src_deal = src("data/dashboard/deal_sim_summary.json") + " (200k paths)"
    pillars = [
        {"key": "margin", "title": "Margins trough in 1H 27, then step up",
         "claim": f"With {A['invest_1h27_bps']['value']} bps of GOV of extra promotion in 1H 27 while Deliveroo is repositioned, Adjusted EBITDA falls to "
                  f"{pct(path[1]['thesis'], 2)} of GOV in Q1 27, level with the Q1 26 low of {pct(M['margin_trough_actual']['value'], 2)}. "
                  f"When the promotions end, margins step up to {pct(path[3]['thesis'], 2)} in Q3 27. The model's base case has no 1H 27 dip ({pct(path[1]['base'], 2)} in Q1 27): "
                  "the thesis is a deeper, shorter trough, not a lower path.",
         "figures": [fig("Adjusted EBITDA / GOV, Q1 26 (reported low)", pct(M["margin_trough_actual"]["value"], 2), "D"),
                     fig("Q1 27: model base / thesis", f"{pct(path[1]['base'], 2)} / {pct(path[1]['thesis'], 2)}", "M/C"),
                     fig("Q3 27: model base / thesis", f"{pct(path[3]['base'], 2)} / {pct(path[3]['thesis'], 2)}", "M/C"),
                     fig("1H 27 promotion spend", f"{A['invest_1h27_bps']['value']} bps of GOV ({mm(sum(inv.values()))})", "A")],
         "margin_path": path, "assumption": A["invest_1h27_bps"]["note"],
         "signpost": "Guidance for Q1 27 Adjusted EBITDA below the seasonal pattern, then a 2H 27 guide that steps up as Deliveroo promotions end.",
         "link": ("unit", "Unit economics: per-order waterfall and AOV tree")},
        {"key": "ads", "title": "Ad load has room to rise toward Uber and Instacart",
         "claim": f"The twin puts DoorDash's FY27 ad load at {pct(load_fy27['dash_sa'], 2)} of GOV against {pct(load_fy27['uber'], 2)} at Uber Delivery and "
                  f"{pct(load_fy27['cart_sa'], 2)} at Instacart. At {pct(A['ad_load_fy27']['value'], 1)} in FY27 ads add {mm(d_rev)} of revenue and {mm(d_eb)} of Adjusted EBITDA; "
                  f"Uber's load would add {mm(par['uber'])} of revenue and Instacart's {mm(par['cart_sa'])}.",
         "figures": [fig("FY27 ad load: DoorDash / Uber Delivery / Instacart", f"{pct(load_fy27['dash_sa'], 2)} / {pct(load_fy27['uber'], 2)} / {pct(load_fy27['cart_sa'], 2)}", "T", src_ads),
                     fig("Disclosed: Instacart ads / GTV (Q3 26); Uber Delivery ads passed 2% of bookings", "3.1%; 2%+", "D"),
                     fig("Thesis FY27 ad load", pct(A["ad_load_fy27"]["value"], 1), "A"),
                     fig("Added FY27 revenue / Adjusted EBITDA", f"{mm(d_rev)} / {mm(d_eb)}", "C", "(load − twin load) × FY27 GOV; × 75% margin")],
         "assumption": A["ad_load_fy27"]["note"],
         "signpost": "DoorDash disclosing an ad figure again; sponsored listings and retail-media formats in new verticals.",
         "link": ("ads", "Advertising: ad simulator and peer ad loads")},
        {"key": "moat", "title": "The marketplace is harder to disintermediate than it looks",
         "claim": f"DoorDash holds about {pct(M['us_share']['value'], 0)} of US delivery, members place about {pct(member_orders, 0)} of orders and delivery is "
                  f"{pct(penetration, 1)} of US restaurant sales. An agent that orders food still needs the merchant network, the Dasher network and the membership "
                  f"economics behind them. New verticals are about {pct(nv_share, 0)} of US GOV with bigger baskets; at {pct(A['nv_growth']['value'], 0)} growth "
                  f"they add about {nv_pts * 100:.1f} points to US GOV growth in 2027.",
         "figures": [fig("US delivery share (card panel, Jan 26)", pct(M["us_share"]["value"], 0), "T"), fig(f"Members' share of orders ({qname(pen_q)})", pct(member_orders, 0), "T", src(ser)),
                     fig(f"New verticals, share of US GOV ({qname(nv_q)})", pct(nv_share, 1), "T", src(ser)),
                     fig("New-vertical growth FY27 / points added to US GOV growth", f"{pct(A['nv_growth']['value'], 0)} / {nv_pts * 100:.1f}", "A/C")],
         "assumption": A["nv_growth"]["note"] + " The twin has no metric for exposure to ordering agents yet.",
         "signpost": "Share holding or rising as agent ordering launches; merchant and Dasher counts disclosed as time series.",
         "link": ("peers", "Peers: DoorDash vs Uber Delivery vs Instacart")},
        {"key": "deal", "title": "Instacart: accretive even without the headline synergies",
         "claim": f"The deal simulator gives a {pct(deal['p_close_market'], 0)} chance of closing and net run-rate synergies of {mm(deal['net_syn_p50'])} at the median; the chance of "
                  f"reaching the company's $500mm is only {pct(deal['p_syn_500'], 0)}. Adding {mm(A['cart_basket_syn_mm']['value'])} for bigger combined baskets and the ads on them "
                  f"gives about {mm(syn)}. Even at the median the deal is about {pct(M['acc_fy29']['value'], 0)} accretive to FY29 per-share earnings if it closes "
                  f"({pct(deal['p_acc29'], 0)} of closed paths are accretive).",
         "figures": [fig("Chance of closing (matched to the arbitrage spread)", pct(deal["p_close_market"], 0), "T", src_deal),
                     fig("Net run-rate synergies, median / chance of $500mm+", f"{mm(deal['net_syn_p50'])} / {pct(deal['p_syn_500'], 0)}", "T", src_deal),
                     fig("Company target, net synergies", "$500mm+", "D"),
                     fig("Basket and ads synergy not in the simulator", mm(A["cart_basket_syn_mm"]["value"]), "A"),
                     fig("FY29 accretion after stock comp, median if closed", pct(M["acc_fy29"]["value"], 0), "T", src_deal)],
         "assumption": A["cart_basket_syn_mm"]["note"],
         "signpost": "Regulatory path (second request or consent terms) and Uber's Carrot Ads contract: the simulator's two largest swing factors.",
         "link": ("deal", "Instacart deal: closing, synergies, accretion")},
    ]
    return {"pillars": pillars,
            "headline": [fig("Q1 27 margin trough", pct(path[1]["thesis"], 2) + " of GOV", "C"), fig("FY27 Adjusted EBITDA, thesis", mm(eb27), "C"),
                         fig("Deal synergies, median + baskets", mm(syn), "T/A")],
            "caveats": ["The 2027 path comes from the model's base case rebuilt by hand; the twin itself nowcasts only Q4 26.",
                        "The 1H 27 trough is a draft assumption: nothing in the twin or the model yet encodes Deliveroo's promotions or their end."]}


def build() -> dict:
    c = json.loads(CONTENT.read_text())
    out = {t: {"view": c[t]["view"], **f(c[t])} for t, f in (("META", meta), ("GOOGL", googl), ("DASH", dash))}
    out["_sources"] = dict(SOURCES)
    return out


if __name__ == "__main__":
    print(json.dumps(build(), indent=1)[:6000])
