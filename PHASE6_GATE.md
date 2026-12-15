# Phase 6 gate: tooling showcase (draft for review, 15 Dec 2026)

The site now leads with what the research stack does; the forecast record is kept as an appendix.

## What changed
- **Home**: what the stack is for, the six-step workflow (filings → model factory → evidence survey → twin → dashboard → recommendation), coverage counts, the three featured views, name and email.
- **How the stack works** (`/stack`): model factory, evidence survey, KPI decomposition, simulation, rigor, refresh loop; each links to a live twin tab or workbook.
- **Coverage** (`/coverage`): 26 names in four groups, each with a workbook download, a hosted twin and the twin's tabs.
- **Featured views** (`/meta`, `/googl`, `/dash`): Thomas's view, then 3–4 pillars, each with a quantified claim, figures tagged by basis (Disclosed, Twin, Model, Draft assumption, Calculated), the draft assumption, a signpost and a deep link into the twin.
- **Appendix** (`/record`, `/track-record`, `/backtests`, `/preregistered`, `/record-coverage`, `/record-meta|googl|dash`, `/methodology`): unchanged content. The strict gate (every digit traced, fails the build) now applies here only.

## How it is built
- `python -m fsite.publish` reads the twin and model repos (read only) and writes `published/`:
  - twin snapshots, with Street consensus fields and sell-side rating and price-target rows removed;
  - clean workbooks (MODEL, DRIVERS, SCENARIOS, FORECAST PLAN, GUIDANCE, SOURCES), with EVIDENCE and REVIEW dropped and text cells quoting consensus or brokers blanked;
  - `theses.json`;
  - `manifest.json` with each source's SHA-256 and what was removed.
- `python -m fsite.site` builds the site from committed files only. The twins run on a small site-owned runtime (`site/twins_rt/`), with d3 pinned in `package-lock.json`.
- Checks: build gate 15 pages, 2,569 appendix numbers re-derived, 0 failures. pytest 26 passed; new tests cover thesis wording and assumptions, and the absence of Street fields in hosted twins. The 18 hosted twins load with no console errors.

## Needs Thomas
1. **Twin snapshots are stale.** The live dashboards on claude.ai are newer than the local repo; GOOGL's live twin has projections, multiple and what-if tabs that the local copy lacks. The hosted copies are dated on each page. A fresh export (for example a sync bundle of `data/dashboard_*` from the cloud session) drops straight into `fsite/publish.py`.
2. **Not hosted yet:** APP, BKNG, COST, MELI, RBLX, SHOP, TOST and WMT. Their twins exist on claude.ai, but no local page is available. NFLX, UBER and BKNG have no forecast workbook.
3. **Draft assumptions** are in `site/content/theses.json`; edit them and rebuild. The thesis views are your wording, lightly edited (for example "ROO" is now "Deliveroo").
4. **Model values were rebuilt by hand**: GOOGL FY27 Cloud and the DASH 2027 path. The workbooks hold no cached values; installing LibreOffice would let the build recalculate them.
5. Deploying is still off (`DEPLOY_PAGES`), and nothing has been pushed.
