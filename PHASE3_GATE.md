# Phase 3 gate: point-in-time backtests (BACKTEST — not part of the live record)

As of 2026-11-30. **Version v3** (R9). v2 is kept and compared below.
- **Code:** `fsite/backtest.py` (guard and runner), `fsite/score_backtest.py` (Phase 2 engine, unchanged).
- **Outputs:**
  - `data/backtests/<E>_<Q>.json` plus `_consumed.parquet`;
  - `data/scores/forecast_scores_backtest.parquet`, `summary_backtest.json`, `attribution_backtest.parquet`, `hindsight_register.csv`.
  - v2 is in `data/backtests/_superseded_v2/` and `data/scores/_superseded_v2/`; v1 is in `data/backtests/_superseded_v1/`.
- **Protocol:** R8, R8a and R9 in `DECISIONS.md`. R9 was committed (`171fd2d`) before any v3 result existed.
- **Tests:** all 13 pass, including 5 leakage tests. 95,694 macro rows were checked against their ALFRED vintage. The macro test has been rewritten as a table join, so the suite runs in 8 seconds instead of 69 minutes. Two planted errors (a value off by 2%, and an unpublished month) are both caught.

> Everything below is a **backtest**: the twin as it exists today, re-run on data that was available at each date.
> It is **not** evidence of what I forecast at the time. It is kept separate from the live pre-print record, and the site will label it that way.

## Versions, and why there are three

| Version | What changed | Why | Status |
|---|---|---|---|
| v1 | first run | — | superseded: the leakage test caught WTI data used before ALFRED published it |
| v2 | R8a: all macro and FX inputs rebuilt from ALFRED vintages | leak fix | superseded: harness bug (R9) |
| **v3** | R9: the twin's own observation-noise floor applied (GOOGL 1%, META 1%, DASH 0.5%) | the harness had skipped a step the live estimator always runs, breaching R8's "estimator unmodified" | **current** |

**What is disclosed about R9:**
- **It was found because v2's GOOGL segments looked bad** and you asked for a fix. A bug that had flattered the results might never have been looked for; that is a selection effect, and it is stated here and on the site.
- **What limits it:**
  - nothing in the model changed (graph, priors, fit settings);
  - all three flagships were re-run, not only GOOGL;
  - v2 stays published next to v3.
- **v3 is not better everywhere.** Revenue calibration and the revenue record against ETS both got slightly *worse* (see the comparison table).
- **GOOGL's 1% floor is in the twin's uncommitted working config.** git can't show whether it was applied to the live 10-19 GOOGL freeze. META's and DASH's floors were committed on 10-14 and 10-15, before their live freezes.

## What was run

| | |
|---|---|
| Flagships | META, GOOGL, DASH |
| Quarters | Q4 2024 – Q3 2026 (8) |
| As-of date | print date (ET) minus 7 days; forecast timestamped 23:59 ET that day |
| Model | twin graph `g-7d71da5b6bc7` with the per-entity noise floor from the twin's config; SVI, 15,000 steps, 2 restarts, 1,000 samples, seed 0 for every point |
| Points | 24 attempted: **23 scored**, **1 not runnable** (META Q4 2025) |
| Forecasts scored | **85** (23 revenue + 62 KPI) |

### What the guard does to each input
1. **Company figures:** a reported or derived value counts as known only from its EDGAR print time (min of 8-K acceptance and midnight ET on the dateline day).
2. **Macro and FX:** rebuilt from the ALFRED vintage on the as-of date. A month not yet published is dropped.
3. **Ontology assumption:** `META legal_disclosed` uses its stated value of 0 for future quarters. Each such row is flagged.
4. **Removals:** 84 rows removed (DASH 69, GOOGL 10, META 5), all for failing rule 1 or 2.

Every consumed row is logged with its effective `known_at` in `<E>_<Q>_consumed.parquet`.

### META Q4 2025: not runnable
The META twin needs real disposable income (DSPIC96) for the forecast quarter. On 21 Jan 2026, ALFRED had it only through Sep 2025, because BEA releases were delayed after the shutdown. The ontology states no assumption for this input, so the point is recorded as `NOT RUNNABLE`, not filled with a guess.

### Did the fit settle?
SVI restart losses: final losses of the two restarts.

