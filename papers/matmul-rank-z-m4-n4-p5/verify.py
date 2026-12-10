#!/usr/bin/env python3
"""Exact integer verifier for <4, 4, 5> noncommutative matrix multiplication rank over Z.

Checks exact equality across all 16 x 20 x 20 = 6,400 entries of the tensor of the product
of a 4x4 matrix A and a 4x5 matrix B over Z (no floating-point arithmetic). Pinned
baseline: rank 61 (AlphaEvolve, arXiv:2506.13131, Table 2).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

BASELINE = 61
M, N, P = 4, 4, 5
U_LEN = M * N  # 16, entry A[i][j] at index N*i + j
V_LEN = N * P  # 20, entry B[k][l] at index P*k + l
W_LEN = M * P  # 20, entry C[i][l] at index P*i + l
MAX_BYTES = 5_000_000
MAX_TERMS = 200
MAX_COEFF_ABS = 10**18
BASELINE_PATH = Path(__file__).resolve().parent / "data" / "alphaevolve_rank61.json"


def _is_strict_int(x: Any) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def _check_vec(v: Any, size: int, label: str) -> list[str]:
    if not isinstance(v, list) or len(v) != size:
        return [f"{label} must be a list of {size} exact integers"]
    for idx, x in enumerate(v):
        if not _is_strict_int(x):
            return [f"{label}[{idx}] must be an exact integer (got {type(x).__name__})"]
        if abs(x) > MAX_COEFF_ABS:
            return [f"{label}[{idx}] exceeds magnitude cap {MAX_COEFF_ABS}"]
    return []


def verify_candidate(doc: Any) -> tuple[bool, list[str], int]:
    """Check validity of a <4,4,5> integer bilinear decomposition. Returns (ok, errors, rank)."""
    if not isinstance(doc, dict):
        return False, ["root must be a JSON object"], 0

    fmt = doc.get("format")
    if not isinstance(fmt, list) or fmt != [M, N, P] or any(not _is_strict_int(x) for x in fmt):
        return False, [f"format must be [{M}, {N}, {P}]"], 0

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
        for key, size in (("u", U_LEN), ("v", V_LEN), ("w", W_LEN)):
            errs = _check_vec(term.get(key), size, f"terms[{t_idx}].{key}")
            if errs:
                return False, errs, 0
        parsed.append((term["u"], term["v"], term["w"]))

    # Verify the exact tensor identity
    #   sum_t u_t[i,j] * v_t[k,l] * w_t[a,b] == delta(i,a) * delta(j,k) * delta(l,b)
    # i.e. C[i][l] = sum_t w_t[i,l] * (sum u_t[i',j] A[i'][j]) * (sum v_t[k,l'] B[k][l']).
    for a_idx in range(U_LEN):
        i, j = divmod(a_idx, N)
        for b_idx in range(V_LEN):
            k, l = divmod(b_idx, P)
            expected_c = (i * P + l) if j == k else -1
            for c_idx in range(W_LEN):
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
                            f"tensor mismatch at A[{i},{j}]*B[{k},{l}] -> C[{c_idx // P},{c_idx % P}]: "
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
    except (OSError, ValueError, RecursionError) as exc:
        print(f"SELF-TEST FAILED (cannot load baseline): {exc}", file=sys.stderr)
        return 1

    ok, errs, val = verify_candidate(baseline_doc)
    if not ok or val != BASELINE:
        print(f"SELF-TEST FAILED (baseline): ok={ok}, val={val}, errs={errs}", file=sys.stderr)
        return 1
    if beats_baseline(val):
        print("SELF-TEST FAILED: baseline counted as an improvement", file=sys.stderr)
        return 1

    def clone() -> Any:
        return json.loads(json.dumps(baseline_doc))

    # Negative controls
    bad_drop = clone()
    bad_drop["terms"] = bad_drop["terms"][:-1]
    bad_drop["rank"] = len(bad_drop["terms"])

    bad_bool = clone()
    bad_bool["terms"][0]["u"][0] = True

    bad_float = clone()
    bad_float["terms"][0]["u"][0] = 0.0

    bad_ring = clone()
    bad_ring["ring"] = "F2"

    bad_rank_mismatch = clone()
    bad_rank_mismatch["rank"] = 60

    bad_format = clone()
    bad_format["format"] = [4, 5, 4]

    # w given for the transposed product C^T (index M*l + i), a common catalogue convention
    bad_transposed = clone()
    for term in bad_transposed["terms"]:
        w = term["w"]
        term["w"] = [w[P * i + l] for l in range(P) for i in range(M)]

    bad_sign = clone()
    bad_sign["terms"][0]["w"] = [-x for x in bad_sign["terms"][0]["w"]]

    negatives = {
        "dropped term": bad_drop,
        "bool as int": bad_bool,
        "float coeff": bad_float,
        "wrong ring F2": bad_ring,
        "rank field mismatch": bad_rank_mismatch,
        "wrong format": bad_format,
        "transposed output convention": bad_transposed,
        "sign flipped in one term": bad_sign,
        "wrong root type": [baseline_doc],
    }
    for name, doc in negatives.items():
        if verify_candidate(doc)[0]:
            print(f"SELF-TEST FAILED: negative control '{name}' was accepted", file=sys.stderr)
            return 1

    print(f"OK: baseline rank {val} verified, {len(negatives)} rejection controls rejected.")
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
        print(f"ERROR: valid witness (rank {val}) does not beat the paper baseline {BASELINE}", file=sys.stderr)
        return 1

    print(json.dumps({"verified": True, "metric_value": val}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
