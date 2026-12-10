#!/usr/bin/env python3
"""Exact integer verifier for <3, 3, 3> noncommutative matrix multiplication rank over Z.

Checks exact equality across all 9 x 9 x 9 = 729 entries of the 3x3 matrix multiplication
tensor over Z (no floating-point arithmetic). Pinned baseline: rank 23 (Laderman 1976;
recent flip-graph anchor arXiv:2510.19787).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

BASELINE = 23
DIM = 3
VEC_LEN = DIM * DIM  # 9
MAX_BYTES = 5_000_000
MAX_TERMS = 100
MAX_COEFF_ABS = 10**18
BASELINE_PATH = Path(__file__).resolve().parent / "data" / "baseline_rank23.json"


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


def _check_vec(v: Any, label: str) -> list[str]:
    if not isinstance(v, list) or len(v) != VEC_LEN:
        return [f"{label} must be a list of {VEC_LEN} exact integers"]
    for idx, x in enumerate(v):
        if not _is_strict_int(x):
            return [f"{label}[{idx}] must be an exact integer (got {type(x).__name__})"]
        if abs(x) > MAX_COEFF_ABS:
            return [f"{label}[{idx}] exceeds magnitude cap {MAX_COEFF_ABS}"]
    return []


def verify_candidate(doc: Any) -> tuple[bool, list[str], int]:
    """Check validity of a <3,3,3> integer bilinear decomposition. Returns (ok, errors, rank)."""
    if not isinstance(doc, dict):
        return False, ["root must be a JSON object"], 0

    fmt = doc.get("format")
    if fmt != [DIM, DIM, DIM] or any(not _is_strict_int(x) for x in fmt):
        return False, [f"format must be [{DIM}, {DIM}, {DIM}]"], 0

    ring = doc.get("ring")
    if ring != "Z":
        return False, ["ring must be 'Z'"], 0

    terms = doc.get("terms")
    if not isinstance(terms, list) or not terms:
        return False, ["terms must be a non-empty list"], 0
    if len(terms) > MAX_TERMS:
        return False, [f"at most {MAX_TERMS} terms allowed (resource cap)"], 0

    rank_field = doc.get("rank")
    if rank_field is not None:
        if not _is_strict_int(rank_field) or rank_field != len(terms):
            return False, ["rank field must match len(terms) as an exact integer"], 0

    parsed: list[tuple[list[int], list[int], list[int]]] = []
    for t_idx, term in enumerate(terms):
        if not isinstance(term, dict):
            return False, [f"terms[{t_idx}] must be a JSON object"], 0
        for key in ("u", "v", "w"):
            errs = _check_vec(term.get(key), f"terms[{t_idx}].{key}")
            if errs:
                return False, errs, 0
        parsed.append((term["u"], term["v"], term["w"]))

    # Verify exact tensor identity:
    # sum_t u_t[i,j] * v_t[k,l] * w_t[p,q] == delta(i,p) * delta(j,k) * delta(l,q)
    # where index (r, c) maps to 3*r + c.
    for a_idx in range(VEC_LEN):
        i, j = divmod(a_idx, DIM)
        for b_idx in range(VEC_LEN):
            k, l = divmod(b_idx, DIM)
            expected_c = (i * DIM + l) if j == k else -1
            for c_idx in range(VEC_LEN):
                total = 0
                for u, v, w in parsed:
                    ua = u[a_idx]
                    if ua == 0:
                        continue
                    vb = v[b_idx]
                    if vb == 0:
                        continue
                    wc = w[c_idx]
                    if wc == 0:
                        continue
                    total += ua * vb * wc
                want = 1 if c_idx == expected_c else 0
                if total != want:
                    return (
                        False,
                        [
                            f"tensor mismatch at A[{i},{j}]*B[{k},{l}] -> C[{c_idx // DIM},{c_idx % DIM}]: "
                            f"got {total}, expected {want}"
                        ],
                        0,
                    )

    return True, [], len(parsed)


def beats_baseline(value: int) -> bool:
    return value < BASELINE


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

    # Negative controls
    bad_drop = json.loads(json.dumps(baseline_doc))
    bad_drop["terms"] = bad_drop["terms"][:-1]
    bad_drop["rank"] = len(bad_drop["terms"])

    bad_bool = json.loads(json.dumps(baseline_doc))
    bad_bool["terms"][0]["u"][0] = True

    bad_float = json.loads(json.dumps(baseline_doc))
    bad_float["terms"][0]["u"][0] = 0.0

    bad_ring = json.loads(json.dumps(baseline_doc))
    bad_ring["ring"] = "F2"

    bad_rank_mismatch = json.loads(json.dumps(baseline_doc))
    bad_rank_mismatch["rank"] = 22

    negatives = {
        "dropped term": bad_drop,
        "bool as int": bad_bool,
        "float coeff": bad_float,
        "wrong ring F2": bad_ring,
        "rank field mismatch": bad_rank_mismatch,
        "wrong root type": [baseline_doc],
    }
    for name, doc in negatives.items():
        if verify_candidate(doc)[0]:
            print(f"SELF-TEST FAILED: negative control '{name}' was accepted", file=sys.stderr)
            return 1

    print(f"OK: baseline rank {val} verified, {len(negatives) + 1} rejection controls rejected.")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", nargs="?", type=Path)
    p.add_argument("--self-test", action="store_true")
    p.add_argument(
        "--require-improvement",
        action="store_true",
        help="Fail unless the witness beats the pinned paper baseline (rank < 23).",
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
            f"ERROR: valid witness (rank {val}) does not beat the paper baseline {BASELINE}",
            file=sys.stderr,
        )
        return 1
    print(json.dumps({"verified": True, "metric_value": val}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
