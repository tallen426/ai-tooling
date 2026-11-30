# Phase 0: Forensic inventory and forecast ledger

As of 2026-11-30. Read-only against both repos; nothing in them was changed.
Re-run: `python3 phase0/build_ledger.py && python3 phase0/build_ledger_smb.py`.
Files: `ledger_all_freezes.csv` (twin freezes, 53 rows), `ledger_smb_drivers.csv` (DRIVERS workbooks, 18 rows), `edgar_submissions/` (raw EDGAR JSON used for the print times).

## Bottom line

| Evidence class | Company-quarters | Flagships among them | Has EPS target |
|---|---|---|---|
| PRE-PRINT (verified: third-party timestamp) | **0** | 0 | 0 |
| PRE-PRINT (git only) | **4**: META, DASH, ABNB, BABA (all Sept-2026 quarter) | META, DASH | ABNB, BABA only |
| PRE-PRINT (file time only: no commit) | 9 twin (APP, CART, EXPE, GOOGL, MSFT, PINS, RBLX, RDDT, UBER) + 15 DRIVERS workbooks | GOOGL (twin and DRIVERS), META/DASH (DRIVERS) | most |
| POST-PRINT | 2 workbook copies (one is an identical duplicate of a pre-print file) | – | – |

**The honest record is 4 company-quarters, all from one quarter (Sept 2026), and none is externally verified.**
For the flagships it is 2 (META, DASH) on git evidence, and GOOGL has no git evidence at all.
On flagship EPS, n = 0: the META, GOOGL and DASH Q3 twin freezes did not forecast EPS.

What that sample can support:
- **Direction call.** Even 4/4 correct gives a one-sided binomial p = 0.0625. The test cannot reach significance.
- **Diebold–Mariano test.** It is not computable at this n.
- **Calibration.** Coverage and PIT come out as counts of 4 to roughly 60 target-rows. The rows are heavily correlated, because they share one macro regime and one quarter.

The site has to say this plainly. Its persuasive weight will come from the Phase 3 backtest (labelled as such) and from Phase 5 pre-registration of the Q4 2026 prints.

## Why nothing is "verified"

- `digital-twin` has git (60 commits, 2026-10-06 → 2026-11-11) but **no remote**, so there are no GitHub push times. Local commit times are author-controlled. I cross-checked them against `.git/objects` birth times and the reflog, and they are consistent, but that remains local evidence.
- `sec-model-builder` is **not a git repo**. Its only evidence is file birth time and mtime, and anyone can set those with `touch`.
- **claude.ai artifacts.** The twin dashboards and preview Docs have server-side dates, but the dashboards' datasets have since been overwritten with post-print data. Their server version records all date from 2026-11-12 or later. The `updated.at` fields inside them were written by the pipeline, not attested by the server, so I treat them as unusable. One possible upgrade: if the claude.ai version history UI shows a pre-print version containing the Q3 numbers, a screenshot of it would be third-party evidence. Only you can check that.
- I found no public copies (Wayback, gist, github.io, Google Docs) of any forecast.

## Ledger: Sept-2026 quarter forecasts

Print time is the EDGAR `acceptanceDateTime` of the first 8-K Item 2.02 (BABA: results 6-K, accession 0001104659-26-130115). Lead time is measured from the earliest evidence to the print.

### Twin freezes (`digital-twin/data/forecasts`)

| Ticker | File | Structure | Evidence | Lead | Class |
|---|---|---|---|---|---|
| **META** | META_2026-10-14_frozen | preview (M002 unapproved; "starts disagree") | commit d1d0ac5 10-14 16:34Z | 171.5h | git only |
| **DASH** | DASH_2026-09-30_frozen (as of 10-12) | approved g-a2e1416a4e5d | commit f6485eb 10-13 20:10Z | 375.2h | git only |
| **DASH** | DASH_2026-10-20_frozen | approved g-e3b95737abb8 | commit 8007893 10-20 19:57Z | 207.4h | git only |
| ABNB | ABNB_2026-10-22_frozen | preview | commit dc8c8f5 | 338.7h | git only |
| ABNB | ABNB_2026-11-03_frozen | approved | commit 92e9041 | 49.6h | git only |
| BABA | BABA_2026-11-03_frozen | preview | commit ec1d089 | 365.7h | git only |
| BABA | BABA_2026-11-04_frozen | approved | commit af55478 | 365.5h | git only |
| **GOOGL** | GOOGL_2026-10-19_frozen | preview (G001–G003 "approved in session") | untracked; birth 10-19 18:52Z | 217.2h | file time only |
| APP | APP_2026-10-28_frozen | preview | untracked | 173.3h | file time only |
| CART | CART_2026-10-20_frozen | approved | untracked | 210.9h | file time only |
| EXPE | EXPE_2026-11-04_frozen | preview, run from 10-27 | untracked | **2.4h** | file time only |
| MSFT | 4 freezes, 10-19 (base, ms008, ms009, ms010) | preview | untracked | 215–218h | file time only |
| PINS | 3 freezes, 10-28 (base, PN006, final) | mixed | untracked | 24–26h | file time only |
| RBLX | RBLX_2026-10-27_frozen | preview | untracked | 46.6h | file time only |
| RDDT | RDDT_2026-10-28_frozen (+ r008run) | preview | untracked | 28.2h | file time only |
| UBER | 3 freezes (10-20, 10-20-u006, 11-03) | approved | untracked | 16–357h | file time only |

