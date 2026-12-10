#!/usr/bin/env python3
"""Exact verifier for large Sidon sets in F_2^17.

A Sidon set in F_2^t is a set S of vectors such that the sums a + b of two distinct elements
of S are pairwise different (equivalently, no four distinct elements sum to zero). A witness
lists the vectors as integers below 2^17 (addition is bitwise XOR); it is accepted when the
points are distinct and all pairwise XORs are distinct. metric_value is the number of points,
so larger is better. Pinned baseline: 279 points, built from the recipe of Theorem 5.6 of
arXiv:2501.11184.

Zero third-party dependencies, integer arithmetic only. Never relies on `assert`, so the
rejection controls stay active under `python -O`.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

T = 17
BASELINE = 279
MAX_POINTS = 1024  # more than the published upper bound 510, so the cap never binds on a valid set
MAX_BYTES = 2_000_000
BASELINE_PATH = Path(__file__).resolve().parent / "data" / "thornburgh_thm56_t17_size279.json"


def _is_strict_int(x: Any) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def first_collision(points: list[int]) -> tuple[int, int, int, int] | None:
    """Return (a, b, c, d) with {a, b} != {c, d} and a ^ b == c ^ d, or None for a Sidon set."""
    seen: dict[int, tuple[int, int]] = {}
    for i, a in enumerate(points):
        for b in points[:i]:
            s = a ^ b
            if s in seen:
                c, d = seen[s]
                return a, b, c, d
            seen[s] = (a, b)
    return None


def verify_candidate(doc: Any) -> tuple[bool, list[str], int]:
    """Check a Sidon set in F_2^17. Returns (ok, errors, number of points)."""
    if not isinstance(doc, dict):
        return False, ["root must be a JSON object"], 0
    if not _is_strict_int(doc.get("t")) or doc["t"] != T:
        return False, [f"t must be the exact integer {T}"], 0
    points = doc.get("points")
    if not isinstance(points, list) or not points:
        return False, ["points must be a non-empty list of integers"], 0
    if len(points) > MAX_POINTS:
        return False, [f"at most {MAX_POINTS} points are accepted (above the known upper bound)"], 0
    for p in points:
        if not _is_strict_int(p) or not 0 <= p < 1 << T:
            return False, [f"every point must be an exact integer in 0..{(1 << T) - 1}"], 0
    if len(set(points)) != len(points):
        return False, ["points must be distinct"], 0
    hit = first_collision(points)
    if hit is not None:
        a, b, c, d = hit
        return False, [f"{a} ^ {b} == {c} ^ {d}: two different pairs have the same sum"], 0
    return True, [], len(points)


def beats_baseline(value: int) -> bool:
    return value > BASELINE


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

    # Small exact cases.
    if first_collision([0, 1, 2, 4, 8, 15]) is not None:
        return fail("{0, 1, 2, 4, 8, 15} is a Sidon set in F_2^4")
    if first_collision([0, 1, 2, 3]) is None or first_collision([1, 2, 4, 7]) is None:
        return fail("four points that sum to zero are not a Sidon set")

    def clone() -> Any:
        return json.loads(json.dumps(baseline))

    pts = baseline["points"]
    present = set(pts)
    negatives: dict[str, Any] = {}

    # The pinned set is maximal: adding any further point of F_2^17 creates a repeated sum.
    # Three sample extensions are checked here (the full maximality check is in the README).
    added = 0
    for x in range(1 << T):
        if x not in present:
            doc = clone()
            doc["points"].append(x)
            negatives[f"extra point {x}"] = doc
            added += 1
            if added == 3:
                break

    doc = clone()
    doc["points"][0] = pts[1] ^ pts[2] ^ pts[3]
    negatives["point replaced by the sum of three others"] = doc

    doc = clone()
    doc["points"].append(pts[0])
    negatives["duplicate point"] = doc

    doc = clone()
    doc["points"][0] = 1 << T
    negatives["point out of range"] = doc

    doc = clone()
    doc["points"][0] = -1
    negatives["negative point"] = doc

    doc = clone()
    doc["points"][0] = True
    negatives["bool as point"] = doc

    doc = clone()
    doc["points"][0] = float(pts[0])
    negatives["float as point"] = doc

    doc = clone()
    doc["points"][0] = str(pts[0])
    negatives["string as point"] = doc

    doc = clone()
    doc["t"] = 18
    negatives["wrong dimension parameter"] = doc

    negatives["too many points"] = {"t": T, "points": list(range(MAX_POINTS + 1))}
    negatives["empty set"] = {"t": T, "points": []}
    negatives["wrong root type"] = [baseline]

    for name, bad in negatives.items():
        if verify_candidate(bad)[0]:
            return fail(f"negative control '{name}' was accepted")

    print(f"OK: baseline with {val} points verified, {len(negatives)} rejection controls rejected.")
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
