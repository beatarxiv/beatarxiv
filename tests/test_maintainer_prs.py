"""Exercise the guard entry point with GitHub's PR identity metadata."""
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import check_pr_guard as guard


@pytest.mark.parametrize(("author", "author_id", "head", "head_owner", "trusted"), [
    ("piiiico", "264682515", "piiiico/beatarxiv", "264682515", True),
    ("queelius", "1896674", "beatarxiv/beatarxiv", "42", True),
    ("piiiico", "264682515", "beatarxiv/beatarxiv", "42", True),
    ("mf-chait[bot]", "376172434", "beatarxiv/beatarxiv", "42", True),
    ("renamed", "1896674", "renamed/fork", "1896674", True),
    ("piiiico", "9000", "piiiico/beatarxiv", "9000", False),
    ("someone", "9000", "beatarxiv/beatarxiv", "42", False),
    ("piiiico", "264682515", "someone/fork", "9000", False),
    ("mf-chait[bot]", "376172434", "someone/fork", "9000", False),
    ("piiiico", "", "piiiico/beatarxiv", "", False),
    ("piiiico", "264682515", "", "", False),
])
def test_maintainer_identity(monkeypatch, author, author_id, head, head_owner, trusted):
    monkeypatch.setenv("PR_AUTHOR_ID", author_id)
    monkeypatch.setenv("HEAD_OWNER_ID", head_owner)
    calls = []

    def record_policy(repo, base, commit, is_owner_internal, pr_author):
        calls.append((is_owner_internal, pr_author))
        return []

    monkeypatch.setattr(guard, "check_protected_paths", record_policy)
    assert guard.main(["--base-sha", "base", "--head-sha", "head", "--head-repo", head,
                       "--base-repo", "beatarxiv/beatarxiv", "--pr-author", author]) == 0
    assert calls == [(trusted, author)]
