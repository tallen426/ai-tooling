# Phase 3 gate: point-in-time backtests (BACKTEST — not part of the live record)

As of 2026-11-30.
- **Code:** `fsite/backtest.py` (guard and runner), `fsite/score_backtest.py` (Phase 2 engine, unchanged).
- **Outputs:** `data/backtests/<E>_<Q>.json` plus `_consumed.parquet`; `data/scores/forecast_scores_backtest.parquet`, `summary_backtest.json`, `attribution_backtest.parquet`, `hindsight_register.csv`.
- **Protocol:** R8 and R8a in `DECISIONS.md`, fixed before any results were looked at. R8a was added after a leakage test failed (see "Leaks found"); every point was then re-run under it.
- **Tests:** all 13 pass, including 5 leakage tests; 95,694 macro rows checked against their ALFRED vintage. The macro test now takes 69 minutes; it needs vectorising before it goes into CI (Phase 4).

> Everything below is a **backtest**: the twin as it exists today, re-run on data that was available at each date.
> It is **not** evidence of what I forecast at the time. It is kept separate from the live pre-print record, and the site will label it that way.

## What was run

| | |
|---|---|
| Flagships | META, GOOGL, DASH |
| Quarters | Q4 2024 – Q3 2026 (8) |
| As-of date | the print date (ET) minus 7 days; the forecast is timestamped 23:59 ET that day |
| Model | twin graph `g-7d71da5b6bc7`; SVI, 15,000 steps, 2 restarts, 1,000 posterior samples, seed 0 (identical for every point) |
| Points | 24 attempted: **23 scored**, **1 not runnable** (META Q4 2025, see below) |
| Forecasts scored | **85** (23 revenue + 62 KPI) |
| Rows consumed | 228,836, every one logged with its effective `known_at` |

### What the guard does to each input
1. **Company figures:** a reported or derived value counts as known only from its EDGAR print time (min of 8-K acceptance and midnight ET on the dateline day). It is never taken from the store's own `known_at` stamp.
2. **Macro and FX series:** rebuilt from the ALFRED vintage on the as-of date (95,694 rows). A month that had not been published yet is dropped.
3. **Ontology assumption:** one exogenous input, `META legal_disclosed`, uses the value its ontology states, 0, for future quarters (108 rows, each flagged `assumption`).
4. **Removals:** 84 rows were removed for failing rule 1 or 2: DASH Q3 26 61, DASH other quarters 8, GOOGL 10, META 5.

### META Q4 2025: not runnable
- The META twin needs real disposable income (DSPIC96) for the quarter it forecasts.
- On 21 Jan 2026, ALFRED had it only through **Sep 2025**, because the BEA releases were delayed after the shutdown.
- The ontology states no assumption for this input, so the point is recorded as `NOT RUNNABLE`, not filled with a guess. META has 7 scored quarters.

## Results: every forecast is in `forecast_scores_backtest.parquet`, losses included

### Revenue (23 forecasts)

| Baseline | n | Wins | Losses | Pooled skill |
|---|---|---|---|---|
| Consensus (Wayback, captured before the as-of date) | 11 | 7 | **4** | +0.12 |
| Guidance midpoint (META only) | 7 | 6 | 1 | +0.50 |
| Seasonal naive | 23 | 23 | 0 | +0.89 (a weak bar) |
| ETS | 23 | 17 | **6** | +0.48 |

- **Calibration:** the 80% band caught **15 of 23** (65%) and the 50% band 10 of 23 (43%). The revenue intervals are too narrow.
- **Direction vs consensus:** 8 of 11 (95% CI 0.43–0.90), one-sided binomial p = 0.11.
- **Diebold–Mariano vs consensus:** p = 0.58. **No significant skill against consensus.**
- **Market:** the sign of the excess return matched in 8 of 11.

