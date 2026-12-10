#!/usr/bin/env python3
"""Exact verifier for permutation arrays M(30, 29) in the Hamming metric.

Verifies a set of permutations of {0, ..., 29} such that every pair of distinct
permutations differs in at least 29 coordinates (agrees in at most 1 coordinate).
Pinned baseline: 176 permutations (arXiv:2612.06826 Table 1).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

BASELINE = 176
N_SYMBOLS = 30
MIN_DIST = 29
MAX_PERMS = N_SYMBOLS * (N_SYMBOLS - 1)  # 870, exact pigeonhole upper bound for M(n, n-1)
MAX_BYTES = 2_000_000
BASELINE_PATH = Path(__file__).resolve().parent / "data" / "baseline_size176.json"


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
    """Check validity of a (30, 29) permutation array. Returns (ok, errors, size)."""
    if not isinstance(doc, dict):
        return False, ["root must be a JSON object"], 0

    n = doc.get("n")
    d = doc.get("d")
    if not _is_strict_int(n) or n != N_SYMBOLS:
        return False, [f"n must be the exact integer {N_SYMBOLS}"], 0
    if not _is_strict_int(d) or d != MIN_DIST:
        return False, [f"d must be the exact integer {MIN_DIST}"], 0

    perms = doc.get("permutations")
    if not isinstance(perms, list) or not perms:
        return False, ["permutations must be a non-empty list"], 0
    if len(perms) > MAX_PERMS:
        return False, [f"at most {MAX_PERMS} permutations allowed (pigeonhole cap)"], 0

    expected_set = set(range(N_SYMBOLS))
    parsed: list[tuple[int, ...]] = []
    seen: set[tuple[int, ...]] = set()

    for idx, p in enumerate(perms):
        if not isinstance(p, list) or len(p) != N_SYMBOLS:
            return False, [f"permutations[{idx}] must be a list of length {N_SYMBOLS}"], 0
        if any(not _is_strict_int(x) for x in p):
            return False, [f"permutations[{idx}] must contain exact integers"], 0
        if set(p) != expected_set:
            return False, [f"permutations[{idx}] is not a permutation of 0..{N_SYMBOLS - 1}"], 0
        tp = tuple(p)
        if tp in seen:
            return False, [f"duplicate permutation at index {idx}"], 0
        seen.add(tp)
        parsed.append(tp)

    # Exact pairwise Hamming distance check (>= MIN_DIST, i.e., <= 1 coordinate agreement).
    m = len(parsed)
    for i in range(m):
        pi = parsed[i]
        for j in range(i + 1, m):
            pj = parsed[j]
            agrees = 0
            for a, b in zip(pi, pj):
                if a == b:
                    agrees += 1
                    if agrees > N_SYMBOLS - MIN_DIST:
                        return (
                            False,
                            [
                                f"permutations[{i}] and permutations[{j}] agree in >= {agrees} "
                                f"positions (Hamming distance < {MIN_DIST})"
                            ],
                            0,
                        )

    return True, [], m


def beats_baseline(value: int) -> bool:
    return value > BASELINE


def self_test() -> int:
    try:
        baseline_doc = json.loads(BASELINE_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"SELF-TEST FAILED (cannot load baseline): {exc}", file=sys.stderr)
        return 1

    ok, errs, val = verify_candidate(baseline_doc)
    if not ok or val != BASELINE:
        print(f"SELF-TEST FAILED (baseline): ok={ok}, val={val}, errs={errs}", file=sys.stderr)
        return 1
    if beats_baseline(val):
        print("SELF-TEST FAILED: baseline counted as an improvement", file=sys.stderr)
        return 1

    bad_dup = json.loads(json.dumps(baseline_doc))
    bad_dup["permutations"].append(list(bad_dup["permutations"][0]))

    bad_close = json.loads(json.dumps(baseline_doc))
    p0 = list(bad_close["permutations"][0])
    p0[0], p0[1] = p0[1], p0[0]  # distance 2 from p0
    bad_close["permutations"].append(p0)

    bad_not_perm = json.loads(json.dumps(baseline_doc))
    bad_not_perm["permutations"][0][0] = bad_not_perm["permutations"][0][1]

    bad_bool = json.loads(json.dumps(baseline_doc))
    bad_bool["permutations"][0] = [False if x == 0 else x for x in bad_bool["permutations"][0]]

    bad_d = json.loads(json.dumps(baseline_doc))
    bad_d["d"] = 28

    negatives = {
        "duplicate permutation": bad_dup,
        "too-close permutation (dist 2)": bad_close,
        "non-bijective row": bad_not_perm,
        "bool as int": bad_bool,
        "wrong distance parameter": bad_d,
        "wrong root type": [baseline_doc],
    }
    for name, doc in negatives.items():
        if verify_candidate(doc)[0]:
            print(f"SELF-TEST FAILED: negative control '{name}' was accepted", file=sys.stderr)
            return 1

    print(f"OK: baseline size {val} verified, {len(negatives) + 1} rejection controls rejected.")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", nargs="?", type=Path)
    p.add_argument("--self-test", action="store_true")
    p.add_argument(
        "--require-improvement",
        action="store_true",
        help="Fail unless the witness beats the pinned paper baseline (size > 176).",
    )
    args = p.parse_args(argv)
    if args.self_test:
        return self_test()
    if args.candidate is None:
        p.error("provide a candidate JSON or use --self-test")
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
        for e in errs:
            print(f"ERROR: {e}", file=sys.stderr)
        return 1
    if args.require_improvement and not beats_baseline(val):
        print(
            f"ERROR: valid witness (size {val}) does not beat the paper baseline {BASELINE}",
            file=sys.stderr,
        )
        return 1
    print(json.dumps({"verified": True, "metric_value": val}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
