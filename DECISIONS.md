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
