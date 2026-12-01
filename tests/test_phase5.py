"""Phase 5 (R10): evidence classification, append-only ledger, OTS proof checks, pre-registration discovery."""
import json
import shutil
from pathlib import Path

import pandas as pd
import pytest

from fsite import ledger, otsproof

ROOT = Path(__file__).resolve().parents[1]
Q4 = ROOT / "prereg/manifests/2026-11-30_q4-2026.json"


def test_classify_takes_strongest_evidence_before_print():
    p = "2027-01-28T21:00:00Z"
    assert ledger.classify(p, "2026-11-30T19:26:02Z", "2026-11-30T18:00:00Z", "2026-11-01T00:00:00Z") == ("PRE-PRINT (verified)", "2026-11-30T19:26:02Z")
    assert ledger.classify(p, None, "2026-11-30T18:00:00Z", "2026-11-01T00:00:00Z")[0] == "PRE-PRINT (git only)"
    assert ledger.classify(p, "2027-01-29T00:00:00Z", None, "2026-11-01T00:00:00Z")[0] == "PRE-PRINT (file-time only)"
    assert ledger.classify(p, "2027-01-29T00:00:00Z", "2027-01-28T21:00:00Z", None)[0] == "POST-PRINT"  # tie is not before


def test_ledger_rows_with_a_class_are_final():
    old = ledger.load()
    new = old.copy()
    ledger.check_append_only(old, new)  # unchanged: fine
    i = old.index[old["class"] == "PRE-PRINT (file-time only)"][0]
    new.loc[i, "class"] = "PRE-PRINT (git only)"
    with pytest.raises(RuntimeError, match="classes are final"):
        ledger.check_append_only(old, new)
    with pytest.raises(RuntimeError, match="removed"):
        ledger.check_append_only(old, old.drop(index=i))
    u = old.index[old["class"] == ledger.UNCLASSIFIED][0]
    new2 = old.copy()
    new2.loc[u, "class"] = "PRE-PRINT (verified)"  # first assignment is allowed
    ledger.check_append_only(old, new2)


def test_ots_proof_is_for_the_manifest_and_rejects_another_file(tmp_path):
    ots = Path(str(Q4) + ".ots")
    r = otsproof.verify(Q4, ots, network=False)
    assert r["status"] in ("UNVERIFIED_OFFLINE", "PENDING")
    fake = tmp_path / "m.json"
    fake.write_bytes(Q4.read_bytes() + b" ")
    assert otsproof.verify(fake, ots, network=False)["status"] == "MISMATCH"


def test_recorded_ots_status_matches_proof():
    st = ROOT / "prereg/ots_status.json"
    if not st.exists():
        pytest.skip("postprint not run yet")
    s = json.loads(st.read_text())
    for name, v in s.items():
        if v.get("status") == "VERIFIED":
            off = otsproof.verify(ROOT / "prereg/manifests" / name, ROOT / "prereg/manifests" / (name + ".ots"), network=False)
            assert off["status"] == "UNVERIFIED_OFFLINE" and v["height"] in off["heights"]


def test_manifests_chain():
    ms = sorted((ROOT / "prereg/manifests").glob("*.json"))
    for prev, cur in zip(ms, ms[1:]):
        link = json.loads(cur.read_text())["previous_manifest"]
        import hashlib
        assert link["path"] == str(prev.relative_to(ROOT)) and link["sha256"] == hashlib.sha256(prev.read_bytes()).hexdigest()
