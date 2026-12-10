"""An xref names either one benchmark or a whole family, never both (RFC 0002, section 2.3)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import validate  # noqa: E402


def _fixture() -> tuple[dict[str, dict], dict[str, dict]]:
    papers = {
        p.name: json.loads((p / "paper.json").read_text(encoding="utf-8"))
        for p in sorted((REPO_ROOT / "papers").iterdir()) if p.is_dir()
    }
    families, errors = validate.load_families(REPO_ROOT)
    assert errors == []
    return papers, families


def test_no_benchmark_on_the_board_repeats_its_family_xref() -> None:
    papers, families = _fixture()
    assert validate.check_identity(papers, families) == []
    for folder, data in papers.items():
        fam_xrefs = families[data["problem"]["family"]].get("xrefs") or {}
        for key, value in (data.get("xrefs") or {}).items():
            assert fam_xrefs.get(key) != value, (folder, key, value)
    # Erdős problem 86 asks about every n, so it stays on the family and must not be repeated on the instance.
    assert families["hypercube-c4-free"]["xrefs"] == {"erdosproblems": "86"}
    assert (papers["hypercube-c4-free-n8"].get("xrefs") or {}).get("erdosproblems") != "86"


def test_a_benchmark_may_not_repeat_its_family_xref() -> None:
    papers, families = _fixture()
    papers["hypercube-c4-free-n8"]["xrefs"] = {"erdosproblems": "86"}
    errs = validate.check_identity(papers, families)
    assert len(errs) == 1, errs
    assert "xrefs.erdosproblems='86' already names the whole family" in errs[0]
    assert "families/hypercube-c4-free.json" in errs[0]

    papers, families = _fixture()
    papers["schur-k6"]["xrefs"] = {**papers["schur-k6"].get("xrefs", {}), "oeis": families["schur"]["xrefs"]["oeis"]}
    errs = validate.check_identity(papers, families)
    assert any("schur-k6: xrefs.oeis=" in e and "whole family" in e for e in errs), errs


def test_a_second_instance_of_the_family_needs_no_xref_of_its_own() -> None:
    papers, families = _fixture()
    sibling = json.loads(json.dumps(papers["hypercube-c4-free-n8"]))
    sibling["id"] = "hypercube-c4-free-n9"
    sibling["problem"]["params"]["n"] = 9
    papers["hypercube-c4-free-n9"] = sibling
    assert validate.check_identity(papers, families) == []


def test_instance_level_xrefs_and_other_keys_are_unaffected() -> None:
    papers, families = _fixture()
    # A different value under the same key is an instance-level xref and is fine.
    papers["hypercube-c4-free-n8"]["xrefs"] = {"erdosproblems": "87", "wikidata": "Q42"}
    assert validate.check_identity(papers, families) == []
    # The one-benchmark-per-outside-id rule still applies to instance-level xrefs.
    papers["ramsey-s5-t5"]["xrefs"] = {"wikidata": "Q42"}
    errs = validate.check_identity(papers, families)
    assert any("one outside id, one benchmark" in e for e in errs), errs
