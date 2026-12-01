# Scoring rules (fixed before any scoring)

Approved by Thomas on 2026-11-30, at the Phase 0 gate, before any Q3 2026 forecast was scored by this project.
Each rule is binding on every phase. A change needs a new dated entry here; earlier entries are never edited.

## R1. Evidence classes
| Class | Requirement | Headline scores? |
|---|---|---|
| PRE-PRINT (verified) | third-party timestamp before the print: GitHub push, OpenTimestamps proof, Wayback capture or other public copy | yes |
| PRE-PRINT (git only) | local git commit of the byte-identical file before the print | yes, labelled "git only" |
| PRE-PRINT (file time only) | filesystem birth/mtime or self-written `frozen_at` only | **no**: listed in the ledger, scored in an appendix only |
| POST-PRINT | earliest evidence at or after the print | no, never scored |

The print time is the earlier of the 8-K/6-K EDGAR acceptance time and the press-release wire time.
A forecast never moves to a stronger class once it is in the ledger.

## R2. One official forecast per company-quarter
The official forecast is the **last** freeze in the strongest available class that predates the print.
Every other pre-print freeze is still scored, in an appendix, and is never dropped.

## R3. Two tracks
- **Primary:** the digital-twin frozen forecasts (`digital-twin/data/forecasts/*_frozen.json`).
- **Secondary:** the sec-model-builder DRIVERS workbooks, scored and labelled separately.

The two tracks are never mixed or swapped per quarter to pick the better result.

## R4. Get Q4 2026 on the verified track
Commit every frozen forecast for a quarter not yet reported. Hash them into a manifest. Request an OpenTimestamps proof of the manifest (only hashes leave the machine).
Pushing to GitHub is a separate decision and has not been approved yet.

## R5. What is scored, and how (fixed 2026-11-30, before any actual was computed by this project)
**Metrics.**
- Every company: total revenue, plus GAAP diluted EPS where the frozen forecast has a GAAP EPS target.
- Flagship decisive KPIs:
  - META: advertising revenue and DAP.
  - GOOGL: Search & other revenue, Google Cloud revenue and capex.
  - DASH: Total Orders, Marketplace GOV and Adjusted EBITDA.
- Non-GAAP EPS targets (eps_ng, eps_adj, epads) are not scored for any company until an Ex-99.1 extractor exists for all of them. The rule applies to every name alike.
- Twin-internal latent targets (META cpm.total, ad_load) have no disclosed actual and are never scored.

**Actuals.** As first reported, from primary sources only:
- XBRL from the 10-Q/10-K;
- Ex-99.1 text for KPIs;
- the results 6-K for BABA.
Actuals never come from the Excel models.

**Baselines.**
- **Consensus:** the Wayback capture before the print (primary source fixed in Phase 1). A vendor slot takes Thomas's BBG/FactSet figures, which replace Wayback as primary for every quarter where they exist. Both are stored, and vendor values are never displayed.
- **Guidance midpoint:** where the company guides the metric.
- **Seasonal naive:** the same quarter a year earlier, as first reported.
- **ETS:** statsforecast AutoETS, season length 4, fit only on actuals filed before the forecast's freeze time. At least 8 points are required; with fewer it is recorded as insufficient.

**Distributions.**
- Frozen forecasts carry p10/p50/p90 only.
- Pinball loss is computed at those three quantiles, and 80% coverage directly from p10–p90.
- CRPS, 50% coverage and PIT come from a two-piece normal fitted to (p10, p50, p90). This approximation is stated wherever those numbers are shown.

**Direction.**
- A hit means sign(mine − consensus) equals sign(actual − consensus); ties count as misses.
- The binomial test is one-sided against p = 0.5.
- The Diebold–Mariano test (HLN-corrected) runs only when n ≥ 10. Otherwise the output says "n too small".

**Market linkage.**
- The earnings-day excess return is the stock minus SPY, measured close-to-close over the first session after the print time.
- The sign of my revenue variant vs consensus is compared with the sign of that return.

**Error attribution.**
- Shapley decomposition of every flagship revenue forecast's error (not only the misses) over its identity drivers:
  - DASH: orders × GOV/order × net revenue margin;
  - META: DAP × ad revenue per DAP + other revenue;
  - GOOGL: Search + YouTube + Cloud + rest.
