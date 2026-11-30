"""Phase 0 forecast ledger: every frozen twin forecast for a quarter that has since been reported,
with the earliest evidence that it existed and the EDGAR acceptance time of the filing that reported it.

Read-only against ~/Claude/digital-twin. Output: phase0/ledger.csv

Classes (never upgraded to flatter the record):
  PRE-PRINT (verified)      third-party timestamp before the print (GitHub push, public copy, OTS). None exist yet.
  PRE-PRINT (git only)      local git commit containing this exact file content before the print.
  PRE-PRINT (file-time only) no commit; only filesystem birth/mtime and the self-written frozen_at.
                            Both are trivially editable, so this is weaker than git. Proposed: not scored.
  POST-PRINT                earliest evidence is at or after the print. Excluded from scoring.
"""
import csv, glob, hashlib, json, os, subprocess
from datetime import datetime, timezone
from pathlib import Path

TWIN = Path.home() / "Claude/digital-twin"
HERE = Path(__file__).parent
SUBS = HERE / "edgar_submissions"

# Filing that first reported the Sept-2026 quarter (earliest 8-K Item 2.02 / BABA results 6-K).
# Filled from the EDGAR submissions JSON below; BABA identified by reading the 6-K exhibit heading.
BABA_RESULTS_ACCESSION = "0001104659-26-130115"


def iso(ts):
    return datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def print_filing(ticker, quarter_end):
    f = SUBS / f"sub_{ticker}.json"
    if not f.exists():
        return None
    r = json.load(open(f))["filings"]["recent"]
    rows = list(zip(r["form"], r["filingDate"], r["acceptanceDateTime"], r["accessionNumber"], r["items"], r["primaryDocument"]))
    cik = int(json.load(open(f))["cik"])
    if ticker == "BABA":
        hit = [x for x in rows if x[3] == BABA_RESULTS_ACCESSION]
    else:
        # earliest 2.02 8-K filed after quarter end
        hit = sorted([x for x in rows if x[0] == "8-K" and "2.02" in x[4] and x[1] > quarter_end], key=lambda x: x[2])[:1]
    if not hit:
        return None
    form, fdate, acc, an, items, doc = hit[0]
    url = f"https://www.sec.gov/Archives/edgar/data/{cik}/{an.replace('-', '')}/{doc}"
    return {"form": form, "accession": an, "accepted_utc": acc.replace(".000Z", "Z"), "url": url}


def git(*args):
    return subprocess.run(["git", "-C", str(TWIN), *args], capture_output=True, text=True).stdout.strip()


def git_evidence(rel):
    out = git("log", "--diff-filter=A", "--format=%H|%cI", "--", rel).splitlines()
    if not out:
        return None
    h, t = out[-1].split("|")
    blob_then = git("rev-parse", f"{h}:{rel}")
    blob_now = git("hash-object", rel)
    t_utc = datetime.fromisoformat(t).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {"commit": h[:12], "commit_utc": t_utc, "content_unchanged": blob_then == blob_now}


def main():
    rows = []
    for p in sorted(glob.glob(str(TWIN / "data/forecasts/*.json"))):
        name = os.path.basename(p)
        rel = f"data/forecasts/{name}"
        try:
            d = json.load(open(p))
        except Exception:
            continue
        if not isinstance(d, dict) or "targets" not in d or "quarter" not in d:
            continue  # scores, scenario sims, structural particle files: not quarter forecasts
        ent, q = d["entity"], d["quarter"]
        st = os.stat(p)
        pf = print_filing(ent, q)
        g = git_evidence(rel)
        birth = iso(st.st_birthtime)
        row = {
            "file": rel, "entity": ent, "quarter": q, "run_id": d.get("run_id"),
            "structure": d.get("note", ""), "frozen_at_self": d.get("frozen_at"),
            "targets": ";".join(d["targets"].keys()),
            "has_eps": any(k.startswith("eps") or k == "epads" for k in d["targets"]),
            "sha256": hashlib.sha256(open(p, "rb").read()).hexdigest(),
            "fs_birth_utc": birth, "fs_mtime_utc": iso(st.st_mtime),
            "git_commit": g["commit"] if g else "", "git_commit_utc": g["commit_utc"] if g else "",
            "git_content_unchanged": g["content_unchanged"] if g else "",
            "github_push_utc": "", "published_copy": "",
            "print_form": pf["form"] if pf else "", "print_accession": pf["accession"] if pf else "",
            "print_accepted_utc": pf["accepted_utc"] if pf else "", "print_url": pf["url"] if pf else "",
        }
        if not pf:
            row["class"] = "NOT REPORTED / NO SEC FILER"
        else:
            pt = pf["accepted_utc"]
            if g and g["commit_utc"] < pt and g["content_unchanged"]:
                cls, ev = "PRE-PRINT (git only)", g["commit_utc"]
            elif g and g["commit_utc"] >= pt:
                cls, ev = "POST-PRINT", g["commit_utc"]
            elif birth < pt:
                cls, ev = "PRE-PRINT (file-time only)", birth
            else:
                cls, ev = "POST-PRINT", birth
            row["class"] = cls
            lead = (datetime.fromisoformat(pt.replace("Z", "+00:00")) - datetime.fromisoformat(ev.replace("Z", "+00:00"))).total_seconds() / 3600
            row["lead_hours"] = round(lead, 1)
        rows.append(row)

    # Only quarters already reported are ledger rows; others are listed as pending.
    cols = list(rows[0].keys()) + ["lead_hours"]
    cols = list(dict.fromkeys(cols))
    with open(HERE / "ledger_all_freezes.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        if r.get("print_accepted_utc") and r["quarter"] == "2026-09-30":
            print(f"{r['entity']:6} {os.path.basename(r['file']):42} {r['class']:28} lead={r.get('lead_hours')}h eps={r['has_eps']}")


if __name__ == "__main__":
    main()
