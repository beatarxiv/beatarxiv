#!/usr/bin/env python3
"""Check a witness against a benchmark's live record.

A verifier's own `--require-improvement` flag only compares with the pinned paper
baseline. This script runs the verifier the way CI does (`python3 -I -O`, with
`verification.metric_args`) and then compares the reported metric_value with the
current record derived from paper.json.

    python3 scripts/check_witness.py <paper-id> <witness.json>

Prints one JSON verdict. Exit status: 0 if the witness is valid and strictly beats
the record, 1 if it is valid but does not beat it, 2 if it is invalid.
With --valid-only, any valid witness exits 0 (use this for Lane 2 literature records).

Zero third-party dependencies (Python 3.10+ standard library only).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from validate import REPO_ROOT, ID_RE, check_witness, resolve_paper_id  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("paper", help="Benchmark id (the folder name under papers/) or a former id.")
    parser.add_argument("witness", type=Path, help="Path to the witness JSON file.")
    parser.add_argument("--root", type=Path, default=REPO_ROOT)
    parser.add_argument("--valid-only", action="store_true", help="Exit 0 for any valid witness.")
    parser.add_argument("--timeout", type=int, default=60)
    args = parser.parse_args(argv)

    if not ID_RE.match(args.paper):
        parser.error(f"invalid paper id {args.paper!r}")
    folder = resolve_paper_id(args.root, args.paper)
    if folder is None:
        parser.error(f"no benchmark with id or former id {args.paper!r}")
    pdir = args.root / "papers" / folder
    if not args.witness.is_file():
        parser.error(f"witness file not found: {args.witness}")

    verdict = check_witness(pdir, args.witness, timeout=args.timeout)
    print(json.dumps(verdict, indent=2))
    if not verdict["verified"]:
        return 2
    if verdict["beats_record"] or args.valid_only:
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
