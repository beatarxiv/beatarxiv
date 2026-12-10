#!/usr/bin/env python3
"""Exact verifier for Mutually orthogonal Latin squares of order 50."""

import argparse
import hashlib
import json
from itertools import combinations
from pathlib import Path

BASELINE = 7
MAX_BYTES = 1_000_000


def score(doc):
    squares = doc.get("squares")
    if not isinstance(squares, list) or not 1 <= len(squares) <= 49:
        raise ValueError("expected 1 to 49 squares")
    symbols = set(range(50))
    flat = []
    for square in squares:
        if not isinstance(square, list) or len(square) != 50:
            raise ValueError("expected 50 rows")
        for row in square:
            if not isinstance(row, list) or len(row) != 50 or any(type(x) is not int for x in row) or set(row) != symbols:
                raise ValueError("row is not a permutation of 0..49")
        if any(set(col) != symbols for col in zip(*square)):
            raise ValueError("column is not a permutation of 0..49")
        flat.append(tuple(x for row in square for x in row))
    if any(len(set(zip(a, b))) != 2500 for a, b in combinations(flat, 2)):
        raise ValueError("squares are not pairwise orthogonal")
    return len(flat)


def mutations(doc):
    squares = doc["squares"]
    bad_row = [row[:] for row in squares[0]]
    bad_row[0][0] = bad_row[0][1]
    bad_col = [squares[0][0][:] for _ in range(50)]
    bad_bool = [row[:] for row in squares[0]]
    for r in range(50):
        for c in range(50):
            if bad_bool[r][c] == 0:
                bad_bool[r][c] = False
                break
        else:
            continue
        break
    return [
        {"squares": [bad_row]},
        {"squares": [bad_col]},
        {"squares": [bad_bool]},
        {"squares": [squares[0], squares[0]]},
        {"squares": []},
        [],
    ]


def check(doc, improvement=False):
    if not isinstance(doc, dict):
        raise ValueError("expected a JSON object")
    result = score(doc)
    if improvement and result <= BASELINE:
        raise ValueError("does not strictly improve on the pinned baseline")
    return result


def self_test():
    root = Path(__file__).resolve().parent
    pins = json.loads((root / "data/pins.json").read_text(encoding="utf-8"))
    raw = (root / "data/baseline.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != pins["files"]["data/baseline.json"]:
        raise ValueError("baseline hash mismatch")
    doc = json.loads(raw)
    if check(doc) != BASELINE:
        raise ValueError("wrong pinned value")
    for candidate, require_beat in [(m, False) for m in mutations(doc)] + [(doc, True)]:
        try:
            check(candidate, require_beat)
        except ValueError:
            continue
        raise ValueError("negative control accepted")
    print("OK: pinned baseline and negative controls")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("candidate", nargs="?", type=Path)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--require-improvement", action="store_true")
    args = parser.parse_args()
    try:
        if args.self_test:
            self_test()
        elif args.candidate:
            with args.candidate.open("rb") as stream:
                data = stream.read(MAX_BYTES + 1)
            if len(data) > MAX_BYTES:
                raise ValueError("candidate exceeds 1 MB")
            value = check(json.loads(data), args.require_improvement)
            print(json.dumps({"verified": True, "metric_value": value}))
        else:
            parser.error("expected a candidate or --self-test")
    except (OSError, ValueError, RecursionError) as exc:
        parser.exit(1, f"ERROR: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
