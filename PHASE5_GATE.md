# Phase 5 gate: pre-registration and post-print scoring

As of 2026-11-30. The rules (R10 in `DECISIONS.md`) were committed in `7e71b31`, before either command was written. Nothing has been pushed.

## The two commands

```bash
uv run python -m fsite.prereg --dry-run    # what would be registered; changes nothing, no network
uv run python -m fsite.prereg              # register new freezes
uv run python -m fsite.postprint           # after prints: refresh, classify, score, test, rebuild site, commit
```

**`fsite.prereg`** runs once for each twin frozen forecast that isn't in any manifest yet and whose quarter hasn't printed:
1. **Copy** the file byte for byte into `prereg/frozen/`. The twin repo is only read. An existing copy is never overwritten.
2. **Manifest:** write a new manifest of the files' hashes. Each manifest records the previous one's hash, so they form a chain. DRIVERS workbooks whose hash changed are included as hashes only.
3. **Commit** the copies and the manifest. That commit alone is git-only evidence.
4. **OpenTimestamps** stamp of the manifest. Only its hash leaves the machine.
5. **Wayback:** request a Save Page Now capture of each company's public Yahoo and WSJ estimate pages, so a consensus capture from before the print exists. Logged in `prereg/spn_log.csv`.
6. **Ledger:** one row per file in `prereg/registrations.csv`.
7. **Publish:** `--publish` pushes only if the file `prereg/PUBLISH_APPROVED` exists. It doesn't, so nothing will be pushed until you approve.

Forecasts for quarters that have already printed are refused and listed, because they could only ever count as post-print. Commits reuse the author of the repo's latest commit, so no address is written into the code.

**`fsite.postprint`** runs these steps in order:
1. Refresh EDGAR for every company with an unclassified forecast.
2. Rebuild earnings events and actuals (as first reported).
3. Re-fetch consensus captures for those companies.
4. Upgrade and verify every manifest's OTS proof.
5. Classify the forecasts whose quarter has now printed, and append them to the ledger.
6. Rebuild the universe and scores, run the tests and rebuild the site.
7. Commit.

It stops without committing if the tests or the site's provenance check fail. `--offline` skips the network steps; `--no-commit` skips the commit.

## Verified evidence now exists

- **The Q4 2026 manifest's OpenTimestamps proof is complete:** Bitcoin block 978,216, block time 2026-11-30 17:26 UTC.
- **I verify it without a Bitcoin node** (`fsite/otsproof.py`). The script recomputes the commitment for the manifest's hash and compares it with that block's merkle root, as served by blockstream.info and mempool.space. The two explorers must agree.
- **Evidence time is the block time plus 2 hours: 2026-11-30 19:26 UTC.** The buffer can only make a forecast look later.
- **What this means for the record:** every Q4 forecast in that manifest predates its print by about two months, so when the prints arrive they will score as **PRE-PRINT (verified)**, the strongest class (R1). The live headline record has had only git-level evidence until now.
- **Calendar "pending" attestations don't count.** A proof for another file is rejected as a mismatch; this is tested.

## Classification rules as implemented

- **The strongest evidence that predates the print wins.** The order is verified (OTS), then git (the earliest commit of the byte-identical file in either repo), then file time, then post-print.
- **The print time comes from `earnings_events`.** It is the earlier of 8-K acceptance and the release dateline (R1).
- **A class is assigned once and is final.** `ledger.save` refuses any write that would change or remove a row that already has a class; this is tested.
- **The universe reads `prereg/frozen/` copies when they exist** and checks each against the ledger hash. Scoring and the site therefore run in CI without the twin repo.

## Tests and runs

- **First live `postprint` run** (`e6d5bad`):
  - The Q4 proof verified.
  - Nothing new had printed, so nothing was classified.
  - Actuals were extended to the 7 companies with pending forecasts (AAPL, AMZN, NFLX, SHOP, TOST, TTD, U). I checked that the existing 765 actuals rows are unchanged.
  - Existing ledger rows are identical apart from 3 new, empty evidence columns.
  - Scores were unchanged.
- **Replay with a fake print** (a throwaway copy of the repo, since deleted): META Q4 26 "printed" on 2027-01-28 with made-up actuals.
  - `postprint --offline` classified the forecast as **PRE-PRINT (verified)**, 1,418 hours before the print.
  - It scored all three metrics in the headline set. All 25 tests passed, and the provenance check re-derived 2,492 numbers with 0 failures.
  - A second run classified nothing new.
- **The replay exposed a site bug, now fixed:** a printed quarter was still shown as "pre-registered, next print". Tearsheets and coverage cards now show only unprinted quarters as pending, list each scored quarter separately, and read the whole manifest chain.
- **Dry run of `prereg` now:** one unregistered freeze, `ANT_2026-10-26_frozen.json` for Q3 26. ANT is private with no SEC filing, so registering it changes nothing scoreable. I have not run a live `prereg`.
- **Tests:** all 25 pass (20 earlier plus 5 for Phase 5).

## Decisions for you

1. **Run `fsite.prereg` for real?** It would register the ANT file, stamp a new manifest and request Wayback captures of the ANT pages. Since ANT has no filings, the real first use is your next freeze. On every run it contacts the OTS calendars (hashes only) and archive.org (public URLs only).
2. **Wayback captures of the Q4 consensus pages for the names already registered** (the open item from Phase 1). `prereg` only captures pages for newly registered companies. I can run a one-off capture for the Q4 names now, so a consensus baseline exists before January's prints.
3. **Publishing:** pushing to GitHub and turning on the Pages deploy are both still unapproved. Creating `prereg/PUBLISH_APPROVED` and setting `DEPLOY_PAGES=true` are your switches.
4. **Carried over:** the twin store `known_at` bug, committing the GOOGL 1% floor in the twin config, the vendor consensus file and its license, LibreOffice for the DRIVERS track, and the sec-model-builder fixes.
