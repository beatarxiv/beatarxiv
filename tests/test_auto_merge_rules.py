"""Unit tests for the paper.json rules inside .github/workflows/auto-merge.yml."""

from __future__ import annotations

import copy
import datetime
from pathlib import Path
import re
import textwrap

import pytest

WORKFLOW = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "auto-merge.yml"
OPENED = "2026-12-30"


@pytest.fixture(scope="module")
def reason():
    source = re.search(
        r"( +# BEGIN tier1_paper_review_reason.*?# END tier1_paper_review_reason)",
        WORKFLOW.read_text(encoding="utf-8"), re.S,
    )
    assert source, "auto-merge.yml lost its tier1_paper_review_reason block"
    scope = {"datetime": datetime}
    exec(textwrap.dedent(source.group(1)), scope)  # trusted text from this repository
    return lambda base, head, author="mallory": scope["tier1_paper_review_reason"](base, head, author, OPENED)


def _credit(handle="mallory", date=OPENED):
    return {"contributor": "M", "handle": handle, "date": date}


BASE = {
    "id": "demo-n5", "title": "Demo", "summary": "Beat 10.", "status": "open", "tags": ["demo"], "difficulty": "accessible",
    "verified_improvements": [{"handle": "alice", "date": "2026-12-29", "metric_value": 10}],
    "bound": {"direction": "maximize", "best_verified": 10, "next_target": 11, "target_step": 1, "target_description": "Give 11."},
    "xrefs": {"oeis": "A000001"},
    "first_stated_in": {"citation": "Someone (1950), a paper", "year": 1950, "reported_by": _credit("alice", "2026-12-01")},
    "relations": [{"type": "special_case_of", "target": "demo-n6", "reported_by": _credit("alice", "2026-12-01")}],
    "sources": [{"kind": "other", "label": "Source", "url": "https://example.org/"}],
    "searches": [{**_credit("alice", "2026-12-01"), "scope": "complete", "covered": "All n below 9."}],
}


def _head(**changes):
    doc = copy.deepcopy(BASE)
    bound = changes.pop("bound", {})
    doc.update(changes)
    doc["bound"].update(bound)
    return doc


def _beat(**changes):
    return [*BASE["verified_improvements"], {"handle": "mallory", "date": OPENED, "metric_value": 11, **changes}]


def _lit(**changes):
    return [{"author": "Old Author", "date": OPENED, "metric_value": 11, "reported_by": _credit(), **changes}]


def _search(handle="mallory", **kw):
    return [*BASE["searches"], {**_credit(handle, **kw), "scope": "partial", "covered": "Some n above 9."}]


def _relation(handle="mallory", **kw):
    return [*BASE["relations"], {"type": "equivalent_to", "target": "demo-n7", "reported_by": _credit(handle, **kw)}]


def test_ordinary_tier1_changes_still_merge(reason) -> None:
    beat = _head(
        verified_improvements=[*_beat(builds_on=[]), *_beat(metric_value=12)[1:]], status="beaten", summary="Beat 12.",
        sources=[*BASE["sources"], {"kind": "other", "label": "New", "url": "https://example.org/2"}],
        bound={"best_verified": 12, "next_target": 13, "target_description": "Give 13."},
    )
    assert reason(BASE, beat) is None
    assert reason(BASE, _head(relations=_relation("Mallory"))) is None
    assert reason(BASE, _head(xrefs={"oeis": "A000001", "wikidata": "Q1"})) is None
    assert reason(BASE, _head(searches=_search("Mallory"))) is None
    without = _head()
    del without["first_stated_in"]
    assert reason(without, _head(first_stated_in={**BASE["first_stated_in"], "reported_by": _credit()})) is None
    assert reason(BASE, _head(literature_records=_lit())) is None
    assert reason(BASE, _head(literature_records=_lit(), verified_improvements=_beat(metric_value=12))) is None
    unbeaten = _head(verified_improvements=[])
    assert reason(unbeaten, {**unbeaten, "literature_records": _lit(date="1999-01-01")}) is None
    smaller = _head(bound={"direction": "minimize"})
    assert reason(smaller, {**smaller, "verified_improvements": _beat(metric_value=9)}) is None


@pytest.mark.parametrize(("changes", "expected"), [
    ({"relations": _relation("alice")}, "not the PR author"),
    ({"relations": _relation(date="2026-01-01")}, "not close to the PR date"),
    ({"relations": []}, "relations is not append-only"),
    ({"sources": []}, "sources is not append-only"),
    ({"searches": _search("alice")}, "not the PR author"),
    ({"searches": _search(date="2026-01-01")}, "not close to the PR date"),
    ({"searches": []}, "searches is not append-only"),
    ({"searches": [{**BASE["searches"][0], "scope": "partial"}]}, "searches is not append-only"),
    ({"searches": _search(), "summary": "Already settled."}, "changes summary"),
    ({"xrefs": {}}, "existing xref"),
    ({"xrefs": {"oeis": "A000002"}}, "existing xref"),
    ({"first_stated_in": None}, "existing first_stated_in"),
    ({"summary": "Already settled."}, "changes summary"),
    ({"tags": ["other"]}, "changes tags"),
    ({"difficulty": "stretch"}, "changes difficulty"),
    ({"bound": {"target_step": 10**9, "next_target": 10**9 + 10}}, "changes bound.target_step"),
    ({"bound": {"target_description": "Stop."}}, "changes bound.target_description"),
    ({"verified_improvements": _beat(date="2026-01-01")}, "not close to the PR date"),
    ({"verified_improvements": _beat(date="2099-01-01")}, "not close to the PR date"),
    ({"verified_improvements": _beat(date="soon")}, "not close to the PR date"),
    ({"verified_improvements": _beat(), "title": "New title"}, "changes title"),
    ({"verified_improvements": _beat(metric_value=9), "summary": "Mine."}, "does not beat"),
    ({"verified_improvements": _beat(date="2026-12-28")}, "before an existing entry"),
    ({"verified_improvements": [*_beat(metric_value=12), *_beat()[1:]]}, "does not beat"),
    ({"verified_improvements": _beat(), "literature_records": _lit()}, "does not beat"),
    ({"literature_records": _lit(metric_value=10), "summary": "Mine."}, "does not beat"),
    ({"literature_records": _lit(reported_by=None)}, "not the PR author"),
    ({"literature_records": _lit(date="2026-12-29")}, "on or before an existing beat"),
])
def test_other_changes_wait_for_a_maintainer(reason, changes, expected) -> None:
    result = reason(BASE, _head(**changes))
    assert result is not None and expected in result


def test_lineage_cannot_be_added_to_an_existing_beat(reason) -> None:
    base = _head(verified_improvements=_beat(handle="alice"))
    edited = _head(verified_improvements=_beat(handle="alice", builds_on=[]))
    assert "verified_improvements is not append-only" in reason(base, edited)


def test_spoofed_first_source_waits(reason) -> None:
    without = _head()
    del without["first_stated_in"]
    assert "not the PR author" in reason(without, BASE)


def test_workflow_applies_the_rule_before_merging() -> None:
    text = WORKFLOW.read_text(encoding="utf-8")
    assert text.index("reason = tier1_paper_review_reason(") < text.index('"gh", "pr", "merge"')