| Co. | Q | My p50 | Actual | APE | ETS APE | In 80%? | PIT |
|---|---|---|---|---|---|---|---|
| DASH | Q4 24 | 2,904 | 2,873 | 1.1% | 1.8% | yes | 0.28 |
| DASH | Q1 25 | 3,108 | 3,032 | 2.5% | 2.6% | **no** | 0.07 |
| DASH | Q2 25 | 3,201 | 3,284 | 2.5% | 5.8% | **no** | 0.93 |
| DASH | Q3 25 | 3,393 | 3,446 | 1.5% | **0.9%** | yes | 0.81 |
| DASH | Q4 25 | 4,024 | 3,955 | 1.8% | 9.5% | yes | 0.18 |
| DASH | Q1 26 | 4,227 | 4,036 | **4.7%** | **1.1%** | **no** | 0.00 |
| DASH | Q2 26 | 4,330 | 4,454 | 2.8% | 6.6% | **no** | 0.99 |
| DASH | Q3 26 | 4,653 | 4,616 | 0.8% | 0.7% | yes | 0.30 |
| GOOGL | Q4 24 | 100,353 | 96,469 | **4.0%** | **2.1%** | **no** | 0.05 |
| GOOGL | Q1 25 | 93,123 | 90,234 | 3.2% | **1.7%** | **no** | 0.07 |
| GOOGL | Q2 25 | 96,433 | 96,428 | 0.0% | 5.8% | yes | 0.50 |
| GOOGL | Q3 25 | 98,946 | 102,346 | 3.3% | 5.3% | **no** | 0.95 |
| GOOGL | Q4 25 | 115,270 | 113,828 | 1.3% | 2.6% | yes | 0.25 |
| GOOGL | Q1 26 | 108,789 | 109,896 | 1.0% | 1.3% | yes | 0.71 |
| GOOGL | Q2 26 | 117,673 | 119,796 | 1.8% | 6.3% | yes | 0.88 |
| GOOGL | Q3 26 | 126,346 | 127,577 | 1.0% | 3.5% | yes | 0.66 |
| META | Q4 24 | 47,711 | 48,386 | 1.4% | 6.1% | yes | 0.68 |
| META | Q1 25 | 42,077 | 42,314 | 0.6% | 0.9% | yes | 0.57 |
| META | Q2 25 | 45,102 | 47,516 | **5.1%** | 5.5% | **no** | 0.96 |
| META | Q3 25 | 49,829 | 51,242 | 2.8% | 5.4% | yes | 0.90 |
| META | Q4 25 | — | — | not runnable | | | |
| META | Q1 26 | 55,735 | 56,311 | 1.0% | 8.5% | yes | 0.64 |
| META | Q2 26 | 62,428 | 60,801 | 2.7% | **2.1%** | yes | 0.13 |
| META | Q3 26 | 64,777 | 64,601 | 0.3% | 4.2% | yes | 0.46 |

($mm; **bold** marks my larger errors and quarters where ETS beat me.)

**Head-to-head against consensus (all 11 cases where a pre-as-of capture exists):**

| Co. | Q | Mine | Consensus | Result |
|---|---|---|---|---|
| META | Q4 24 | 1.4% | 2.9% | win |
| META | Q1 25 | 0.6% | 2.2% | win |
| META | Q2 25 | 5.1% | 6.4% | win |
| META | Q3 26 | 0.3% | 2.0% | win |
| GOOGL | Q4 24 | 4.0% | **0.2%** | **loss** |
| GOOGL | Q1 25 | 3.2% | **1.2%** | **loss** |
| GOOGL | Q2 25 | 0.0% | 2.9% | win |
| GOOGL | Q3 26 | 1.0% | **0.1%** | **loss** |
| DASH | Q4 24 | 1.1% | 1.2% | win |
| DASH | Q1 25 | 2.5% | **1.9%** | **loss** |
| DASH | Q2 25 | 2.5% | 3.8% | win |

### KPIs (62 forecasts): this is where the model is weakest

| Co. | Metric | n | MAPE (mine) | ETS | Seasonal naive | 80% coverage | Mean PIT |
|---|---|---|---|---|---|---|---|
| GOOGL | **Cloud revenue** | 8 | **26.9%** | 9.5% | 32.6% | **0 of 8** | 0.13 |
| GOOGL | **Search revenue** | 8 | **10.5%** | 5.9% | 12.3% | **1 of 8** | 0.68 |
| GOOGL | Capex | 8 | 7.3% | 16.1% | 43.0% | 7 of 8 | 0.53 |
| DASH | Adj. EBITDA | 8 | 6.1% | 6.6% | 30.4% | 8 of 8 | 0.51 |
| DASH | Orders | 8 | 2.0% | 3.4% | 19.3% | **4 of 8** | **0.18** |
| DASH | Marketplace GOV | 8 | 1.0% | 8.4% | 22.6% | 6 of 8 | 0.36 |
| META | Ad revenue | 7 | 2.0% | 3.8% | 19.4% | 6 of 7 | 0.60 |
| META | DAP | 7 | 1.1% | **0.9%** | 4.7% | 6 of 7 | 0.60 |

- **Overall KPI record:**
  - 80% coverage 61%; PIT uniformity is **rejected** (KS p = 0.016).
  - ETS: 35 wins, 26 losses, pooled skill +0.03, which is barely better.
  - Guidance midpoint, on DASH GOV and adj. EBITDA: **9 wins, 7 losses, skill −0.23**.
  - On adj. EBITDA DASH's own guide beat me in 5 of 8 quarters (my error 6.1%, the guide's 4.1%).
