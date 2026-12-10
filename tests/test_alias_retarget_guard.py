"""The PR guard keeps every id and alias pointing at the same benchmark (RFC 0002, section 2.2)."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import check_pr_guard  # noqa: E402


class _Repo:
    """A throwaway git repo with two benchmarks: demo-a (alias old-a) and demo-b."""

    def __init__(self, root: Path) -> None:
        self.root = root
        root.mkdir()
        self.git("init", "-q")
        self.git("config", "user.email", "t@example.org")
        self.git("config", "user.name", "t")
        self.write("demo-a", {"id": "demo-a", "aliases": ["old-a"]})
        self.write("demo-b", {"id": "demo-b"})
        self.base = self.commit("base")

    def git(self, *args: str) -> str:
        return subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True, text=True).stdout.strip()

    def write(self, folder: str, doc: dict) -> None:
        pdir = self.root / "papers" / folder
        pdir.mkdir(parents=True, exist_ok=True)
        (pdir / "paper.json").write_text(json.dumps(doc), encoding="utf-8")

    def remove(self, folder: str) -> None:
        shutil.rmtree(self.root / "papers" / folder)

    def commit(self, message: str) -> str:
        self.git("add", "-A")
        self.git("commit", "-qm", message)
        return self.git("rev-parse", "HEAD")

    def branch(self, name: str) -> None:
        self.git("checkout", "-qb", name, self.base)


@pytest.fixture()
def repo(tmp_path: Path) -> _Repo:
    return _Repo(tmp_path / "guard")


def test_moving_an_alias_to_another_benchmark_is_rejected(repo: _Repo) -> None:
    repo.branch("retarget")
    repo.write("demo-a", {"id": "demo-a", "aliases": []})
    repo.write("demo-b", {"id": "demo-b", "aliases": ["old-a"]})
    head = repo.commit("move old-a from demo-a to demo-b")

    errs = check_pr_guard.check_alias_immutability(repo.root, repo.base, head)
    assert len(errs) == 1 and "old-a: demo-a -> demo-b" in errs[0], errs
    # Owner PRs skip the path allow-list but not this check.
    owner_errs = check_pr_guard.check_protected_paths(repo.root, repo.base, head, is_owner_internal=True)
    assert any("old-a: demo-a -> demo-b" in e for e in owner_errs), owner_errs


def test_swapping_two_ids_is_rejected(repo: _Repo) -> None:
    repo.branch("swap")
    repo.write("demo-a", {"id": "demo-b", "aliases": ["old-a"]})
    repo.write("demo-b", {"id": "demo-a"})
    head = repo.commit("swap ids")

    errs = check_pr_guard.check_alias_immutability(repo.root, repo.base, head)
    assert any("retargeted" in e and "old-a: demo-a -> demo-b" in e for e in errs), errs


def test_rename_and_merge_keep_passing(repo: _Repo) -> None:
    repo.branch("rename")
    repo.remove("demo-a")
    repo.write("demo-a-f2", {"id": "demo-a-f2", "aliases": ["old-a", "demo-a"]})
    head = repo.commit("rename demo-a, keeping its names")
    assert check_pr_guard.check_alias_immutability(repo.root, repo.base, head) == []

    repo.branch("merge")
    repo.remove("demo-a")
    repo.write("demo-b", {"id": "demo-b", "aliases": ["demo-a", "old-a"]})
    head = repo.commit("merge demo-a into demo-b")
    assert check_pr_guard.check_alias_immutability(repo.root, repo.base, head) == []


def test_dropping_a_name_is_still_rejected_and_reported_once(repo: _Repo) -> None:
    repo.branch("drop")
    repo.write("demo-a", {"id": "demo-a", "aliases": []})
    head = repo.commit("drop old-a")

    errs = check_pr_guard.check_alias_immutability(repo.root, repo.base, head)
    assert len(errs) == 1 and "dropped: ['old-a']" in errs[0], errs


def test_unchanged_and_additive_changes_pass(repo: _Repo) -> None:
    assert check_pr_guard.check_alias_immutability(repo.root, repo.base, repo.base) == []
    repo.branch("add")
    repo.write("demo-a", {"id": "demo-a", "aliases": ["old-a", "older-a"]})
    repo.write("demo-c", {"id": "demo-c"})
    head = repo.commit("add an alias and a benchmark")
    assert check_pr_guard.check_alias_immutability(repo.root, repo.base, head) == []
