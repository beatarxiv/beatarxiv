#!/usr/bin/env python3
"""Exact verifier for weakly sum-free 5-colorings of {1, ..., n} (weak Schur number WS(5)).

A set is weakly sum-free when it contains no x, y, z with x < y and x + y = z. Unlike the
ordinary Schur condition, a set may contain both x and 2x. A valid partition of {1, ..., n}
into 5 weakly sum-free sets proves WS(5) >= n. Pinned baseline: n = 207 (arXiv:2611.22032,
Proposition 1; the pinned partition is F. Rowley's, from OEIS A072842).

Zero third-party dependencies. Never relies on `assert`, so the rejection controls stay
active under `python -O`.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

BASELINE = 207
COLORS = 5
MAX_N = 5_000
MAX_BYTES = 2_000_000
BASELINE_PATH = Path(__file__).resolve().parent / "data" / "rowley_2025_ws5_207.json"


def _is_strict_int(x: Any) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def verify_candidate(doc: Any) -> tuple[bool, list[str], int]:
    """Check a partition of {1..n} into 5 weakly sum-free sets. Returns (ok, errors, n)."""
    if not isinstance(doc, dict):
        return False, ["root must be a JSON object"], 0

    k = doc.get("k")
    if not _is_strict_int(k) or k != COLORS:
        return False, [f"k must be the exact integer {COLORS}"], 0
    n = doc.get("n")
    if not _is_strict_int(n) or n < 1:
        return False, ["n must be a positive exact integer"], 0
    if n > MAX_N:
        return False, [f"n must be at most {MAX_N} (resource cap)"], 0

    colors = doc.get("colors")
    if not isinstance(colors, list) or len(colors) != COLORS:
        return False, [f"colors must be a list of {COLORS} lists"], 0
    if any(not isinstance(bucket, list) for bucket in colors):
        return False, ["every entry of colors must be a list of integers"], 0
    if sum(len(bucket) for bucket in colors) != n:
        return False, [f"the {COLORS} lists must hold exactly n = {n} integers in total"], 0

    owner = [0] * (n + 1)  # owner[x] = 1-based color of x, 0 while unassigned
    for ci, bucket in enumerate(colors, start=1):
        for x in bucket:
            if not _is_strict_int(x):
                return False, [f"colors[{ci - 1}] must contain exact integers"], 0
            if x < 1 or x > n:
                return False, [f"colors[{ci - 1}]: element {x} is outside 1..{n}"], 0
            if owner[x]:
                return False, [f"element {x} appears more than once"], 0
            owner[x] = ci
    # n distinct elements of 1..n were placed, so every integer of 1..n has exactly one color.

    for ci, bucket in enumerate(colors, start=1):
        members = sorted(bucket)
        for i, x in enumerate(members):
            for y in members[i + 1:]:
                z = x + y
                if z > n:
                    break
                if owner[z] == ci:
                    return False, [f"color {ci} is not weakly sum-free: {x} + {y} = {z}"], 0

    return True, [], n


def beats_baseline(value: int) -> bool:
    return value > BASELINE


def self_test() -> int:
    try:
        baseline = json.loads(BASELINE_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError) as exc:
        print(f"SELF-TEST FAILED (cannot load baseline): {exc}", file=sys.stderr)
        return 1
    ok, errs, val = verify_candidate(baseline)
    if not ok or val != BASELINE:
        print(f"SELF-TEST FAILED (baseline): ok={ok}, val={val}, errs={errs}", file=sys.stderr)
        return 1
    if beats_baseline(val):
        print("SELF-TEST FAILED: baseline counted as an improvement", file=sys.stderr)
        return 1

    def clone() -> Any:
        return json.loads(json.dumps(baseline))

    negatives: dict[str, Any] = {}
    # 208 cannot join any class of the pinned partition
    for ci in range(COLORS):
        doc = clone()
        doc["n"] = BASELINE + 1
        doc["colors"][ci].append(BASELINE + 1)
        negatives[f"208 appended to color {ci + 1}"] = doc

    doc = clone()
    doc["n"] = BASELINE + 1
    negatives["n overstated"] = doc

    doc = clone()
    doc["colors"][0].remove(1)
    negatives["missing integer"] = doc

    doc = clone()
    doc["colors"][0].remove(1)
    doc["colors"][1].append(3)
    negatives["one integer missing, another twice"] = doc

    doc = clone()
    doc["colors"][0][0] = True
    negatives["bool as integer"] = doc

    doc = clone()
    doc["k"] = 6
    doc["colors"].append([])
    negatives["six colors"] = doc

    negatives["x + y = z with x < y"] = {"k": 5, "n": 3, "colors": [[1, 2, 3], [], [], [], []]}
    negatives["wrong root type"] = [baseline]

    for name, bad in negatives.items():
        if verify_candidate(bad)[0]:
            print(f"SELF-TEST FAILED: negative control '{name}' was accepted", file=sys.stderr)
            return 1

    # The weak condition allows x + x = 2x: {1, 2} is weakly sum-free.
    ok, errs, small = verify_candidate({"k": 5, "n": 2, "colors": [[1, 2], [], [], [], []]})
    if not ok or small != 2:
        print(f"SELF-TEST FAILED: 1 + 1 = 2 must be allowed: {errs}", file=sys.stderr)
        return 1

    print(f"OK: baseline n = {val} verified, {len(negatives)} rejection controls rejected.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", nargs="?", type=Path)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument(
        "--require-improvement",
        action="store_true",
        help="Fail unless n beats the pinned paper baseline 207. scripts/check_witness.py compares with the live record.",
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
        doc = json.loads(args.candidate.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError) as exc:
        print(f"ERROR: cannot read {args.candidate}: {exc}", file=sys.stderr)
        return 1

    ok, errs, val = verify_candidate(doc)
    if not ok:
        for err in errs:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1

    if args.require_improvement and not beats_baseline(val):
        print(f"ERROR: valid witness (n = {val}) does not beat the paper baseline {BASELINE}", file=sys.stderr)
        return 1

    print(json.dumps({"verified": True, "metric_value": val}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