- Misses (actual outside p10–p90) are flagged, not selected.

## R6. BABA excluded from scoring (2026-11-30, at Thomas's direction, before any actual was computed)
- BABA is out of every Phase 2/3 scoring table, headline and appendix alike. Its ledger rows stay in `phase0/` for the record.
- The headline live record is therefore META, DASH and ABNB (Sept-2026 quarter, git evidence).
- The exclusion and its date are disclosed on the methodology page. A reader can then see it was made before results were known.

## R7. GAAP EPS is not compared with public EPS consensus (2026-11-30, after a first scoring run)
**Why.** Yahoo and WSJ EPS consensus is mostly *adjusted* EPS, while R5 scores GAAP diluted EPS. Example: PINS Q3 26 consensus is 0.49 against a GAAP actual of 0.04. That mismatch makes the comparison meaningless.

**Rule.** EPS consensus is used only from the vendor slot (BBG/FactSet), and only when its `basis` column says GAAP. Until then, EPS gets no consensus baseline, no consensus skill score and no direction test. Seasonal-naive and ETS still apply.

**Disclosure.** This rule was adopted after the first scoring run. It removes one direction *hit* from the headline record (ABNB EPS) and one from the appendix (PINS EPS), so it does not flatter the record.

## R8. Flagship walk-forward backtest protocol (fixed 2026-11-30, before any backtest run)
**Scope.** META, GOOGL and DASH, the last 8 reported quarters (Q4 24 → Q3 26). Each point is labelled BACKTEST and never mixed with the live record.

**As-of date.** As-of = the print date (US/Eastern) − 7 days. This is the same date as the ALFRED vintages and close to the live freezes' typical lead.

**Model.** The current approved twin graph (`g-7d71da5b6bc7`), using the twin's own estimator unmodified: SVI, 15,000 steps, 2 restarts, 1,000 posterior samples, fixed seed. All outputs depend on it.
- **Hindsight caveat:** the structure and the ontology priors were designed in Oct–Nov 2026, so this tests the estimator plus point-in-time data, not whether the model could have been built in 2024.
- A hindsight register lists the ontology objects that cite facts dated after each as-of date.

**Point-in-time guard.** The store's `known_at` is not trusted for reported or derived company data.
- A reported or derived row counts as known only once EDGAR shows its quarter had printed: effective known_at = max(stored known_at, print_utc for that quarter).
- Rows that fail this are removed before the estimator sees them, and are counted.
- The trigger was 37 DASH rows (plus a few for AAPL, RDDT, PINS, NFLX and ADMKT) stamped with the previous quarter's release date. These were written to the store on 2026-11-06, after the live DASH freeze, so the live record is unaffected.

**Leakage tests** fail the run if any consumed input is dated after the as-of date:
- every consumed row's effective known_at ≤ as-of;
- macro rows must equal the ALFRED vintage as of that date where one exists;
- consensus snapshots and guidance must be dated before the as-of date.

**Scoring.** With the Phase 2 engine, using posterior samples for CRPS and PIT (exact, not the two-piece approximation).

### R8a. Amendment after the first backtest run (2026-11-30)
**What happened.** The leakage test failed on the first run. The DASH Q4 24 point read January 2025 WTI at its full-month average. On its as-of date only part of the month had been published (the store uses estimated publication lags for macro CSV drops).

**The fix.** The guard now rebuilds every macro row from the ALFRED vintage as of the backtest date, using the mean of the observations published by then. Months not yet published are dropped.

**Scope.**
- All 24 points were re-run under the amended guard. The first-run outputs are kept in `data/backtests/_superseded_v1/` and are not scored.
- Two further guard rules were added before the first run completed:
  - release-disclosed sources (META legal charges) get the print-time clamp even when tagged "soft";
  - for not-yet-released quarters, the ontology's stated assumption is used: zero legal charges, per META `ai_spend.yaml`.