Every git-tracked freeze is byte-identical to its first commit (blob hash checked).
Not scorable: ANT (private, so no EDGAR actual), ADMKT (FY27 market aggregate), and all 23 Dec-2026-quarter freezes (not yet reported).

### sec-model-builder DRIVERS workbooks

Pre-print on file time only: ABNB, AMZN, APP, CART (×2), DASH, EXPE, GOOGL, META, MSFT, PINS, RBLX, RDDT, AAPL (Sep-26 quarter), BABA (`work/…pre_q2fy27`), MELI.
Post-print:
- `GOOGL backups/2026-10-29-googl-q3/…`: identical sha256 to the pre-print `output/GOOGL/GOOGL_model_forecast.xlsx`, so nothing is lost.
- `SHOP work/SHOP_model_forecast_pre_2026-11-03.xlsx`: mtime 11-03 14:04Z, 56 min **after** the 13:08Z 8-K. It is excluded even though its name says "pre". The older SHOP copies (10-19, 10-22) are pre-print but are earlier versions, not the final forecast.

Caveat: the workbooks have **no cached values**. Getting the numbers needs a recalc (LibreOffice headless) in Phase 2, and the recalc must not pull in any external link that has since been refreshed.

## Per-ticker artifact inventory

"Latest actual" is the last reported quarter in `sec-model-builder/output/<T>/<T>_model.xlsx`.

| T | Latest actual | DRIVERS (first fcst qtr) | Evidence survey | Twin (live graph / last freeze) | Dashboard | EvA workbook | Problems |
|---|---|---|---|---|---|---|---|
| **META** | Q3 26 | Q3 26E, **not rolled** | 10-12 | approved / 10-22 Q4 (preview graph) | data, **uncommitted** | Q3 26, **forecast side empty** | no frozen Q4 since print on approved graph |
| **GOOGL** | Q3 26 | rebuilt 10-29 → Q4 26E | 10-27, 10-29 | approved / 10-29 G006 Q4 | data only | none | Q3 twin freeze never committed |
| **DASH** | Q3 26 | Q3 26E, **not rolled** | 10-06, 10-12 | approved / 10-29 Q4 | `data/dashboard/`, **uncommitted** | none | – |
| AAPL | Sep-26 (FY Q4) | Q4 26E | 10-13 | approved / 11-03 Dec-Q (preview) | yes | none | |
| ABNB | Q3 26 | not rolled | 10-22, 11-03 | approved / 11-12 Q4 (untracked) | yes, uncommitted | none | |
| AMZN | Q3 26 | not rolled | 10-15, 10-27 | approved / 11-13 Q4 (preview) | yes | none | |
| ANT | Q3 26 (S-1A) | Q4 26E | 10-26, 11-02 | approved / 11-02 Q4 | yes | none | private: no EDGAR scoring |
| APP | Q3 26 | rolled copy only | brief 11-04 | approved / 11-05 Q4 | yes | Q3 26 | |
| BABA | Sep-26 | Q3 FY27E | 11-03, 11-10 | approved / 11-04 Sep-Q | yes | none | needs a Dec-Q freeze |
| BKNG | Q3 26 | **none** | none | none | none | none | historical only |
| CART | Q3 26 | not rolled | 10-19, 10-22 | approved / 11-06 Q4 | yes | none | |
| COST | Aug-26 (FY Q4) | Q1 FY27E | 10-21, 11-26 | none | none | none | |
| EXPE | Q3 26 | rolled copy only | 10-27 | **draft packets only** / 11-04 Q3 | yes | Q3 26 | |
| MELI | Q3 26 | not rolled | 10-21, 11-03 | none | none | none | |
| MSFT | Q1 FY27 | Q2 FY27E | 10-15, 10-27 | approved / 10-19 (Q1, **no Q2 freeze**) | yes | Q1 FY27 | |
| NFLX | Q3 26 | **none** | 10-21 | **draft** / 11-13 Q4 | yes, uncommitted | Q3 26, forecast side empty | |
| PINS | Q3 26 | not rolled | 10-19, 10-20 | approved / 11-13 Q4 | yes | none | |
| RBLX | Q3 26 | not rolled | 10-27 | **draft** / 11-13 Q4 | yes | none | |
| RDDT | Q3 26 | not rolled | 10-13, 10-15 | approved / 11-13 Q4 | yes | none | |
| SHOP | Q3 26 | Q4 26E | 10-19 → 10-22 | **draft** / 11-03 Q4 | yes | Q3 26, forecast side empty | |
| TOST | Q3 26 | Q4 26E | 11-04 | approved / 11-04 Q4 | yes | none | broken meta_forecast.json reference |
| TTD | Q3 26 | Q4 26E | 11-10 | **proposed** / 11-10 Q4 | yes | none | |
| U | Q3 26 | Q4 26E | 11-05 | approved / 11-05 Q4 (preview) | yes | none | |
| UBER | Q3 26 | **none** | 11-03 | approved / 11-13 Q4 | yes | none | |
| WMT | **Jul-26: stale** (Oct-26 quarter printed ~11-19) | Q3 FY27E | 10-13, 11-05 | none | none | none | model behind |

