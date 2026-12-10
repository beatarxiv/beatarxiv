"""The PR guard keeps "is this problem settled" out of reach of outside data-only PRs.

`status: closed`, `bound.opposite_bound`, `bound.opposite_bound_label` and
`bound.known_exact` say where a problem ends. Nothing derives them from the records and
no verifier replays them, so on an existing benchmark only a maintainer may change them.
"""

from __future__ import annotations

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import check_pr_guard  # noqa: E402

OPEN_PAPER = {
    "id": "demo-open",
    "status": "open",
    "bound": {
        "metric_name": "n",
        "direction": "maximize",
        "paper_baseline": 43,
        "best_verified": 43,
        "next_target": 44,
        "opposite_bound": 46,
        "opposite_bound_label": "Some Author (2024): value <= 46",
    },
    "verified_improvements": [],
}
BARE_PAPER = {
    "id": "demo-bare",
    "status": "open",
    "bound": {
        "metric_name": "n",
        "direction": "maximize",
        "paper_baseline": 10,
        "best_verified": 10,
        "next_target": 11,
    },
    "verified_improvements": [],
}
CLOSED_PAPER = {
    "id": "demo-closed",
    "status": "closed",
    "bound": {
        "metric_name": "n",
        "direction": "maximize",
        "paper_baseline": 7,
        "best_verified": 7,
        "next_target": 8,
        "opposite_bound": 7,
        "opposite_bound_label": "Some Author (2020): value <= 7",
        "known_exact": True,
    },
    "verified_improvements": [],
}


class _Repo:
    """A throwaway git repo with an open, a bare and a closed benchmark on the base commit."""

    def __init__(self, root: Path) -> None:
        self.root = root
        root.mkdir()
        self.git("init", "-q")
        self.git("config", "user.email", "t@example.org")
        self.git("config", "user.name", "t")
        for doc in (OPEN_PAPER, BARE_PAPER, CLOSED_PAPER):
            self.write(doc)
        self.git("add", "-A")
        self.git("commit", "-qm", "base")
        self.base = self.git("rev-parse", "HEAD")

    def git(self, *args: str) -> str:
        return subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True, text=True).stdout.strip()

    def write(self, doc: dict) -> None:
        pdir = self.root / "papers" / doc["id"]
        pdir.mkdir(parents=True, exist_ok=True)
        (pdir / "paper.json").write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")

    def outside_pr(self, name: str, *docs: dict, owner: bool = False) -> list[str]:
        """Commit the given paper.json documents on a fresh branch and run the guard on it."""
        self.git("checkout", "-qb", name, self.base)
        for doc in docs:
            self.write(doc)
        self.git("add", "-A")
        self.git("commit", "-qm", name)
        head = self.git("rev-parse", "HEAD")
        return check_pr_guard.check_protected_paths(
            self.root, self.base, head, is_owner_internal=owner, pr_author="queelius" if owner else "mallory"
        )


@pytest.fixture()
def repo(tmp_path: Path) -> _Repo:
    return _Repo(tmp_path / "guard")


def _edit(doc: dict, **bound_changes) -> dict:
    out = copy.deepcopy(doc)
    out["bound"].update(bound_changes)
    return out


def _rejected(errors: list[str], paper_id: str) -> bool:
    return any("protected fields" in e and f"papers/{paper_id}/paper.json" in e for e in errors)


def test_outside_pr_cannot_mark_a_benchmark_closed(repo: _Repo) -> None:
    doc = copy.deepcopy(OPEN_PAPER)
    doc["status"] = "closed"
    errors = repo.outside_pr("close", doc)
    assert _rejected(errors, "demo-open"), errors


def test_outside_pr_cannot_close_by_moving_the_opposite_bound(repo: _Repo) -> None:
    """The whole change in one PR: status, opposite bound and the exact flag together."""
    doc = _edit(OPEN_PAPER, opposite_bound=43, known_exact=True)
    doc["status"] = "closed"
    errors = repo.outside_pr("close-all", doc)
    assert _rejected(errors, "demo-open"), errors


@pytest.mark.parametrize(
    "change",
    [
        {"opposite_bound": 44},
        {"opposite_bound_label": "Someone Else (2026): value <= 46"},
        {"known_exact": True},
        {"known_exact": False},
    ],
    ids=["opposite_bound", "opposite_bound_label", "known_exact-true", "known_exact-false"],
)
def test_outside_pr_cannot_change_the_other_side_of_the_bound(repo: _Repo, change: dict) -> None:
    errors = repo.outside_pr("edit", _edit(OPEN_PAPER, **change))
    assert _rejected(errors, "demo-open"), errors


def test_outside_pr_cannot_remove_the_opposite_bound(repo: _Repo) -> None:
    doc = copy.deepcopy(OPEN_PAPER)
    del doc["bound"]["opposite_bound"]
    del doc["bound"]["opposite_bound_label"]
    errors = repo.outside_pr("remove", doc)
    assert _rejected(errors, "demo-open"), errors


def test_outside_pr_cannot_add_an_opposite_bound_to_an_existing_benchmark(repo: _Repo) -> None:
    doc = _edit(BARE_PAPER, opposite_bound=10, opposite_bound_label="Made up", known_exact=True)
    errors = repo.outside_pr("add", doc)
    assert _rejected(errors, "demo-bare"), errors


def test_outside_pr_cannot_reopen_a_closed_benchmark(repo: _Repo) -> None:
    doc = copy.deepcopy(CLOSED_PAPER)
    doc["status"] = "open"
    errors = repo.outside_pr("reopen", doc)
    assert _rejected(errors, "demo-closed"), errors


def test_an_ordinary_beat_still_passes(repo: _Repo) -> None:
    """open -> beaten with a new record moves the derived fields and nothing locked."""
    doc = _edit(OPEN_PAPER, best_verified=44, next_target=45)
    doc["status"] = "beaten"
    doc["verified_improvements"] = [{"handle": "mallory", "metric_value": 44, "artifact": "submissions/m_44.json"}]
    assert repo.outside_pr("beat", doc) == []


def test_a_record_on_a_closed_benchmark_keeps_it_closed_and_passes(repo: _Repo) -> None:
    doc = copy.deepcopy(CLOSED_PAPER)
    doc["literature_records"] = [{"author": "A", "metric_value": 7, "artifact": "submissions/a_7.json"}]
    assert repo.outside_pr("record", doc) == []


def test_a_new_benchmark_may_state_its_own_closing_fields(repo: _Repo) -> None:
    """New benchmarks are Tier 2: a reviewer reads them before merge, so the lock starts after."""
    doc = copy.deepcopy(CLOSED_PAPER)
    doc["id"] = "demo-new"
    assert repo.outside_pr("new", doc) == []


def test_the_owner_can_still_close_a_benchmark(repo: _Repo) -> None:
    doc = _edit(OPEN_PAPER, opposite_bound=43, known_exact=True)
    doc["status"] = "closed"
    assert repo.outside_pr("owner-close", doc, owner=True) == []


def test_docs_list_the_locked_fields() -> None:
    """The three documents that list the locked fields name every field the guard locks."""
    for rel in ("AGENTS.md", "docs/join.txt", "docs/VALIDATION.md"):
        text = (REPO_ROOT / rel).read_text(encoding="utf-8")
        for field in check_pr_guard.PROTECTED_PAPER_FIELDS:
            assert field in text, f"{rel} does not list locked field {field}"
        assert "closed" in text, rel
