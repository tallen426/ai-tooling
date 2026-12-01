"""Site provenance gate (Phase 4). Runs without node: generates pages, then checks the registry and the checker itself."""
import hashlib
import json
from pathlib import Path

import pytest

from fsite.site import check, gen, prov

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def site():
    s, pages = gen.generate()
    return s, pages


def test_every_registered_number_rederives_from_its_file(site):
    s, _ = site
    assert len(s.R.items) > 1000
    bad = [e for nid, it in s.R.items.items() if (e := prov.check_item(nid, it, it["text"]))]
    assert not bad, bad[:5]


def test_generated_pages_have_no_untraced_numbers(site):
    """The same parser the build gate uses, on the generated markdown/HTML (before Framework renders it)."""
    _, pages = site
    for name, text in pages.items():
        body = text.split("\n---\n", 1)[1]
        body = "\n".join(l for l in body.splitlines() if not l.startswith(("```", "const ", "display(", "import ")))
        p = check.Page()
        p.feed(body)
        assert not p.bare, f"{name}: untraced {p.bare[:5]}"


def test_checker_catches_a_typed_number():
    p = check.Page()
    p.feed('<main><p>Revenue error was 1.8% (<span data-n="n1">2.0%</span>)</p><p>see R5, p10–p90, v3, 8-K</p></main>')
    assert p.bare == ["1.8%"]
    assert p.spans == [("n1", "2.0%")]


def test_checker_catches_a_wrong_or_stale_value(site):
    s, _ = site
    nid, it = next((k, v) for k, v in s.R.items.items() if v["loc"]["kind"] == "cell" and v["fmt"] == "pct1")
    assert prov.check_item(nid, it, "9.9%")  # page text differs from the file
    stale = dict(it, sha256="0" * 64)
    assert "changed" in prov.check_item(nid, stale, it["text"])
    moved = dict(it, loc=dict(it["loc"], where={**it["loc"]["where"], "metric": "no-such-metric"}))
    assert "locator failed" in prov.check_item(nid, moved, it["text"])


def test_no_consensus_level_and_no_vendor_rows_displayed(site):
    s, _ = site
    assert not check.vendor_violations(s.R.items)
    fake = {"x": {"file": gen.LIVE, "loc": {"kind": "cell", "file": gen.LIVE, "where": {}, "col": "consensus"}}}
    assert check.vendor_violations(fake)


def test_preregistered_copies_match_manifest():
    m = json.loads((ROOT / gen.MANIFEST).read_text())
    copies = {p.name: p for p in (ROOT / "prereg/frozen").glob("*.json")}
    twin = [f for f in m["files"] if f["track"] == "twin" and f["entity"] != "BABA"]
    assert len(copies) == len(twin)
    for f in twin:
        p = copies[Path(f["path"]).name]
        assert hashlib.sha256(p.read_bytes()).hexdigest() == f["sha256"], p.name


def test_no_thesis_or_stance_written_by_the_generator():
    src = (ROOT / "fsite/site/gen.py").read_text()
    assert "Thesis: to be written by Thomas" in src and "Not yet written" in src