### Repo-wide breakage

1. **`digital-twin`.** It has 718 uncommitted or untracked paths, and the last commit was 11-11. All 11-12 and 11-13 Q4 freezes are untracked. `python -m twin` fails locally (`ModuleNotFoundError: duckdb`); the code runs only in the cloud via the `_xfer*` tarballs.
2. **`sec-model-builder`.**
   - `meta.json` sha256 no longer matches the workbooks for ABNB, AMZN, BKNG, CART, MELI, META, NFLX, PINS, RBLX, RDDT and UBER (rewritten 11-12/11-13), so the engine will treat them as hand-edited.
   - `config.yaml` coverage lists only META, so `watch` checks nothing else.
3. **Expectations-vs-actual.** The workbooks exist for only 6 names. For META, NFLX and SHOP the forecast side is empty because they were pointed at the historical model, not the forecast. No Q3 forecast has been scored in a workbook for 12 names that have one.
4. **Housekeeping.** The `_to_delete` and `_xfer*` folders hold forecast copies (GOOGL, TTD, U, ANT S-1A). I have kept them out of the ledger; they are duplicates or superseded versions.

## Print-time caveats to resolve in Phase 1

- The 8-K acceptance time can trail the press-release wire time by minutes, or by a night. Phase 1 will capture the Ex.99.1 wire time; the print is the earlier of the two. Only EXPE (2.4h lead) is close enough for this to matter.
- DASH and CART filed their 8-Ks at 11:21Z and 11:38Z on 10-29, with the Instacart deal announced the same morning. Both Q3 freezes are weeks earlier, so classification is unaffected.
- BABA posts to HKEXnews before EDGAR. The Sept-quarter 6-K was accepted 11-19 21:00Z, while the BABA freezes are 11-03/11-04, so this is unaffected.

## Decisions I need from you at this gate

1. **File-time-only forecasts** (GOOGL Q3 twin, all DRIVERS workbooks, 9 other twins).
   - My proposal: list them in the ledger under their own label, but leave them out of headline skill scores, hit rates and CIs.
   - Your categories have no slot for them, and calling them "git" would overstate the evidence.
2. **Which freeze counts** when several exist before one print (DASH ×2, ABNB ×2, BABA ×2, MSFT ×4, PINS ×3, UBER ×3).
   - My proposal: the **last** pre-print freeze is the official forecast, fixed by rule now, before any scoring.
   - All the others get scored in an appendix, so nothing is hidden.
3. **Twin freeze vs DRIVERS workbook.** When both exist, which one is "my forecast"? My proposal: score the twin as the primary track and the DRIVERS workbook as a second, separately labelled track.
4. **Get Q4 2026 on the verified track now.** This is the biggest lever available. About 18 Dec-quarter freezes already exist, and none of them is committed. Committing them and pushing to a (private) GitHub repo would make the Q4 record **PRE-PRINT (verified)** before the late-January prints. So would an OpenTimestamps proof of their sha256s, with no repo push needed. The OpenTimestamps proof only publishes hashes, never content. This is a step out to external services, so I'll only do it on your go-ahead.
