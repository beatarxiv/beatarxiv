#!/usr/bin/env python3
"""Exact verifier for short binary linear codes of codimension 10 and covering radius 2.

l_2(r, R) is the smallest length n of a binary linear [n, n - r] code with covering
radius R. Such a code is given by the n columns of an r-by-n parity-check matrix: the
covering radius is at most R exactly when every vector of F_2^r is a sum of at most R
columns. A witness lists the columns as integers (bit i is row i + 1); it is accepted when
every one of the 1024 vectors of F_2^10 is zero, a column, or a sum of two columns.
metric_value is the number of columns, so smaller is better. Pinned baseline: 50 columns
(arXiv:2608.27494).

Zero third-party dependencies, integer arithmetic only. Never relies on `assert`, so the
rejection controls stay active under `python -O`.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

CODIM = 10
RADIUS = 2
BASELINE = 50
MAX_BYTES = 2_000_000
BASELINE_PATH = Path(__file__).resolve().parent / "data" / "wu_2026_l2_10_2_n50.json"


def _is_strict_int(x: Any) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def first_uncovered(columns: list[int], codim: int, radius: int) -> int | None:
    """Return a vector of F_2^codim that is not a sum of at most `radius` columns, or None."""
    reach = {0}
    frontier = {0}
    for _ in range(radius):
        frontier = {s ^ c for s in frontier for c in columns} - reach
        reach |= frontier
    for v in range(1 << codim):
        if v not in reach:
            return v
    return None


def verify_candidate(doc: Any) -> tuple[bool, list[str], int]:
    """Check the columns of a parity-check matrix with covering radius at most 2. Returns (ok, errors, n)."""
    if not isinstance(doc, dict):
        return False, ["root must be a JSON object"], 0
    for key, want in (("q", 2), ("codim", CODIM), ("radius", RADIUS)):
        if not _is_strict_int(doc.get(key)) or doc[key] != want:
            return False, [f"{key} must be the exact integer {want}"], 0
    columns = doc.get("columns")
    if not isinstance(columns, list) or not columns:
        return False, ["columns must be a non-empty list of integers"], 0
    if len(columns) >= 1 << CODIM:
        return False, [f"at most {(1 << CODIM) - 1} distinct nonzero columns exist"], 0
    for c in columns:
        if not _is_strict_int(c) or not 1 <= c < 1 << CODIM:
            return False, [f"every column must be an exact integer in 1..{(1 << CODIM) - 1}"], 0
    if len(set(columns)) != len(columns):
        return False, ["columns must be distinct"], 0
    missing = first_uncovered(columns, CODIM, RADIUS)
    if missing is not None:
        return False, [f"vector {missing} of F_2^{CODIM} is not a sum of at most {RADIUS} columns"], 0
    # Every vector is reached, so the columns span F_2^10 and the code has codimension exactly 10.
    return True, [], len(columns)


def beats_baseline(value: int) -> bool:
    return value < BASELINE


def self_test() -> int:
    def fail(msg: str) -> int:
        print(f"SELF-TEST FAILED: {msg}", file=sys.stderr)
        return 1

    baseline, err = _load(BASELINE_PATH)
    if err:
        return fail(err)
    ok, errs, val = verify_candidate(baseline)
    if not ok or val != BASELINE:
        return fail(f"baseline: ok={ok}, val={val}, errs={errs}")
    if beats_baseline(val):
        return fail("baseline counted as an improvement")

    # Small exact cases: the Hamming code (all 7 nonzero columns of F_2^3) has covering radius 1.
    if first_uncovered(list(range(1, 8)), 3, 1) is not None:
        return fail("the [7,4] Hamming code must have covering radius 1")
    if first_uncovered(list(range(1, 7)), 3, 1) != 7 or first_uncovered(list(range(1, 7)), 3, 2) is not None:
        return fail("six columns of F_2^3 must miss the vector 7 at radius 1 and cover at radius 2")
    if first_uncovered([1, 2, 4], 3, 2) != 7 or first_uncovered([1, 2, 4], 3, 3) is not None:
        return fail("the identity columns must need radius 3")

    def clone() -> Any:
        return json.loads(json.dumps(baseline))

    negatives: dict[str, Any] = {}
    # No column of the pinned matrix is redundant.
    for i, c in enumerate(baseline["columns"]):
        doc = clone()
        del doc["columns"][i]
        negatives[f"column {c} removed"] = doc

    doc = clone()
    doc["columns"][0] = doc["columns"][1]
    negatives["duplicate column"] = doc

    doc = clone()
    doc["columns"].append(0)
    negatives["zero column"] = doc

    doc = clone()
    doc["columns"][0] = 1 << CODIM
    negatives["column out of range"] = doc

    doc = clone()
    doc["columns"][0] = True
    negatives["bool as column"] = doc

    doc = clone()
    doc["columns"][0] = 1.0
    negatives["float as column"] = doc

    doc = clone()
    doc["radius"] = 3
    negatives["wrong radius parameter"] = doc

    doc = clone()
    doc["codim"] = 9
    negatives["wrong codimension parameter"] = doc

    negatives["ten unit columns"] = {"q": 2, "codim": CODIM, "radius": RADIUS, "columns": [1 << i for i in range(CODIM)]}
    negatives["columns 1..44"] = {"q": 2, "codim": CODIM, "radius": RADIUS, "columns": list(range(1, 45))}
    negatives["wrong root type"] = [baseline]

    for name, bad in negatives.items():
        if verify_candidate(bad)[0]:
            return fail(f"negative control '{name}' was accepted")

    print(f"OK: baseline with {val} columns verified, {len(negatives)} rejection controls rejected.")
    return 0


def _load(path: Path) -> tuple[Any, str]:
    try:
        if not path.is_file():
            return None, f"{path} is not a regular file"
        if path.stat().st_size > MAX_BYTES:
            return None, f"{path} exceeds {MAX_BYTES} bytes"
        return json.loads(path.read_text(encoding="utf-8")), ""
    except (OSError, ValueError, RecursionError) as exc:
        return None, f"cannot read {path}: {exc}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", nargs="?", type=Path)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument(
        "--require-improvement",
        action="store_true",
        help=f"Fail unless the witness beats the pinned paper baseline {BASELINE}. "
        "scripts/check_witness.py compares with the live record.",
    )
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.candidate is None:
        parser.error("provide a candidate JSON or use --self-test")

    doc, err = _load(args.candidate)
    if err:
        print(f"ERROR: {err}", file=sys.stderr)
        return 1
    ok, errs, val = verify_candidate(doc)
    if not ok:
        for e in errs:
            print(f"ERROR: {e}", file=sys.stderr)
        return 1
    if args.require_improvement and not beats_baseline(val):
        print(f"ERROR: valid witness (value {val}) does not beat the paper baseline {BASELINE}", file=sys.stderr)
        return 1
    print(json.dumps({"verified": True, "metric_value": val}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
