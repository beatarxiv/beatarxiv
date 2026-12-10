#!/usr/bin/env python3
"""Zero-trust PR guard for BeatArXiv.

CI runs this file from the protected base commit, never from the PR checkout.
It uses an allow-list: an outside PR may only touch the paths listed below,
and may not change the contract fields of existing papers.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

OWNER_LOGIN = "queelius"
SLUG = r"[a-z0-9][a-z0-9-]{2,63}"
FILE = r"[A-Za-z0-9_.-]+"

# Paths an outside PR may add or modify in any paper folder.
ALLOW_ANY_PAPER = [
    re.compile(rf"^papers/{SLUG}/paper\.json$"),
    re.compile(rf"^papers/{SLUG}/README\.md$"),
    re.compile(rf"^papers/{SLUG}/submissions/{FILE}\.json$"),
    re.compile(r"^CONTRIBUTORS\.md$"),
]
# Paths allowed only inside a papers/<id>/ folder that does not exist on the base commit.
ALLOW_NEW_PAPER = [
    re.compile(rf"^papers/{SLUG}/verify\.py$"),
    re.compile(rf"^papers/{SLUG}/data/{FILE}\.json$"),
]
# Files an outside PR may add but never modify (append-only registries).
ALLOW_NEW_FILE = [
    re.compile(rf"^families/{SLUG}\.json$"),
]

# Fields of an existing paper.json that outside PRs must not change (dotted paths).
PROTECTED_PAPER_FIELDS = (
    "arxiv_id",
    "arxiv_url",
    "primary_doi",
    "title",
    "authors",
    "published_date",
    "verification",
    "non_claims",
    "bound.paper_baseline",
    "bound.direction",
    "bound.metric_name",
    "problem",
    "aliases",
    # The other side of the bound, and whether the problem is settled.
    "bound.opposite_bound",
    "bound.opposite_bound_label",
    "bound.known_exact",
)
# `status` moves between "open" and "beaten" with the records (see derive_frontier in
# validate.py), so it is not locked as a whole. "closed" is the exception: nothing derives
# it, so an outside PR may neither set it nor clear it on an existing paper.
CLOSED_STATUS = "closed"
REGULAR_FILE_MODE = "100644"


def _git(repo: Path, *args: str) -> str:
    proc = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, check=True)
    return proc.stdout


def _dotted(doc: dict, path: str):
    cur = doc
    for part in path.split("."):
        if not isinstance(cur, dict):
            return None
        cur = cur.get(part)
    return cur


def _read_protected_fields(repo: Path, rev: str, rel_path: str) -> dict | None:
    proc = subprocess.run(["git", "show", f"{rev}:{rel_path}"], cwd=repo, capture_output=True, text=True)
    if proc.returncode != 0:
        return None
    try:
        doc = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return {"__invalid_json__": True}
    fields = {k: _dotted(doc, k) for k in PROTECTED_PAPER_FIELDS}
    fields["status is closed"] = isinstance(doc, dict) and doc.get("status") == CLOSED_STATUS
    return fields


def changed_files(repo: Path, base_sha: str, head_sha: str) -> list[tuple[str, str]]:
    """(status, path) pairs from the merge base, with renames split and paths unquoted."""
    out = _git(repo, "diff", "--name-status", "--no-renames", "-z", f"{base_sha}...{head_sha}")
    fields = out.split("\0")
    if fields and fields[-1] == "":
        fields.pop()
    return list(zip(fields[0::2], fields[1::2]))


def _file_mode(repo: Path, rev: str, path: str) -> str:
    out = _git(repo, "ls-tree", rev, "--", path).split()
    return out[0] if out else ""


def _collect_paper_owners(repo: Path, rev: str) -> dict[str, str]:
    """Map every benchmark id and alias under papers/*/paper.json at rev to its benchmark id."""
    owners: dict[str, str] = {}
    proc = subprocess.run(
        ["git", "ls-tree", "-r", "--name-only", rev, "--", "papers/"],
        cwd=repo, capture_output=True, text=True,
    )
    if proc.returncode != 0:
        return owners
    for rel_path in proc.stdout.splitlines():
        if not rel_path.endswith("/paper.json"):
            continue
        folder = rel_path.split("/")[1]
        show = subprocess.run(["git", "show", f"{rev}:{rel_path}"], cwd=repo, capture_output=True, text=True)
        doc = None
        if show.returncode == 0:
            try:
                doc = json.loads(show.stdout)
            except json.JSONDecodeError:
                doc = None
        if not isinstance(doc, dict):
            owners.setdefault(folder, folder)
            continue
        pid = doc.get("id") if isinstance(doc.get("id"), str) else folder
        owners.setdefault(pid, pid)
        for alias in doc.get("aliases") or []:
            if isinstance(alias, str):
                owners.setdefault(alias, pid)
    return owners


def check_alias_immutability(repo: Path, base_sha: str, head_sha: str) -> list[str]:
    """Every paper id and alias on base_sha must still name the same benchmark on head_sha.

    A name may never stop resolving, and it may never be moved to a different benchmark.
    "The same benchmark" follows renames and merges: a name is fine if it resolves to
    whatever its former benchmark's id resolves to now.
    """
    base = _collect_paper_owners(repo, base_sha)
    head = _collect_paper_owners(repo, head_sha)
    errors: list[str] = []
    dropped = sorted(set(base) - set(head))
    if dropped:
        errors.append(f"Existing paper ids or aliases must never stop resolving (dropped: {dropped})")
    moved = sorted(
        f"{name}: {base[name]} -> {head[name]}"
        for name in base
        if name in head and base[name] in head and head[name] != head[base[name]]
    )
    if moved:
        errors.append(
            f"Existing paper ids or aliases must keep naming the same benchmark (retargeted: {moved})"
        )
    return errors


def check_protected_paths(
    repo: Path,
    base_sha: str,
    head_sha: str,
    is_owner_internal: bool = False,
    pr_author: str = "",
) -> list[str]:
    if is_owner_internal:
        return check_alias_immutability(repo, base_sha, head_sha)

    errors: list[str] = []
    base_paths = _git(repo, "ls-tree", "-r", "--name-only", base_sha, "--", "papers/").splitlines()
    base_papers = {p.split("/")[1] for p in base_paths if p.count("/") >= 2}
    own_profile = f"profiles/{pr_author.lower()}.json" if pr_author else None

    for status, path in changed_files(repo, base_sha, head_sha):
        if status not in ("A", "M"):
            errors.append(f"{path}: only additions and modifications are allowed (got status {status})")
            continue
        mode = _file_mode(repo, head_sha, path)
        if mode != REGULAR_FILE_MODE:
            errors.append(f"{path}: only regular non-executable files are allowed (mode {mode or 'missing'})")
            continue
        if any(r.match(path) for r in ALLOW_ANY_PAPER):
            continue
        if own_profile and path == own_profile:
            continue
        if any(r.match(path) for r in ALLOW_NEW_PAPER) and path.split("/")[1] not in base_papers:
            continue
        if status == "A" and any(r.match(path) for r in ALLOW_NEW_FILE):
            continue
        errors.append(f"{path}: outside the paths an outside PR may touch")

    bad_contracts = [
        p
        for p in base_paths
        if p.endswith("/paper.json")
        and _read_protected_fields(repo, base_sha, p) != _read_protected_fields(repo, head_sha, p)
    ]
    if bad_contracts:
        errors.append(f"External PRs must not change protected fields of existing papers: {bad_contracts}")
    errors.extend(check_alias_immutability(repo, base_sha, head_sha))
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
        and args.pr_author == OWNER_LOGIN
    )
    if is_owner:
        alias_errs = check_alias_immutability(Path.cwd(), args.base_sha, args.head_sha)
        if alias_errs:
            for err in alias_errs:
                print(f"::error::{err}", file=sys.stderr)
            return 1
        print("Owner internal PR; protected-path check bypassed (alias immutability verified).")
        return 0

    errors = check_protected_paths(Path.cwd(), args.base_sha, args.head_sha, pr_author=args.pr_author)
    if errors:
        for err in errors:
            print(f"::error::{err}", file=sys.stderr)
        return 1
    print("OK: PR only touches allowed paths and keeps existing paper contracts.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