- **GOOGL segments are not usable.**
  - Cloud was off by 13–43% in every quarter.
  - The Search forecast swings $63bn → $42bn → $57bn over three consecutive quarters, while total revenue stays within 1–2%.
  - The two SVI restarts disagree by up to 1.2m in loss for GOOGL and 0.5m for META; for DASH the gap is 0–190.
  - My reading: the split across segments is not pinned down by the data, so the fit settles on different splits each time.
  - R8 fixes the method, so I have **not** re-tuned it. It is a finding for Phase 4 and for your judgment (see "Decisions for you").
- **DASH orders are over-called:** mean PIT 0.18, and orders added to the revenue error in 7 of 8 quarters (Shapley), 2 of them negligible. This is the same bias as the live Q3 26 forecast.

### Error attribution (Shapley; `attribution_backtest.parquet`)
- **DASH:**
  - The largest contributor is **orders** in Q4 25, Q1 26 and Q3 26.
  - It is **net revenue margin** in Q4 24, Q1 25, Q2 25 and Q2 26, and **GOV per order** in Q3 25.
  - GOV per order mostly offsets the orders error: per-order basket size was under-called.
- **GOOGL:** segment contributions are large and offset each other. In Q4 24 Cloud was +5.2bn and Search −4.2bn on a total error of +3.9bn. The attribution confirms the segment split is unstable.

## The hindsight problem: why these are not evidence of ex-ante skill
- **The twin was built in 2026,** after most of these quarters had printed. Its structure, its choice of drivers and its priors could reflect what happened.
- **The guard stops data from leaking.** It does not stop knowledge leaking through the modeller.
- **`hindsight_register.csv`** lists **91 ontology objects** (DASH 63, GOOGL 17, META 11) whose text cites a dated fact later than the first as-of date.
  - Most DASH entries are the Instacart deal and the 2026 advertising notes.
  - The search is crude and errs toward including too much. It shows the problem is real; it is not a precise count.
- **What the backtest does show:**
  - the point-in-time machinery works;
  - the leakage tests have teeth: one caught a real leak, and the ALFRED rebuild it forced exposed a second;
  - the model's errors and biases are visible: GOOGL segments, DASH orders, narrow intervals.
- **Only pre-registered forecasts (Phase 5) can show skill.**

## Leaks found and fixed
1. **Mis-dated rows in the digital-twin store.** Rows of reported values carry a `known_at` before the print, and some have a later write time:
   - DASH 37 rows, with Q3 26 actuals stamped 2026-08-05 but written on 2026-11-06;
   - also AAPL 22, RDDT 4, PINS 2, NFLX 2, ADMKT 1.
   - The print-time clamp neutralises them. **The live record is unaffected**: the live DASH freeze is dated 10-20, before those rows were written.
   - **This is a bug in the twin store's ingest that you should fix** (see "Decisions for you").
2. **Macro values that were not yet published (R8a).** The store gives macro rows a synthetic `known_at` and holds revised values. The leakage test caught DASH Q4 24 using the full January 2025 WTI average when only part of it was available.
   - **First fix:** all macro and FX inputs are rebuilt from ALFRED vintages, and every point was re-run.
   - **What the rerun revealed:** META Q4 25 had used real DPI for Oct–Nov 2025, stamped as known 2025-11-30 and 2025-12-30, that BEA had not published by the as-of date. That point is now not runnable.
   - **Old outputs:** the first-run outputs (24 JSON + 24 logs) are kept in `data/backtests/_superseded_v1/` and are not scored.
   - **Effect of the fix:** v1 gave 88 forecasts; this run gives 85. On revenue, the consensus record went from 7/5 to 7/4, and 80% coverage fell slightly, from 0.64 to 0.62 overall.
3. **Test bug fixed in this gate:** the macro test averaged daily store rows over a month. It now compares like with like: daily and weekly store rows against the same ALFRED observation, monthly rows against the monthly mean. The guard itself was correct.

## Decisions for you
1. **GOOGL segment model.** Options:
   - (a) publish the backtest as is, with the segment failure shown;
   - (b) a pre-registered fix to the twin (for example, a stronger prior on segment shares, or more SVI steps and restarts), with the change logged and the backtest re-run as v2 next to v1.
   - I recommend (a) for this gate. Any model change should go through Phase 5 pre-registration, not be tuned against these results.
2. **Twin store `known_at` bug.** Fix it in `~/Claude/digital-twin`? It doesn't affect the live record, but it would leak into any future backtest that lacks the clamp.
3. **Approve Phase 3** and move on to Phase 4 (the site).
