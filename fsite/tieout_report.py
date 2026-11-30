"""Summarise data/tieout/*.csv into data/tieout/SUMMARY.md and data/tieout/MISMATCHES.csv."""
import glob

import pandas as pd

from .provenance import ROOT

PASS = {"OK", "OK_EXTRA_CONSOLIDATION_AXIS", "OK_DERIVED", "OK_IN_LATER_FILING"}
NOT_TESTABLE = {"NOT_XBRL", "NOT_TESTED_GUIDANCE", "ASSUMPTION_INPUT", "NO_XBRL_IN_CLAIMED_FILING"}
# everything else is a finding: wrong number, wrong tag, wrong provenance metadata, or a hand edit


def main():
    files = [f for f in sorted(glob.glob(str(ROOT / "data/tieout/*.csv"))) if not f.endswith("MISMATCHES.csv")]
    d = pd.concat(pd.read_csv(f) for f in files)
    piv = d.pivot_table(index="ticker", columns="check", values="cell", aggfunc="count", fill_value=0)
    xbrl_tested = piv[[c for c in piv.columns if c not in NOT_TESTABLE]].sum(axis=1)
    passed = piv[[c for c in piv.columns if c in PASS]].sum(axis=1)
    piv.insert(0, "xbrl_tested", xbrl_tested)
    piv.insert(1, "pass_rate", (passed / xbrl_tested).round(4))
    findings = d[~d["check"].isin(PASS | NOT_TESTABLE)]
    findings.to_csv(ROOT / "data/tieout/MISMATCHES.csv", index=False)
    with open(ROOT / "data/tieout/SUMMARY.md", "w") as fh:
        fh.write("# Tie-out: model figures vs EDGAR XBRL (as originally reported)\n\n")
        fh.write(piv.to_markdown() + "\n\n")
        fh.write("## Findings by type\n\n" + findings.groupby(["check", "ticker"]).size().to_frame("n").to_markdown() + "\n")
    tot = int(xbrl_tested.sum())
    print(f"XBRL-tested cells: {tot}; pass: {int(passed.sum())} ({passed.sum()/tot:.2%}); findings: {len(findings)}")
    print(findings["check"].value_counts().to_string())


if __name__ == "__main__":
    main()
