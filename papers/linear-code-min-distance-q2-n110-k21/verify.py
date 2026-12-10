#!/usr/bin/env python3
"""Exact verifier for binary linear [110, 21] codes with large minimum distance.

A witness gives 21 generator rows as bit strings of length 110. It is accepted when the rows
are linearly independent over F_2; metric_value is then the minimum Hamming weight over all
2^21 - 1 nonzero codewords, computed by full enumeration, so larger is better. Published
baseline: minimum distance 38 (arXiv:2412.15551, Table 1). The upstream file carries no
licence, so only a SHA-256 of the baseline code is pinned here; see README.md.

Zero third-party dependencies, integer arithmetic only. Never relies on `assert`, so the
rejection controls stay active under `python -O`.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

Q = 2
N = 110
K = 21
BASELINE = 38
MAX_BYTES = 1_000_000
PROBLEM_DIR = Path(__file__).resolve().parent
BASELINE_RECORD = PROBLEM_DIR / "data" / "baseline.json"
BASELINE_SHA256 = "49c523522704075e53f6fbb5e851704f093ba919a34fc576652b986bcdb93a40"
EXAMPLE_PATH = PROBLEM_DIR / "data" / "example_d28.json"
EXAMPLE_VALUE = 28


def _is_strict_int(x: Any) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def reduced_basis(rows: list[int], n: int) -> list[int]:
    """Reduced row echelon form over F_2 (pivots taken from the most significant bit down)."""
    basis: list[int] = []
    rows = list(rows)
    for bit in range(n - 1, -1, -1):
        mask = 1 << bit
        pivot = next((r for r in rows if r & mask), None)
        if pivot is None:
            continue
        rows.remove(pivot)
        rows = [r ^ pivot if r & mask else r for r in rows]
        basis = [b ^ pivot if b & mask else b for b in basis]
        basis.append(pivot)
    return basis


def min_distance(rows: list[int]) -> int:
    """Minimum weight over all nonzero combinations of linearly independent rows (Gray-code walk)."""
    k = len(rows)
    word = 0
    best = -1
    for i in range(1, 1 << k):
        word ^= rows[(i & -i).bit_length() - 1]
        w = word.bit_count()
        if best < 0 or w < best:
            best = w
    return best


def _parse(doc: Any) -> tuple[str, list[int]]:
    if not isinstance(doc, dict):
        return "root must be a JSON object", []
    for key, want in (("q", Q), ("n", N), ("k", K)):
        if not _is_strict_int(doc.get(key)) or doc[key] != want:
            return f"{key} must be the exact integer {want}", []
    raw = doc.get("generator")
    if not isinstance(raw, list) or len(raw) != K:
        return f"generator must be a list of exactly {K} rows", []
    rows: list[int] = []
    for r in raw:
        if not isinstance(r, str) or len(r) != N or any(c not in "01" for c in r):
            return f"every row must be a string of exactly {N} characters 0 or 1", []
        rows.append(int(r, 2))
    if len(reduced_basis(rows, N)) != K:
        return f"the {K} rows must be linearly independent over F_2", []
    return "", rows


def verify_candidate(doc: Any) -> tuple[bool, list[str], int]:
    """Check a binary [110, 21] generator matrix. Returns (ok, errors, minimum distance)."""
    err, rows = _parse(doc)
    if err:
        return False, [err], 0
    return True, [], min_distance(rows)


def canonical_sha256(doc: Any) -> str:
    """SHA-256 of the code itself: its reduced row echelon basis, one 110-bit row per line.

    Any generator matrix of the same code (same coordinate order) gives the same digest.
    """
    _, rows = _parse(doc)
    text = "\n".join(format(r, f"0{N}b") for r in reduced_basis(rows, N))
    return hashlib.sha256(text.encode("ascii")).hexdigest()


def beats_baseline(value: int) -> bool:
    return value > BASELINE


def self_test() -> int:
    def fail(msg: str) -> int:
        print(f"SELF-TEST FAILED: {msg}", file=sys.stderr)
        return 1

    err = _check_record()
    if err:
        return fail(err)

    # Small exact cases: the [7,4,3] Hamming code, its [8,4,4] extension and a repetition code.
    ham = [0b1000011, 0b0100101, 0b0010110, 0b0001111]
    ext = [(r << 1) | (r.bit_count() & 1) for r in ham]
    if min_distance(ham) != 3 or min_distance(ext) != 4 or min_distance([0b11111]) != 5:
        return fail("small codes must have minimum distances 3, 4 and 5")
    if len(reduced_basis(ham + [ham[0] ^ ham[1]], 7)) != 4 or reduced_basis([0b110, 0b011], 3) != [0b101, 0b011]:
        return fail("row reduction over F_2 is wrong")

    example, err = _load(EXAMPLE_PATH)
    if err:
        return fail(err)
    ok, errs, val = verify_candidate(example)
    if not ok or val != EXAMPLE_VALUE:
        return fail(f"example witness: ok={ok}, val={val}, errs={errs}")
    if beats_baseline(val) or canonical_sha256(example) == BASELINE_SHA256:
        return fail("the example witness must be below the baseline and must not be the baseline")

    def clone() -> Any:
        return json.loads(json.dumps(example))

    # A different generator matrix of the same code has the same digest and the same distance.
    doc = clone()
    g = doc["generator"]
    g[0] = format(int(g[0], 2) ^ int(g[1], 2), f"0{N}b")
    g.reverse()
    if canonical_sha256(doc) != canonical_sha256(example):
        return fail("the digest must not depend on the choice of generator matrix")

    negatives: dict[str, Any] = {}
    doc = clone()
    doc["generator"][0] = doc["generator"][1]
    negatives["repeated row"] = doc

    doc = clone()
    g = doc["generator"]
    g[0] = format(int(g[1], 2) ^ int(g[2], 2) ^ int(g[3], 2), f"0{N}b")
    negatives["dependent row"] = doc

    doc = clone()
    doc["generator"][0] = "0" * N
    negatives["zero row"] = doc

    doc = clone()
    doc["generator"].pop()
    negatives["only 20 rows"] = doc

    doc = clone()
    doc["generator"].append("1" * N)
    negatives["22 rows"] = doc

    doc = clone()
    doc["generator"][0] = doc["generator"][0] + "1"
    negatives["row too long"] = doc

    doc = clone()
    doc["generator"][0] = doc["generator"][0][:-1]
    negatives["row too short"] = doc

    doc = clone()
    doc["generator"][0] = "2" + doc["generator"][0][1:]
    negatives["symbol 2 in a row"] = doc

    doc = clone()
    doc["generator"][0] = int(doc["generator"][0], 2)
    negatives["integer as row"] = doc

    doc = clone()
    doc["generator"][0] = [int(c) for c in doc["generator"][0]]
    negatives["list as row"] = doc

    doc = clone()
    doc["n"] = 111
    negatives["wrong length parameter"] = doc

    doc = clone()
    doc["k"] = 20
    negatives["wrong dimension parameter"] = doc

    doc = clone()
    doc["q"] = True
    negatives["bool as parameter"] = doc

    negatives["wrong root type"] = [example]

    for name, bad in negatives.items():
        if verify_candidate(bad)[0]:
            return fail(f"negative control '{name}' was accepted")

    print(
        f"OK: example code with minimum distance {val} verified (baseline {BASELINE} is pinned by SHA-256 only), "
        f"small codes checked, {len(negatives)} rejection controls rejected."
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


def _check_record() -> str:
    """The pinned baseline record must agree with the constants in this file."""
    record, err = _load(BASELINE_RECORD)
    if err:
        return err
    if not isinstance(record, dict):
        return "data/baseline.json must be a JSON object"
    if record.get("value") != BASELINE or record.get("witness_sha256") != BASELINE_SHA256:
        return "data/baseline.json disagrees with BASELINE or BASELINE_SHA256"
    return ""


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
    parser.add_argument(
        "--check-baseline",
        action="store_true",
        help="Also require the witness to be the published baseline itself (matched by SHA-256; see README.md).",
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
    if args.check_baseline and (val != BASELINE or canonical_sha256(doc) != BASELINE_SHA256):
        print("ERROR: valid witness, but it is not the published baseline pinned by SHA-256", file=sys.stderr)
        return 1
    if args.require_improvement and not beats_baseline(val):
        print(f"ERROR: valid witness (value {val}) does not beat the paper baseline {BASELINE}", file=sys.stderr)
        return 1
    print(json.dumps({"verified": True, "metric_value": val}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
