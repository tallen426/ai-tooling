# Phase 1 gate: raw, point-in-time data layer

As of 2026-11-30. Rebuild everything with `uv run python -m fsite.build`, or from the recorded raw files only with `--offline`.
All 7 tests pass (provenance and point-in-time).
The data layer holds 4,231 provenance rows and 1.6 GB of raw files; the raw files are git-ignored, while the manifest and warehouse are committed.

## What exists

| Layer | Source | Coverage | Table |
|---|---|---|---|
| **Earnings events** | EDGAR 8-K Item 2.02 / BABA results 6-K, with acceptance time and Ex-99.1. The print time is the earlier of the acceptance time and midnight ET on the dateline day. | 369 events, 24 tickers, Q4 22 → Q3 26 | `earnings_events.parquet` |
| **XBRL** | Company facts plus per-filing instances, including dimensional facts | 25 tickers | tie-out below |
| **Guidance (all names)** | Ex-99.1 sentences, kept verbatim, with an automated parse | 655 sentences (a review list, not scored) | `guidance.parquet` |
| **Guidance (flagships, exact parse)** | META next-Q revenue, FY expenses and FY capex. DASH next-Q Marketplace GOV and Adj. EBITDA. GOOGL capex from 8 call transcripts on abc.xyz. | META and DASH: all 16 quarters. GOOGL: FY25–26 capex | `guidance_flagship.parquet`, `guidance_transcripts.parquet` |
| **Consensus** | Wayback captures of Yahoo (revenue and EPS) and WSJ (EPS), taken after the previous print and before this one, with the quarter label checked. Primary source = Yahoo, then WSJ; fixed before any scoring. | See the coverage section below | `consensus.parquet` |
| **Macro** | ALFRED vintages for 26 of the twins' series, plus food-away-from-home CPI (SA and NSA) | 40 as-of dates: every live freeze date, and print − 7 days for each flagship backtest quarter. 6.07m rows. UNRATE shows revisions across vintages, as it should. | `macro_vintages.parquet` |
| **Macro (BLS only)** | Two restaurant CPI series that ALFRED doesn't carry (NSA, never revised). Publication times are *estimated* as month end + 20 days, plus the twin's 2025-shutdown overrides. | 2017-01 → 2026-10 | `bls_nsa_series.parquet` |
| **Prices** | Yahoo chart endpoint: daily close and adjusted close for 24 tickers, SPY and QQQ | Dec 2022 → 27 Nov 2026 | `prices_daily.parquet` |
| **GOOGL drivers** | Paid clicks, CPC, network impressions and CPI changes (10-Q/10-K), 16 quarters. TAC rate, 11 quarters. Total RPO (XBRL), 16; Cloud RPO, 3 (disclosed only since 2026). Capex (XBRL), 16. PPI search-ad sales (ALFRED vintages). | | `flagship_drivers.parquet`, `ppi_ad_vintages.parquet` |
| **META drivers** | DAP, 16 quarters. Ad-impression and price-per-ad growth, 11 (Q1 24 →). Capex (XBRL), 16. PPI display-ad sales (ALFRED vintages). | | same |
| **DASH drivers** | CPI food away from home (ALFRED). Wikipedia monthly pageviews for DoorDash, Uber Eats and Instacart as a search-interest proxy, 58 months. | | same |

Every driver row carries `known_at`, the moment it became public. The tests fail if any row is dated after the period it describes or after today.

## Tie-out: model figures vs EDGAR XBRL

**98.64% of 44,836 XBRL-testable cells match exactly.** The 611 findings are listed in full in `data/tieout/MISMATCHES.csv`, as reported earlier:
- 4 wrong values (EXPE trivago revenue FY16–18, EXPE FY18 goodwill impairment);
- 21 probable wrong-row cells (TOST "Cost of revenue" holds only the technology-services component);
- 107 right values filed under a different tag (META restricted cash is worth a look);
- 487 unit-label errors in `SOURCES` (the model values are right);
- 12 SHOP split-adjusted EPS cells, which break "as originally reported";
- 1 unsourced hardcode (WMT Q4 24 dividends per share).

Another 2,275 cells cite S-1 or BABA 6-K text and can't be tested against XBRL.

## Consensus coverage: the weak link

Public consensus captured before the print exists for **31% of quarter × revenue and 49% of quarter × EPS** (Q3 24 → Q3 26, 211 company-quarters). The median capture is 31 days before the print, and half the captures are older than 30 days (flagged `stale_gt_30d`).

| | META | GOOGL | DASH |
|---|---|---|---|
| Revenue consensus, last 9 quarters | 6 / 9 | 4 / 9 | 3 / 9 |
| EPS consensus, last 9 quarters | 8 / 9 | 4 / 9 | 3 / 9 |
| **Q3 26 (live record)** | revenue and EPS | revenue and EPS | **none** |

For the 4 git-evidenced live forecasts, consensus exists for META (both metrics), ABNB (EPS only), and neither DASH nor BABA. So the **direction test against consensus has n = 1–2 on the headline record.** The site will say that.

**Sources disagree.** Yahoo and WSJ differ by more than 3% on EPS in 3 of the 14 quarters where both exist: AMZN Q3 24 by +11.8%, META Q3 26 6.34 vs 6.77, UBER Q4 24. Yahoo's average appears to mix GAAP and adjusted estimates. Under the fixed priority, Yahoo stays primary, and the WSJ figure is stored and will be shown next to it.

## Known gaps and limitations (all recorded, none filled in)

- **Consensus:** missing quarters stay `MISSING`. No later capture, other source or interpolation is substituted.
- **App-usage panels:** no free point-in-time source exists for the DASH and META app panels (Sensor Tower and data.ai are vendor data), so they are recorded as MISSING.
- **Unparsed earnings events:** BABA Mar/Sep/Dec 2023 and Sep/Dec 2025, and SHOP Sep 2024.
- **Guidance for non-flagships:** this is an auto-extracted sentence list only, not scored.
- **GOOGL Cloud backlog:** a Google Cloud breakdown exists only from 2026. Total RPO covers 16 quarters.
- **Unity Q3 23:** the first Item 2.02 8-K was preliminary (9 Oct 2023), and it is treated as the print.
- **BLS publication times:** estimated, and flagged as such.
- **Prices:** come from an unofficial endpoint (Yahoo chart) and are used only for close-to-close returns, never displayed raw.
- **Raw files:** the raw files aren't in git, so CI checks provenance against the committed manifest and warehouse; a full re-fetch has to be run locally.

## Decisions for you at this gate

1. **Widen consensus sources before Phase 2 scores anything?** Wayback also holds some MarketWatch, Zacks and Nasdaq estimate-page captures. Adding them, with a fixed priority order decided now, could lift coverage modestly. It won't help DASH Q3 26: no estimate page for DASH was captured in that window.
2. **Capture today's Q4 2026 consensus pages to Wayback (Save Page Now) for every covered name.** This makes the next quarter's consensus verifiable instead of depending on whether a capture happens to exist. It belongs to Phase 5 and is an outward-facing request to archive.org, so it needs your OK.
3. **Model fixes** (EXPE, TOST, META restricted cash, the SOURCES unit labels, SHOP split) belong in sec-model-builder. Fix them now, or leave them as documented findings?
