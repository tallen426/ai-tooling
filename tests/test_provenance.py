"""CI gate: every raw input must be traceable (manifest row with URL, retrieval time, as-of, sha256)
and its bytes must still match the recorded hash."""
import hashlib
from pathlib import Path

from fsite.provenance import RAW, ROOT, load_manifest


def test_every_raw_file_has_a_manifest_row_and_matching_hash():
    rows = {}
    for r in load_manifest():
        rows[r["path"]] = r  # the latest row for a path wins (a refresh appends a new row)
    missing, changed = [], []
    for p in RAW.rglob("*"):
        if not p.is_file() or p.name == ".DS_Store" or p.name.endswith(".part"):
            continue
        rel = str(p.relative_to(ROOT))
        r = rows.get(rel)
        if r is None:
            missing.append(rel)
        elif hashlib.sha256(p.read_bytes()).hexdigest() != r["sha256"]:
            changed.append(rel)
    assert not missing, f"{len(missing)} raw files without provenance, e.g. {missing[:5]}"
    assert not changed, f"{len(changed)} raw files changed since retrieval, e.g. {changed[:5]}"


def test_manifest_rows_are_complete():
    for r in load_manifest():
        for k in ("source", "url", "retrieved_utc", "as_of", "sha256", "path"):
            assert r.get(k), f"manifest row missing {k}: {r}"
        assert r["url"].startswith("https://"), r["url"]