## R9. Backtest harness bug: observation-noise floor omitted (found 2026-11-30, after the Phase 3 v2 results were seen)
**What was wrong.** The twin's own estimate command (`twin/__main__.py cmd_estimate`) and its own backtests apply `apply_obs_floor(spec, obs_sd_floor[entity])` from `config.yaml` before fitting: GOOGL 1%, META 1%, DASH 0.5%. `fsite/backtest.py` called `compile_spec` and `run` directly and skipped that step, so the v1 and v2 backtests ran a different likelihood from the live twin. Without the floor, reported figures carry rounding-level sd (~1e-5 of the level) and soft identities carry sd of a few $mm. The fit is a needle-thin ridge that SVI does not settle on: GOOGL and META restart losses were in the millions and differed by up to 1.2m between restarts, and GOOGL segment forecasts swung by $20bn a quarter. R8 promised "the twin's own estimator unmodified", so v1 and v2 breached the protocol.

**How it was found, disclosed because it matters.** The bug was found only because the v2 GOOGL segment results were bad and you asked for the GOOGL model to be fixed. Bugs found by looking at bad results are a selection effect: a bug that had flattered the results might not have been looked for. To limit this:
- **No model change.** The twin's graph, priors, the R8 fit settings (SVI, 15,000 steps, 2 restarts, seed 0) and the R8a guard are unchanged. Only the missing step is added, with the floor values the twin's config already holds.
- **All three flagships are re-run**, not only GOOGL. The fix applies to every point, whichever way it moves the results.
- **v2 is kept and published next to v3**: outputs in `data/backtests/_superseded_v2/`, scores in `data/scores/_superseded_v2/`. The site shows both and says why v3 replaced v2.
- **GOOGL's 1% floor** sits in the twin's *uncommitted* working `config.yaml`, labelled "G001: same floor as META until the fit is tested". META's (committed 2026-10-14) and DASH's (2026-10-15) predate the live freezes. Whether GOOGL's was in place for the live 10-19 freeze can't be shown from git.

## R10. Pre-registration and post-print scoring commands (fixed 2026-11-30, before either command was written)
**Pre-registration** (`python -m fsite.prereg`). For every digital-twin frozen forecast whose quarter has not printed and which is in no earlier manifest:
1. **Freeze:** copy the file byte-identical into `prereg/frozen/`. The twin repo is only read.
2. **Manifest:** write a new manifest of the new files' SHA-256 hashes. It records the previous manifest's hash, so the manifests form a chain. DRIVERS workbooks whose hash changed since the last manifest are included, as hashes only.
3. **Commit:** commit the copies and the manifest to this repository. This alone gives git-only evidence.
4. **OpenTimestamps:** stamp the manifest. Only its hash leaves the machine.
5. **Wayback:** request a Save Page Now capture of each new company's public consensus pages, so a pre-print consensus capture exists. Results go to `prereg/spn_log.csv`.
6. **Publish:** push to the git remote only with `--publish` **and** a recorded approval. Off until Thomas approves pushing.
7. **Ledger:** add a row per file to `prereg/registrations.csv`: file, hash, manifest, commit, OTS status and Wayback capture.

**Evidence classes, as R1 applies them to registered files.**
- **Verified:** the manifest's OTS proof carries a Bitcoin attestation that is checked by recomputing the commitment and comparing it with the block's merkle root, as served by two independent block explorers that must agree.
  - The evidence time is the block header time **plus 2 hours**. Header times can lag the true time, and the buffer can only make a forecast look later.
  - Calendar "pending" attestations are not evidence.
- **Git only:** the earliest commit, in the twin repo or in this one, of the byte-identical file.
- **File time only:** neither of the above.

A forecast takes the strongest class whose evidence time is before the print. The print time comes from `earnings_events` (R1: the earlier of 8-K acceptance and the release dateline).

**A class is assigned once.** It is assigned the first time a post-print run finds the print, and it is never changed afterwards. Ledger rows that already have a class are never rewritten, and a test enforces this. An OTS upgrade obtained after the print still counts, because the attestation proves a time before the print; the class is still fixed at that first assignment.

**Post-print scoring** (`python -m fsite.postprint`). In order:
1. Refresh EDGAR submissions for the companies with registered, unscored forecasts.
2. Rebuild earnings events and actuals (first reported, R5).
3. Refresh consensus captures for those companies.
4. Upgrade and verify the OTS proofs.
5. Classify the newly printed forecasts and append them to the ledger.
6. Rebuild the universe and scores, run the tests and rebuild the site.
7. Commit.

Scoring rules R2 and R5–R7 apply unchanged. A forecast whose actual is not yet filed stays NO_ACTUAL and is scored on a later run.
