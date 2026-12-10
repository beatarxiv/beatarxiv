#!/usr/bin/env python3
"""Exact verifier for linear [85, 6] codes over GF(8) with large minimum distance.

GF(8) is F_2[w] / (w^3 + w + 1); the element b0 + b1*w + b2*w^2 is written as the integer
b0 + 2*b1 + 4*b2, so addition is bitwise XOR and 2 stands for w. A witness gives 6 generator
rows of 85 such integers. It is accepted when the rows are linearly independent over GF(8);
metric_value is then the minimum Hamming weight over all 8^6 - 1 nonzero codewords, computed
by full enumeration, so larger is better. Pinned baseline: minimum distance 67
(arXiv:2611.14433, Theorem 1).

Zero third-party dependencies, integer arithmetic only. Never relies on `assert`, so the
rejection controls stay active under `python -O`.
"""
from __future__ import annotations

import argparse
import itertools
import json
import sys
from pathlib import Path
from typing import Any

Q = 8
N = 85
K = 6
BASELINE = 67
BASELINE_MIN_WEIGHT_WORDS = 4998
MAX_BYTES = 1_000_000
BASELINE_PATH = Path(__file__).resolve().parent / "data" / "cochinescu_2026_q8_n85_k6_d67.json"


def _is_strict_int(x: Any) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def gf8_mul(a: int, b: int) -> int:
    """Product in GF(8) = F_2[w] / (w^3 + w + 1), elements as 3-bit integers."""
    r = 0
    for i in range(3):
        if (b >> i) & 1:
            r ^= a << i
    for i in (4, 3):
        if (r >> i) & 1:
            r ^= 0b1011 << (i - 3)
    return r


def min_weight(rows: list[list[int]], n: int) -> tuple[int, int]:
    """Return (minimum weight, number of words of that weight) over all nonzero messages.

    A message that maps to the zero word gives minimum weight 0, so dependent rows are caught.
    Codewords are packed three bits per coordinate; the weight is the number of nonzero triples.
    """
    low = sum(1 << (3 * j) for j in range(n))
    scaled = []
    for row in rows:
        per_scalar = []
        for s in range(Q):
            v = 0
            for j, x in enumerate(row):
                v |= gf8_mul(s, x) << (3 * j)
            per_scalar.append(v)
        scaled.append(per_scalar)
    best = n + 1
    count = 0
    partial_lists = [[0]]
    # Build the codewords level by level over the first k - 1 rows, then scan the last row.
    for per_scalar in scaled[:-1]:
        partial_lists.append([p ^ v for p in partial_lists[-1] for v in per_scalar])
    last = scaled[-1]
    first = True
    for p in partial_lists[-1]:
        for v in last:
            word = p ^ v
            if first:
                first = False  # the all-zero message
                continue
            w = ((word | (word >> 1) | (word >> 2)) & low).bit_count()
            if w < best:
                best, count = w, 1
            elif w == best:
                count += 1
    return best, count


def _parse(doc: Any) -> tuple[str, list[list[int]]]:
    if not isinstance(doc, dict):
        return "root must be a JSON object", []
    for key, want in (("q", Q), ("n", N), ("k", K)):
        if not _is_strict_int(doc.get(key)) or doc[key] != want:
            return f"{key} must be the exact integer {want}", []
    raw = doc.get("generator")
    if not isinstance(raw, list) or len(raw) != K:
        return f"generator must be a list of exactly {K} rows", []
    for r in raw:
        if not isinstance(r, list) or len(r) != N:
            return f"every row must be a list of exactly {N} field elements", []
        if any(not _is_strict_int(x) or not 0 <= x < Q for x in r):
            return f"every entry must be an exact integer in 0..{Q - 1}", []
    return "", raw


def verify_candidate(doc: Any) -> tuple[bool, list[str], int]:
    """Check a [85, 6] generator matrix over GF(8). Returns (ok, errors, minimum distance)."""
    err, rows = _parse(doc)
    if err:
        return False, [err], 0
    d, _ = min_weight(rows, N)
    if d == 0:
        return False, [f"the {K} rows must be linearly independent over GF(8)"], 0
    return True, [], d


def beats_baseline(value: int) -> bool:
    return value > BASELINE


