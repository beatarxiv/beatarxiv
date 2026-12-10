#!/usr/bin/env python3
"""Exact verifier for Zarankiewicz number z(13, 19; 3, 3) (baseline 118 from arXiv:2608.26603)."""
from __future__ import annotations

import argparse
import itertools
import json
import sys
from pathlib import Path
from typing import Any

ROWS = 13
COLS = 19
FORBIDDEN_S = 3
FORBIDDEN_T = 3
BASELINE = 118
MAX_BYTES = 1_000_000
BASELINE_FILE = Path(__file__).resolve().parent / "data" / "saurabh_2026_z_13_19_118.json"


def _is_strict_int(x: Any) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def _no_dup_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k, v in pairs:
        if k in out:
            raise ValueError(f"duplicate JSON key {k!r}")
        out[k] = v
    return out


def _no_nonfinite(token: str) -> Any:
    raise ValueError(f"non-finite JSON constant {token!r} is not allowed")


def verify_candidate(doc: Any) -> tuple[bool, list[str], int]:
    """Validate a 13x19 K_{3,3}-free binary matrix. Returns (ok, errors, ones_count)."""
    if not isinstance(doc, dict):
        return False, ["root must be a JSON object"], 0

    for key, expected in (("m", ROWS), ("n", COLS), ("s", FORBIDDEN_S), ("t", FORBIDDEN_T)):
        val = doc.get(key)
        if not _is_strict_int(val) or val != expected:
            return False, [f"{key} must be exact integer {expected}"], 0

    matrix = doc.get("matrix")
    if not isinstance(matrix, list) or len(matrix) != ROWS:
        return False, [f"matrix must be a list of {ROWS} rows"], 0

    row_masks: list[int] = []
    ones = 0
    for r_idx, row in enumerate(matrix):
        if not isinstance(row, list) or len(row) != COLS:
            return False, [f"row {r_idx} must be a list of length {COLS}"], 0
        mask = 0
        for c_idx, cell in enumerate(row):
            if not _is_strict_int(cell) or cell not in (0, 1):
                return False, [f"matrix[{r_idx}][{c_idx}] must be exact integer 0 or 1"], 0
            if cell == 1:
                mask |= 1 << c_idx
                ones += 1
        row_masks.append(mask)

    for r1, r2, r3 in itertools.combinations(range(ROWS), FORBIDDEN_S):
        common = row_masks[r1] & row_masks[r2] & row_masks[r3]
        if common.bit_count() >= FORBIDDEN_T:
            cols = [c for c in range(COLS) if (common >> c) & 1][:FORBIDDEN_T]
            return False, [f"forbidden K_{{3,3}} found at rows {(r1, r2, r3)}, cols {tuple(cols)}"], 0

    return True, [], ones


def beats_baseline(value: int) -> bool:
    return value > BASELINE


def self_test() -> int:
    try:
        baseline_doc = json.loads(BASELINE_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"SELF-TEST FAILED: cannot load baseline {BASELINE_FILE}: {exc}", file=sys.stderr)
        return 1

    ok, errs, val = verify_candidate(baseline_doc)
    if not ok or val != BASELINE:
        print(f"SELF-TEST FAILED (baseline): ok={ok} val={val} errs={errs}", file=sys.stderr)
        return 1

    if beats_baseline(val):
        print("SELF-TEST FAILED: baseline counted as an improvement", file=sys.stderr)
        return 1

    # Negative control 1: inject a 3x3 all-ones submatrix
    bad_k33 = [list(r) for r in baseline_doc["matrix"]]
    for r in range(3):
        for c in range(3):
            bad_k33[r][c] = 1
    # Negative control 2: bool-as-int entry
    bad_bool = [list(r) for r in baseline_doc["matrix"]]
    bad_bool[0][0] = True
    # Negative control 3: wrong entry value (2)
    bad_val = [list(r) for r in baseline_doc["matrix"]]
    bad_val[0][0] = 2
    # Negative control 4: wrong shape
    bad_shape = [list(r) for r in baseline_doc["matrix"][:-1]]

    negatives = {
        "contains K_{3,3}": {"m": ROWS, "n": COLS, "s": FORBIDDEN_S, "t": FORBIDDEN_T, "matrix": bad_k33},
        "bool as int": {"m": ROWS, "n": COLS, "s": FORBIDDEN_S, "t": FORBIDDEN_T, "matrix": bad_bool},
        "non-binary entry": {"m": ROWS, "n": COLS, "s": FORBIDDEN_S, "t": FORBIDDEN_T, "matrix": bad_val},
        "wrong row count": {"m": ROWS, "n": COLS, "s": FORBIDDEN_S, "t": FORBIDDEN_T, "matrix": bad_shape},
        "wrong root type": [baseline_doc],
    }
    for name, doc in negatives.items():
        if verify_candidate(doc)[0]:
            print(f"SELF-TEST FAILED: negative control '{name}' was accepted", file=sys.stderr)
            return 1

    print(f"OK: baseline z(13,19;3,3) >= {val} verified, {len(negatives) + 1} rejection controls rejected.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", nargs="?", type=Path)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument(
        "--require-improvement",
        action="store_true",
        help="Fail unless the witness beats the pinned paper baseline.",
    )
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.candidate is None:
        parser.error("provide a candidate JSON or use --self-test")

    try:
        if not args.candidate.is_file():
            print(f"ERROR: {args.candidate} is not a regular file", file=sys.stderr)
            return 1
        if args.candidate.stat().st_size > MAX_BYTES:
            print(f"ERROR: {args.candidate} exceeds {MAX_BYTES} bytes", file=sys.stderr)
            return 1
        doc = json.loads(
            args.candidate.read_text(encoding="utf-8"),
            object_pairs_hook=_no_dup_pairs,
            parse_constant=_no_nonfinite,
        )
    except (OSError, ValueError, UnicodeDecodeError, RecursionError) as exc:
        print(f"ERROR: cannot read {args.candidate}: {exc}", file=sys.stderr)
        return 1

    ok, errs, val = verify_candidate(doc)
    if not ok:
        for err in errs:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1

    if args.require_improvement and not beats_baseline(val):
        print(f"ERROR: valid witness ({val}) does not beat the paper baseline {BASELINE}", file=sys.stderr)
        return 1

    print(json.dumps({"verified": True, "metric_value": val}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
