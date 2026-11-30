# Phase 2 gate: scoring engine

As of 2026-11-30.
- **Code:** `fsite/universe.py`, `fsite/actuals.py`, `fsite/score.py`.
- **Outputs:** `data/scores/forecast_scores.parquet`, `summary.json`, `attribution.parquet`.
- **Rules:** R5–R7 in `DECISIONS.md` were fixed before scoring, except R7, which is disclosed below. All 8 tests pass.

## What is being scored

| Set | Forecasts | Company-quarters | Evidence |
|---|---|---|---|
| **Headline** | 9 | 3: META, DASH, ABNB (Sept-2026 quarter) | git only (R1) |
| Appendix A: official forecasts with file-time evidence | 18 | 9: APP, CART, EXPE, GOOGL, MSFT, PINS, RBLX, RDDT, UBER | file time only |
| Appendix B: every pre-print freeze, including superseded ones | 44 | 12 | mixed |

- BABA is excluded (R6, at your direction, before scoring).
- The DRIVERS-workbook track is not scored, because the workbooks have no computed values and recalculating them needs LibreOffice.
- Actuals are as first reported, from 10-Q XBRL and the Ex-99.1 release. They are never taken from the Excel models.

## Headline record: every forecast, losses included

Each cell is the absolute % error. A blank means that baseline doesn't exist for that metric, and the reason is stored with the row.

| Co. | Metric | My p50 | Actual | **Mine** | Consensus | Guidance mid | Seas. naive | ETS | In 80% band | PIT |
|---|---|---|---|---|---|---|---|---|---|---|
| ABNB | revenue ($mm) | 4,856.9 | 4,869.0 | **0.2%** | – | 2.9% | 15.9% | 1.1% | yes | 0.60 |
| ABNB | GAAP EPS | 3.34 | 3.16 | **5.8%** | – (R7) | – | 30.1% | 65.3% | yes | 0.30 |
| DASH | orders (m) | 1,012.2 | 993.0 | **1.9%** | – | – | 21.9% | **0.4%** | **no** | 0.07 |
| DASH | Marketplace GOV ($mm) | 34,363 | 33,941 | **1.2%** | – | 1.3% | 26.3% | 1.7% | yes | 0.14 |
| DASH | revenue ($mm) | 4,713.9 | 4,616.0 | **2.1%** | – | – | 25.3% | **0.7%** | yes | 0.17 |
| DASH | Adj. EBITDA ($mm) | 1,046.8 | 1,060.0 | **1.2%** | – | 3.3% | 28.9% | 14.8% | yes | 0.67 |
| META | revenue ($mm) | 62,595 | 64,601 | **3.1%** | **2.0%** | 3.3% | 20.7% | 4.2% | yes | 0.73 |
| META | ad revenue ($mm) | 61,095 | 63,061 | **3.1%** | – | – | 20.6% | 4.0% | yes | 0.73 |
| META | DAP (m) | 3,679 | 3,640 | **1.1%** | – | – | 2.7% | **0.3%** | yes | 0.12 |

Head-to-head (wins / losses), with pooled skill = 1 − ΣAPE_mine / ΣAPE_baseline:

| Baseline | n | Wins | Losses | Pooled skill |
|---|---|---|---|---|
| Consensus | 1 | 0 | **1** | **−0.58** |
| Guidance midpoint | 4 | 4 | 0 | +0.45 |
| Seasonal naive | 9 | 9 | 0 | +0.90 (a weak baseline for growth names) |
| ETS | 9 | 6 | **3** | +0.78 |

- **Calibration:** the 80% band caught 8 of 9 (Wilson 95% CI 0.57–0.98) and the 50% band 5 of 9.
- **PIT values lean low:** 6 of 9 are below 0.5, and on volume metrics (DASH orders and GOV, META DAP) I forecast too high. KS test p = 0.42 at n = 9, which is uninformative.
- **Direction vs consensus:** 0 of 1, on META revenue. I was 1.2% below consensus, and the actual came in 2.0% above it. The binomial test is meaningless at n = 1, and Diebold–Mariano is "n too small (1 < 10)".
- **Market linkage:** 1 of 1. META's excess return on 22 Oct was −5.8%, which matches the sign of my below-consensus revenue call, but the revenue surprise itself was positive. That's one observation, and it says nothing about skill.