def self_test() -> int:
    def fail(msg: str) -> int:
        print(f"SELF-TEST FAILED: {msg}", file=sys.stderr)
        return 1

    # Field checks: w^3 = w + 1, w has order 7, multiplication is commutative, associative and distributive.
    if gf8_mul(2, 4) != 3 or gf8_mul(4, 4) != 6 or gf8_mul(7, 7) != 3:
        return fail("GF(8) products w*w^2, w^2*w^2 or (1+w+w^2)^2 are wrong")
    powers = [1]
    for _ in range(7):
        powers.append(gf8_mul(powers[-1], 2))
    if powers != [1, 2, 4, 3, 6, 7, 5, 1]:
        return fail("powers of w are wrong")
    for a, b, c in itertools.product(range(Q), repeat=3):
        if gf8_mul(a, b) != gf8_mul(b, a) or gf8_mul(gf8_mul(a, b), c) != gf8_mul(a, gf8_mul(b, c)):
            return fail("GF(8) multiplication is not commutative and associative")
        if gf8_mul(a, b ^ c) != gf8_mul(a, b) ^ gf8_mul(a, c):
            return fail("GF(8) multiplication does not distribute over addition")
    if any(gf8_mul(a, b) == 0 for a in range(1, Q) for b in range(1, Q)) or any(gf8_mul(1, a) != a for a in range(Q)):
        return fail("GF(8) has zero divisors or a wrong identity")

    # Small exact case: the [7, 3, 5] Reed-Solomon code over GF(8) is MDS with 147 words of weight 5.
    rs = [[powers[(i * j) % 7] for i in range(7)] for j in range(3)]
    if min_weight(rs, 7) != (5, 147):
        return fail("the [7,3] Reed-Solomon code must have minimum distance 5 with 147 minimum words")
    if min_weight(rs + [[x ^ y for x, y in zip(rs[0], rs[1])]], 7)[0] != 0:
        return fail("dependent rows must give minimum weight 0")
    if min_weight([[1, 0, 0], [0, 1, 0], [0, 0, 1]], 3) != (1, 21):
        return fail("the full space GF(8)^3 must have 21 words of weight 1")

    baseline, err = _load(BASELINE_PATH)
    if err:
        return fail(err)
    ok, errs, val = verify_candidate(baseline)
    if not ok or val != BASELINE:
        return fail(f"baseline: ok={ok}, val={val}, errs={errs}")
    if min_weight(baseline["generator"], N) != (BASELINE, BASELINE_MIN_WEIGHT_WORDS):
        return fail(f"the baseline must have {BASELINE_MIN_WEIGHT_WORDS} words of weight {BASELINE}")
    if beats_baseline(val):
        return fail("baseline counted as an improvement")

    def clone() -> Any:
        return json.loads(json.dumps(baseline))

    negatives: dict[str, Any] = {}
    doc = clone()
    doc["generator"][0] = list(doc["generator"][1])
    negatives["repeated row"] = doc

    doc = clone()
    g = doc["generator"]
    g[0] = [gf8_mul(3, x) ^ gf8_mul(5, y) for x, y in zip(g[1], g[2])]
    negatives["row that is a GF(8) combination of two others"] = doc

    doc = clone()
    doc["generator"][0] = [0] * N
    negatives["zero row"] = doc

    doc = clone()
    doc["generator"].pop()
    negatives["only 5 rows"] = doc

    doc = clone()
    doc["generator"].append([1] * N)
    negatives["7 rows"] = doc

    doc = clone()
    doc["generator"][0].append(1)
    negatives["row too long"] = doc

    doc = clone()
    doc["generator"][0].pop()
    negatives["row too short"] = doc

    doc = clone()
    doc["generator"][0][0] = 8
    negatives["entry out of range"] = doc

    doc = clone()
    doc["generator"][0][0] = True
    negatives["bool as entry"] = doc

    doc = clone()
    doc["generator"][0][0] = 1.0
    negatives["float as entry"] = doc

    doc = clone()
    doc["generator"][0] = "".join(str(x) for x in doc["generator"][0])
    negatives["string as row"] = doc

    doc = clone()
    doc["n"] = 84
    negatives["wrong length parameter"] = doc

    doc = clone()
    doc["q"] = 9
    negatives["wrong field parameter"] = doc

    negatives["wrong root type"] = [baseline]

    for name, bad in negatives.items():
        if verify_candidate(bad)[0]:
            return fail(f"negative control '{name}' was accepted")

    print(
        f"OK: baseline with minimum distance {val} verified ({BASELINE_MIN_WEIGHT_WORDS} words of that weight), "
        f"field and small-code checks passed, {len(negatives)} rejection controls rejected."
    )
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
