#!/usr/bin/env python3
"""Exact verifier for van der Waerden number W(8, 3) (baseline 523 from arXiv:2611.22205)."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

COLORS = 8
AP_LEN = 3
BASELINE = 523  # W(8, 3) >= 523 from a valid 8-coloring of {1, ..., 522}
MAX_BYTES = 2_000_000
MAX_N = 100_000
BASELINE_FILE = Path(__file__).resolve().parent / "data" / "mouhib_2026_w8_3_522.json"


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
    """Validate an 8-coloring of {1, ..., n} with no monochromatic 3-AP. Returns (ok, errors, n + 1)."""
    if not isinstance(doc, dict):
        return False, ["root must be a JSON object"], 0

    r = doc.get("r")
    k = doc.get("k")
    n = doc.get("n")
    if not _is_strict_int(r) or r != COLORS:
        return False, [f"r must be exact integer {COLORS}"], 0
    if not _is_strict_int(k) or k != AP_LEN:
        return False, [f"k must be exact integer {AP_LEN}"], 0
    if not _is_strict_int(n) or n < 1 or n > MAX_N:
        return False, [f"n must be an exact integer in 1..{MAX_N}"], 0

    coloring = doc.get("coloring")
    if not isinstance(coloring, list) or len(coloring) != n:
        return False, [f"coloring must be a list of length {n}"], 0

    for idx, c in enumerate(coloring):
        if not _is_strict_int(c) or c < 0 or c >= COLORS:
            return False, [f"coloring[{idx}] must be an exact integer in 0..{COLORS - 1}"], 0

    # Check all 3-term arithmetic progressions (i - d, i, i + d)
    for mid in range(1, n - 1):
        c_mid = coloring[mid]
        max_d = mid if mid < n - 1 - mid else n - 1 - mid
        for d in range(1, max_d + 1):
            if coloring[mid - d] == c_mid and coloring[mid + d] == c_mid:
                return (
                    False,
                    [
                        f"monochromatic 3-AP of color {c_mid} at 1-based positions "
                        f"({mid - d + 1}, {mid + 1}, {mid + d + 1})"
                    ],
                    0,
                )

    return True, [], n + 1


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

    base_col = list(baseline_doc["coloring"])
    # Negative control 1: force a monochromatic 3-AP at indices 0, 1, 2
    bad_ap = list(base_col)
    bad_ap[0] = bad_ap[1] = bad_ap[2] = 0
    # Negative control 2: out-of-range color 8 (9th color)
    bad_color = list(base_col)
    bad_color[0] = 8
    # Negative control 3: bool-as-int
    bad_bool = list(base_col)
    bad_bool[0] = True
    # Negative control 4: n mismatch
    bad_len = list(base_col)

    negatives = {
        "monochromatic 3-AP": {"r": COLORS, "k": AP_LEN, "n": len(bad_ap), "coloring": bad_ap},
        "color out of range": {"r": COLORS, "k": AP_LEN, "n": len(bad_color), "coloring": bad_color},
        "bool as int": {"r": COLORS, "k": AP_LEN, "n": len(bad_bool), "coloring": bad_bool},
        "n mismatch": {"r": COLORS, "k": AP_LEN, "n": len(bad_len) + 1, "coloring": bad_len},
        "wrong root type": base_col,
    }
    for name, doc in negatives.items():
        if verify_candidate(doc)[0]:
            print(f"SELF-TEST FAILED: negative control '{name}' was accepted", file=sys.stderr)
            return 1

    print(f"OK: baseline W(8,3) >= {val} verified, {len(negatives) + 1} rejection controls rejected.")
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