## Appendix A (file-time evidence; not in headline statistics)

- **Calibration is poor.** Only 4 of 9 revenue actuals fell inside the 80% band:
  - GOOGL revenue (PIT 0.94) and Cloud (1.00);
  - RBLX revenue and EPS (both ≥ 0.95);
  - RDDT revenue and EPS (0.07);
  - PINS revenue (0.01);
  - EXPE revenue (0.96).
  - The intervals on these non-flagship twins are too narrow.
- **GOOGL Cloud** was the largest miss: forecast $26.5bn against $30.7bn actual (−13.8%). There was no segment recast; Q1 25 is unchanged in the 2026 filing.
- **Against consensus,** GOOGL revenue lost badly: mine was 3.2% off, consensus 0.1%, for a skill of −33.7.
- **EPS errors:** EXPE GAAP EPS 29.7% (I was too high); PINS GAAP EPS forecast −0.05 vs actual +0.04, which is huge in % terms because the base is near zero.

## Error attribution (Shapley over each identity; all flagship revenue forecasts)

| Forecast | Revenue error (fcst − act, $mm) | Driver contributions ($mm) |
|---|---|---|
| META 10-14 (headline) | −2,006 | ad revenue per DAP **−2,630**, DAP +664, other revenue −40. I under-called monetisation and over-called users. |
| DASH 10-20 (headline) | +98 | orders **+89**, net revenue margin +39, GOV per order −31. The over-call was order volume. |
| DASH 09-30 (appendix) | +66 | orders +106, net revenue margin −28, GOV per order −13 |
| GOOGL 10-19 (appendix) | −4,063 | **Cloud −4,250**, rest −732, Search +780, YouTube +140 |

The DASH and META identity residuals (median of a product vs product of medians) are under 0.6% of the error.

## Choices you should know about

1. **R7 (added after the first run).** Public EPS consensus is mostly *adjusted* EPS; PINS showed 0.49 against a 0.04 GAAP actual. So GAAP EPS gets no consensus baseline until your vendor file carries a GAAP-basis figure. This removed the headline's only EPS direction *hit* (ABNB). It doesn't flatter the record.
2. **Bug fixed before reporting:** the guidance parser had taken EXPE's Gross Bookings range as revenue. Guidance is now bound to the word "revenue" and read from the full release text.
3. **Percentage errors are reported per metric family** (revenue, EPS, KPIs). Pooling near-zero GAAP EPS with revenue made the pooled numbers meaningless.
4. **CRPS, the 50% band and PIT** use a two-piece normal fitted to p10/p50/p90, because the frozen files hold only those three quantiles. The site will say so.
5. **PIT and arviz:** PIT values are computed directly, not with arviz, because the frozen files hold no posterior samples to feed it. Arviz stays a dependency for the Phase 3 backtests, which will have samples.

## Vendor consensus slot

Put `data/vendor/consensus.csv` in place (schema in `data/vendor/README.md`, including a `basis` column) and re-run `uv run python -m fsite.score`. Vendor values then become the primary consensus wherever their `as_of` precedes the freeze. They feed scores only and are never displayed. The file is git-ignored.

## What this sample can and can't show

- The headline is **9 forecasts from 3 company-quarters in one quarter**.
- It shows calibrated intervals and consistent wins against guidance and naive baselines, and a loss against ETS on DASH volumes and META DAP.
- It **cannot** show skill against consensus: n = 1, and that one is a loss.
- Phase 3's backtest (8 quarters × 3 flagships) and Phase 5's pre-registration of the Q4 prints are what can.