| | v2 | v3 |
|---|---|---|
| GOOGL | 1.9m – 13.3m; restarts differ by up to 1.2m | 5,009 – 16,457; one restart is consistently ~3,300–3,400 worse (the better one is kept) |
| META | 1.1m – 2.8m; differ by up to 0.48m | 3,445 – 6,964; differ by 250–780 |
| DASH | 2.5k – 4.1k; differ by 0–190 | 1,962 – 3,236; differ by 4–110 |

The GOOGL second restart still lands in a worse optimum every time. With only 2 restarts, a third optimum could go unseen. I haven't added restarts, because R8 fixes the settings.

## Results v3: every forecast is in `forecast_scores_backtest.parquet`, losses included

### Revenue (23 forecasts)

| Baseline | n | Wins | Losses | Pooled skill |
|---|---|---|---|---|
| Consensus (Wayback, captured before the as-of date) | 11 | 7 | **4** | +0.17 |
| Guidance midpoint (META only) | 7 | 5 | **2** | +0.38 |
| Seasonal naive | 23 | 23 | 0 | +0.88 (a weak bar) |
| ETS | 23 | 15 | **8** | +0.44 |

- **Calibration:** the 80% band caught **14 of 23** (61%) and the 50% band 9 of 23 (39%). **Revenue intervals are too narrow,** worst for DASH (3 of 8).
- **Direction vs consensus:** 8 of 11 (95% CI 0.43–0.90), one-sided binomial p = 0.11.
- **Diebold–Mariano vs consensus:** p = 0.49. **No significant skill against consensus.**
- **Market:** the sign of the excess return matched in 8 of 11.

| Co. | Q | My p50 | Actual | APE | ETS APE | In 80%? | PIT |
|---|---|---|---|---|---|---|---|
| DASH | Q4 24 | 2,871 | 2,873 | 0.1% | 1.8% | yes | 0.52 |
| DASH | Q1 25 | 3,132 | 3,032 | **3.3%** | **2.6%** | **no** | 0.04 |
| DASH | Q2 25 | 3,194 | 3,284 | 2.7% | 5.8% | **no** | 0.92 |
| DASH | Q3 25 | 3,401 | 3,446 | 1.3% | **0.9%** | yes | 0.75 |
| DASH | Q4 25 | 3,968 | 3,955 | 0.3% | 9.5% | yes | 0.45 |
| DASH | Q1 26 | 4,255 | 4,036 | **5.4%** | **1.1%** | **no** | 0.00 |
| DASH | Q2 26 | 4,259 | 4,454 | 4.4% | 6.6% | **no** | 1.00 |
| DASH | Q3 26 | 4,747 | 4,616 | **2.8%** | **0.7%** | **no** | 0.04 |
| GOOGL | Q4 24 | 99,451 | 96,469 | **3.1%** | **2.1%** | **no** | 0.06 |
| GOOGL | Q1 25 | 91,605 | 90,234 | 1.5% | 1.7% | yes | 0.22 |
| GOOGL | Q2 25 | 97,108 | 96,428 | 0.7% | 5.8% | yes | 0.39 |
| GOOGL | Q3 25 | 101,123 | 102,346 | 1.2% | 5.3% | yes | 0.74 |
| GOOGL | Q4 25 | 117,455 | 113,828 | **3.2%** | **2.6%** | **no** | 0.05 |
| GOOGL | Q1 26 | 110,378 | 109,896 | 0.4% | 1.3% | yes | 0.40 |
| GOOGL | Q2 26 | 117,229 | 119,796 | 2.1% | 6.3% | yes | 0.82 |
| GOOGL | Q3 26 | 125,579 | 127,577 | 1.6% | 3.5% | yes | 0.73 |
| META | Q4 24 | 48,201 | 48,386 | 0.4% | 6.1% | yes | 0.54 |
| META | Q1 25 | 42,294 | 42,314 | 0.0% | 0.9% | yes | 0.51 |
| META | Q2 25 | 44,610 | 47,516 | **6.1%** | **5.5%** | **no** | 0.98 |
| META | Q3 25 | 49,475 | 51,242 | 3.4% | 5.4% | **no** | 0.90 |
| META | Q4 25 | — | — | not runnable | | | |
| META | Q1 26 | 58,153 | 56,311 | 3.3% | 8.5% | yes | 0.16 |
| META | Q2 26 | 62,393 | 60,801 | **2.6%** | **2.1%** | yes | 0.20 |
| META | Q3 26 | 65,216 | 64,601 | 1.0% | 4.2% | yes | 0.39 |

