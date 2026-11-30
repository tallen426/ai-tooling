# Phase 1 progress (2026-11-30)

## Done

- **Provenance store** (`fsite/provenance.py`).
  - Every download goes through `fetch()`, which saves the raw bytes and appends a row to `data/manifest.jsonl` (URL, retrieval UTC, as-of, sha256, path). The manifest has 1,142 rows so far.
  - The CI test `tests/test_provenance.py` fails if any raw file has no manifest row, or if its bytes no longer match the recorded hash.
  - Raw files (1.1 GB) are git-ignored. The manifest is committed, so a rebuild re-fetches and checks the hashes.
- **EDGAR loader** (`fsite/edgar.py`) covers:
  - submissions with `acceptanceDateTime`
  - XBRL company facts
  - per-filing XBRL instances, parsed with their dimensions, because company facts drops dimensional facts
  - 25 tickers in coverage
- **Tie-out** (`fsite/tieout.py`, `fsite/tieout_report.py`).
  - Checks every MODEL hardcode → SOURCES row → the XBRL fact in the claimed accession, as originally reported, within half the reported unit.
  - Output: `data/tieout/SUMMARY.md` and `data/tieout/MISMATCHES.csv`.
- **Pinned environment:** `uv.lock` (Python 3.12).

## Tie-out result

85,647 model cells were examined across 25 models.

| Bucket | Cells | Meaning |
|---|---|---|
| XBRL-tested | 44,836 | |
| ↳ pass | 44,225 (98.64%) | exact match, incl. 770 matched with an extra consolidation axis and 11 derived periods |
| ↳ **findings** | **611** | see below |
| Text-sourced from non-XBRL filings (S-1, BABA 6-K) | 2,275 | `SOURCES` labels them with an XBRL concept, but the cited filing has no XBRL financials, so they can't be tested against EDGAR XBRL. BABA 935, UBER 287, ANT 226, U 147, RDDT 141, CART 163, DASH 135, RBLX 124, PINS 117 |
| KPI / press-release / filing-text figures | 16,988 | not XBRL; to be checked against Ex-99.1 text in the guidance step |
| Guidance | 1,620 | not historical figures |
| Assumption inputs | 354 | e.g. the 21% NOPAT tax-rate row; not historical figures |

### The 611 findings

1. **Wrong value (4, all EXPE).**
   - Trivago revenue FY16–18 (C21:E21): the model has $835.8m / $1,166.2m / $1,084m; XBRL has $538.5m / $752.4m / $691m. The model figure looks like it includes intersegment revenue.
   - Core OTC goodwill impairment FY18 (E733): model 0; XBRL $86m.
2. **Probable wrong row (21, TOST "Cost of revenue", row 126).** The figure equals the *technology services* component, e.g. Q3 21 $327.2m, while total cost of revenue in the same filing is $403.1m.
3. **Value right, filed under another tag or member (86).**
   - Mostly equity and preferred-stock lines and per-class EPS (CART 17, EXPE 12, RDDT 11, TOST 14, GOOGL 5); these are benign.
   - **META restricted cash (13):** the value equals only the Other-assets portion. Worth a look.
   - Also: META restructuring (3), MSFT deferred taxes (2), MELI intangibles (4).
4. **Provenance metadata wrong, model value right (487).** `SOURCES` records scale = 1 for figures filed in thousands or as raw share counts: U 137, RBLX 116, PINS 110, RDDT 104, ANT 6, UBER 6, CART 4, DASH 4. No number on the site depends on these until they're fixed in sec-model-builder.
5. **Split-adjusted, breaking "as originally reported" (12, SHOP EPS FY19–21).** The model holds post-10:1-split figures.
6. **Unsourced hardcode (1).** WMT U1123, dividends per share Q4 24 = 0.

I have not edited sec-model-builder. Fixing items 1, 2 and 4 belongs there.

## Not done yet (rest of Phase 1)

- Earnings-release Ex.99.1 wire times, and verbatim management guidance from press releases and transcripts
- Wayback consensus snapshots captured before each print (marked missing where none exists)
- ALFRED macro vintages for every twin macro driver
- Daily prices for the earnings-day reaction window
- Flagship external drivers:
  - META: ad-price and usage proxies
  - GOOGL: paid clicks, CPC, TAC, Cloud backlog vs capex
  - DASH: app and search-interest proxies, plus BLS food-away-from-home CPI
- OpenTimestamps upgrade of the Q4 manifest once Bitcoin confirms (`uv run ots upgrade prereg/manifests/*.ots`)
