#!/usr/bin/env python3
"""Zero-trust PR path and paper-contract guard for BeatArXiv.

Used by `.github/workflows/ci.yml` and unit-tested against temporary git branches.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

PROTECTED_INFRA_RE = re.compile(
    r"^(\.github/|AGENTS\.md$|docs/join\.txt$|docs/verify\.txt$|docs/VALIDATION\.md$|scripts/|schemas/|LICENSE$|LICENSING\.md$|NOTICE$)"
)
PROTECTED_PAPER_FIELDS = ("arxiv_id", "arxiv_url", "verification", "non_claims")


def _git(repo: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", *args], cwd=repo, capture_output=True, text=True, check=True
    )
    return proc.stdout


def _read_protected_fields(repo: Path, rev: str, rel_path: str) -> dict | None:
    proc = subprocess.run(
        ["git", "show", f"{rev}:{rel_path}"], cwd=repo, capture_output=True, text=True
    )
    if proc.returncode != 0:
        return None
    doc = json.loads(proc.stdout)
    return {k: doc.get(k) for k in PROTECTED_PAPER_FIELDS}


def check_protected_paths(
    repo: Path, base_sha: str, head_sha: str, is_owner_internal: bool = False
) -> list[str]:
    if is_owner_internal:
        return []

    errors: list[str] = []
    changed = _git(repo, "diff", "--name-only", base_sha, head_sha).splitlines()
    forbidden_infra = [p for p in changed if PROTECTED_INFRA_RE.match(p)]
    if forbidden_infra:
        errors.append(f"External PRs must not modify protected infrastructure files: {forbidden_infra}")

    changed_locked = _git(
        repo,
        "diff",
        "--name-only",
        "--diff-filter=MDR",
        base_sha,
        head_sha,
        "--",
        "papers/*/verify.py",
        "papers/*/data/**",
    ).splitlines()
    if changed_locked:
        errors.append(
            f"External PRs must not modify existing verifiers or pinned baseline data: {changed_locked}"
        )

    base_papers = [
        p
        for p in _git(repo, "ls-tree", "-r", "--name-only", base_sha, "--", "papers/").splitlines()
        if p.endswith("/paper.json")
    ]
    bad_contracts = [
        p
        for p in base_papers
        if _read_protected_fields(repo, base_sha, p) != _read_protected_fields(repo, head_sha, p)
    ]
    if bad_contracts:
        errors.append(
            f"External PRs must not change protected fields of existing papers: {bad_contracts}"
        )
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-sha", required=True)
    parser.add_argument("--head-sha", required=True)
    parser.add_argument("--head-repo", default="")
    parser.add_argument("--base-repo", default="")
    parser.add_argument("--pr-author", default="")
    args = parser.parse_args(argv)

    is_owner = bool(
        args.head_repo
        and args.base_repo
        and args.head_repo == args.base_repo
        and args.pr_author == "queelius"
    )
    if is_owner:
        print("Owner internal PR; protected-path check bypassed.")
        return 0

    errors = check_protected_paths(Path.cwd(), args.base_sha, args.head_sha, is_owner_internal=False)
    if errors:
        for err in errors:
            print(f"::error::{err}", file=sys.stderr)
        return 1
    print("OK: no protected infrastructure files, verifiers, pinned data, or paper contracts modified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
