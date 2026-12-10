#!/usr/bin/env python3
"""Fill in each benchmark's frontier fields from its records.

`bound.best_verified`, `bound.next_target` and `status` follow from
`bound.paper_baseline`, `literature_records`, `verified_improvements` and the
optional `bound.target_step` (see validate.derive_frontier). Run this after adding
a record instead of editing those three fields by hand.

    python3 scripts/sync_frontier.py              # every benchmark
    python3 scripts/sync_frontier.py <paper-id>   # one benchmark
    python3 scripts/sync_frontier.py --check      # exit 1 if anything is stale

Zero third-party dependencies (Python 3.10+ standard library only).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from validate import REPO_ROOT, ID_RE, apply_frontier, resolve_paper_id, validate_paper_data  # noqa: E402


def dump_paper(data: dict) -> str:
    """Serialize a paper record in the repo's canonical paper.json format."""
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def sync_paper(pjson: Path, check: bool = False) -> tuple[bool, list[str]]:
    """Sync one paper.json. Returns (changed, errors); writes only when not checking."""
    data = json.loads(pjson.read_text(encoding="utf-8"))
    # Shape errors make derivation meaningless; the frontier fields are what we fix.
    shape_errors = validate_paper_data(data, pjson.parent.name, check_frontier_fields=False)
    if shape_errors:
        return False, shape_errors
    changed = apply_frontier(data)
    if changed and not check:
        pjson.write_text(dump_paper(data), encoding="utf-8")
    return changed, []


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("papers", nargs="*", help="Benchmark ids (default: all).")
    parser.add_argument("--root", type=Path, default=REPO_ROOT)
    parser.add_argument("--check", action="store_true", help="Report stale frontiers without writing.")
    args = parser.parse_args(argv)

    folders = []
    for pid in args.papers:
        if not ID_RE.match(pid):
            parser.error(f"invalid paper id {pid!r}")
        folders.append(resolve_paper_id(args.root, pid) or pid)
    targets = (
        [args.root / "papers" / folder / "paper.json" for folder in folders]
        if args.papers
        else sorted((args.root / "papers").glob("*/paper.json"))
    )
    stale = failed = 0
    for pjson in targets:
        if not pjson.is_file():
            print(f"ERROR: {pjson.relative_to(args.root)} not found", file=sys.stderr)
            failed += 1
            continue
        changed, errors = sync_paper(pjson, check=args.check)
        rel = pjson.relative_to(args.root)
        for err in errors:
            print(f"ERROR: {rel}: {err}", file=sys.stderr)
        failed += bool(errors)
        if changed:
            stale += 1
            print(f"{'STALE' if args.check else 'UPDATED'}: {rel}")
    if failed or (args.check and stale):
        return 1
    if not stale:
        print("OK: every frontier already follows from its records.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