($mm; **bold** marks quarters where ETS beat me.)

**Head-to-head against consensus (all 11 cases with a pre-as-of capture):**

| Co. | Q | Mine | Consensus | Result |
|---|---|---|---|---|
| META | Q4 24 | 0.4% | 2.9% | win |
| META | Q1 25 | 0.0% | 2.2% | win |
| META | Q2 25 | 6.1% | 6.4% | win |
| META | Q3 26 | 1.0% | 2.0% | win |
| GOOGL | Q4 24 | 3.1% | **0.2%** | **loss** |
| GOOGL | Q1 25 | 1.5% | **1.2%** | **loss** |
| GOOGL | Q2 25 | 0.7% | 2.9% | win |
| GOOGL | Q3 26 | 1.6% | **0.1%** | **loss** |
| DASH | Q4 24 | 0.1% | 1.2% | win |
| DASH | Q1 25 | 3.3% | **1.9%** | **loss** |
| DASH | Q2 25 | 2.7% | 3.8% | win |

### KPIs (62 forecasts)

| Co. | Metric | n | MAPE (mine) | ETS | Seasonal naive | Beats ETS | 80% coverage | Mean PIT |
|---|---|---|---|---|---|---|---|---|
| GOOGL | Search revenue | 8 | 1.7% | 5.9% | 12.3% | 7 of 8 | 7 of 8 | 0.34 |
| GOOGL | **Cloud revenue** | 8 | **6.9%** | 9.5% | 32.6% | 5 of 7 | **2 of 8** | **0.73** |
| GOOGL | **Capex** | 8 | **9.5%** | 16.1% | 43.0% | 8 of 8 | 7 of 8 | 0.62 |
| DASH | Adj. EBITDA | 8 | 4.1% | 6.6% | 30.4% | 6 of 8 | 8 of 8 | 0.49 |
| DASH | Orders | 8 | 2.1% | 3.4% | 19.3% | 5 of 8 | **4 of 8** | **0.21** |
| DASH | Marketplace GOV | 8 | 1.1% | 8.4% | 22.6% | 7 of 8 | 7 of 8 | 0.43 |
| META | Ad revenue | 7 | 2.5% | 3.8% | 19.4% | 5 of 7 | 6 of 7 | 0.50 |
| META | DAP | 7 | 0.7% | 0.9% | 4.7% | 5 of 7 | 7 of 7 | 0.41 |

- **Overall KPI record:**
  - 80% coverage 77% (48 of 62); PIT uniformity is not rejected (KS p = 0.39).
  - Against ETS: 48 wins, 13 losses, pooled skill +0.47.
  - Against the guidance midpoint (DASH GOV and adj. EBITDA): 10 wins, 6 losses, skill +0.09.
  - **On adj. EBITDA, DASH's own guide ties me:** 4.1% vs 4.1%, 4 wins each.
- **GOOGL Cloud under-calls the acceleration.** It was within 2–6% through 2025, then **9.8%, 12.4% and 14.3% below** in Q1–Q3 2026, with PIT above 0.99 each time. The model's drift can't keep up with Cloud's growth. This is a real forecasting error, not an artefact of the fit.
- **GOOGL capex** was under-called by 9.5–16.9% in 5 of 8 quarters (Q1 25, Q2 25, Q4 25, Q1 26, Q2 26) and over-called by 1.9–6.4% in the other three.
- **DASH orders are over-called:** mean PIT 0.21, and only 4 of 8 inside the 80% band.
- **DASH revenue intervals are too narrow:** only 3 of 8 inside the band, with PITs of 0.00, 0.04, 0.04, 0.92 and 1.00 outside it.

### Error attribution (Shapley; `attribution_backtest.parquet`)
- **GOOGL, Q1–Q3 2026:** the largest contributor to the revenue error is **Cloud** (−2.0bn, −3.1bn, −4.4bn). In Q4 24, Q1 25 and Q4 25 it is the **rest** (Network, SPD, Other Bets, hedging), which was over-called by 0.6–2.6bn.
- **META:**
  - the misses in Q2 25 and Q3 25 are **ad revenue per DAP** (−2.8bn, −1.3bn): I under-called monetisation;
  - Q1 26 and Q2 26 are **DAP** over-calls (+1.0bn, +1.2bn).
  - This is the same pattern as the live Q3 26 forecast.
