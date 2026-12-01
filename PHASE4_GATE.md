# Phase 4 gate: the site

As of 2026-11-30. Built with Observable Framework 1.13 (static output, `site/dist/`). Nothing is pushed or published.

**One command:** `uv run python -m fsite.site`. It generates the pages, builds the site and runs the provenance gate. Add `--serve` to preview locally.

## Pages

| Page | What it shows |
|---|---|
| **Landing** (`/`) | Your intro (placeholder). Three cards: the live headline record, the backtest, and the pre-registered forecasts. A short "what the record does and does not show" list, which leads with "edge over consensus is not established". Flagship cards with stance placeholders. |
| **Track record** | **Headline** (git evidence): every forecast, with error against each baseline, band hit, PIT, lead time and git commit. Head-to-head tables by family. **Appendix A** (file-time evidence) and **Appendix B** (every freeze, in a collapsible section). A PIT chart. Shapley attribution. |
| **Backtests** | Protocol, with v3 results by family and by company. PIT histogram. Every quarter with a public consensus capture, each linked to its archived page. META Q4 25 marked not runnable. Version history v1 → v2 → v3, with the R9 selection-effect disclosure and v2 and v3 side by side. Hindsight register counts and a download. |
| **META / GOOGL / DASH** | Your stance and thesis (placeholders). The pre-registered Q4 26 forecast, with its manifest hash. The live Q3 26 forecast and its evidence class. One fan chart per metric: 8 backtest quarters plus the pre-registered quarter. Summary by metric (won–lost against consensus, guidance and ETS; band hits). Full table of quarters. List of misses. Shapley attribution chart. v2 vs v3 by metric. |
| **Coverage** | One card for each other covered name, 18 in all: last official scored result, pre-registered Q4 revenue band and a stance placeholder. ANT and ADMKT show no numbers, because there is no SEC filing to score them against. BABA is excluded. |
| **Methodology** | Evidence classes, what is scored, exclusions with dates (R5–R7), pre-registration, leakage controls, hindsight, data policy, number provenance. Downloads for the decision log, the manifest and the OTS proof. |

Footer on every page: "Personal research, not investment advice."

The style is light and dense, with tabular numerals throughout. On a phone, tables scroll sideways with the first column fixed. I checked this at 375 px: the page itself never scrolls sideways.

## How "every number traces to a file" is enforced

- **One source for every number.** Every number on a page is written by a registry (`fsite/site/prov.py`). For each one it records:
  - the committed file it came from, with its SHA-256;
  - a locator for the value: a table cell, a JSON path, an aggregate over rows, a named row formula, or fixed text in `DECISIONS.md`;
  - the format applied.
- **The build gate re-reads everything** (`fsite/site/check.py`). For every built page it:
  - re-reads all 2,393 numbers from their files, re-formats them and compares them with the page text;
  - fails on any digit not inside a traced span. The only exceptions are labels: p10/p50/p90, R1–R9, v1–v3, SEC form names;
  - fails if a source file changed after the pages were generated;
  - regenerates each chart's data file and fails if it differs, or if the hashes of its inputs changed;
  - fails if any page shows a consensus *level*, or shows a per-row error against **vendor** consensus.
- **Mutation test.** I typed "22%" into a built page and changed one traced number to 1,234. The gate failed on both. `tests/test_site.py` covers the same cases without node.
- **Your own text is checked too.** A bare number in `site/content/` fails the build. When you want a figure in a thesis, it gets added to the generator so it can be traced.
- **CI** (`.github/workflows/build.yml`) runs pytest, then the full site build and gate. A Pages deploy job exists but stays off until the repository variable `DEPLOY_PAGES` is `true`.
- **Tests:** all 20 pass (13 earlier plus 7 for the site).

## Pre-registered forecasts are now in this repo

- The twin-track Q4 2026 frozen files from the R4 manifest are in `prereg/frozen/`: 28 files, BABA excluded.
- They are byte-identical to the originals, and a test checks each file's SHA-256 against the manifest. This lets CI build the site without the digital-twin repo.
- I read the twin files and did not modify the twin repo.

## Decisions for you

1. **Consensus display.** I show *my error and consensus error* and link to the archived Yahoo page. I do not reproduce the consensus figure itself. This is the conservative reading of the "no vendor data" rule for public aggregator pages. Is that the line you want?
2. **The site makes the Q4 forecasts public** (p10/p50/p90 for the flagships, the revenue band for coverage names) once it goes live. They are already hashed and timestamped, so publishing them strengthens the record. Confirm you want them on the site before the prints.
3. **Your text.** `site/content/` holds the intro, three theses and a `stances.csv`. Until you write them, the site shows "[to be written by Thomas]" and "Not yet written". The generator never writes a stance.
4. **Publishing.** GitHub push and Pages deploy are both still unapproved. Nothing has been pushed.
5. **Carried over:** the OTS upgrade (`uv run ots upgrade prereg/manifests/2026-11-30_q4-2026.json.ots`), the twin store `known_at` bug, and committing the GOOGL 1% floor in the twin config.

## Limitations

- Chart tooltips format numbers in the browser from the chart data files. Those files are traced by regeneration and input hashes, not one span per number.
- `provenance.json` is about 840 kB. It is a download, not loaded with the page.
- A plain local static server needs the `.html` suffix in links (`/meta.html`). GitHub Pages and `observable preview` serve the clean URLs.