- **DASH:**
  - **orders** added to the revenue error in 7 of 8 quarters, by +72 to +174 in five of them;
  - GOV per order offset it in 7 of 8;
  - net revenue margin was the largest driver in Q2 25 and Q2 26.

## v2 vs v3, per metric (so the effect of R9 is visible)

| Co. | Metric | MAPE v2 | MAPE v3 | 80% cov. v2 | 80% cov. v3 |
|---|---|---|---|---|---|
| GOOGL | Search | 10.5% | **1.7%** | 1/8 | 7/8 |
| GOOGL | Cloud | 26.9% | **6.9%** | 0/8 | 2/8 |
| GOOGL | Capex | 7.3% | 9.5% (worse) | 7/8 | 7/8 |
| GOOGL | Revenue | 1.9% | 1.7% | 5/8 | 6/8 |
| META | Revenue | 2.0% | 2.4% (worse) | 6/7 | 5/7 (worse) |
| META | Ad revenue | 2.0% | 2.5% (worse) | 6/7 | 6/7 |
| META | DAP | 1.1% | 0.7% | 6/7 | 7/7 |
| DASH | Revenue | 2.2% | 2.6% (worse) | 4/8 | 3/8 (worse) |
| DASH | Orders | 2.0% | 2.1% | 4/8 | 4/8 |
| DASH | GOV | 1.0% | 1.1% | 6/8 | 7/8 |
| DASH | Adj. EBITDA | 6.1% | **4.1%** | 8/8 | 8/8 |

**Pooled:**
- **Revenue:**
  - against consensus 7/4 in both versions;
  - against ETS 17/6 in v2, 15/8 in v3;
  - 80% coverage 15/23 in v2, 14/23 in v3.
- **KPIs:**
  - against ETS 35/26 in v2, 48/13 in v3;
  - 80% coverage 61% in v2, 77% in v3.

**R9 fixed the GOOGL segments and helped the KPIs. It slightly hurt revenue accuracy and calibration for META and DASH.**

## The hindsight problem: why these are not evidence of ex-ante skill
- **The twin was built in 2026,** after most of these quarters had printed. Its structure, its choice of drivers and its priors could reflect what happened. The guard stops data from leaking; it does not stop knowledge leaking through the modeller.
- **`hindsight_register.csv`** lists **91 ontology objects** (DASH 63, GOOGL 17, META 11) whose text cites a dated fact later than the first as-of date. The search is crude and errs toward including too much.
- **R9 adds a second form of hindsight:** a harness bug was found by looking at results.
- **Only pre-registered forecasts (Phase 5) can show skill.**

## Leaks and bugs found
1. **Mis-dated rows in the digital-twin store.** Reported values carry a `known_at` before the print:
   - DASH 37 rows, including Q3 26 actuals stamped 2026-08-05 but written on 2026-11-06;
   - also AAPL 22, RDDT 4, PINS 2, NFLX 2, ADMKT 1.
   - The print-time clamp neutralises them, and the live record is unaffected. **The twin's ingest should be fixed.**
2. **Macro values not yet published (R8a).** The leakage test caught DASH Q4 24 using a full-month January 2025 WTI average. The ALFRED rebuild then showed META Q4 25 had used real DPI for Oct–Nov 2025 that BEA had not published by the as-of date; that point is now not runnable.
3. **Harness noise-floor omission (R9).** See "Versions" above.
4. **Leakage-test bugs, fixed:**
   - daily store rows had been compared with a monthly mean;
   - the test was too slow to run in CI.
   - The guard itself was correct in both cases.

## Decisions for you
1. **Approve Phase 3 (v3)** and move on to Phase 4 (the site), which will show v3 as current and v2 as superseded, with the reason.
2. **Twin store `known_at` bug:** fix it in `~/Claude/digital-twin`?
3. **GOOGL noise floor:** commit the 1% floor to the twin's config? It's live in your working copy but not committed. I won't touch the digital-twin repo, which has other uncommitted work of yours, without your go-ahead.
