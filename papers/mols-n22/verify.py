#!/usr/bin/env python3
"""Exact verifier for Mutually orthogonal Latin squares of order 22."""

import argparse
import hashlib
import json
from itertools import combinations
from pathlib import Path

BASELINE = 4
MAX_BYTES = 1_000_000


def _no_dup_pairs(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise ValueError(f"duplicate JSON key {k!r}")
        out[k] = v
    return out


def _no_nonfinite(token):
    raise ValueError(f"non-finite JSON constant {token!r} is not allowed")


def score(doc):
    squares = doc.get("squares")
    if not isinstance(squares, list) or not 1 <= len(squares) <= 21:
        raise ValueError("expected 1 to 21 squares")
    symbols = set(range(22))
    flat = []
    for square in squares:
        if not isinstance(square, list) or len(square) != 22:
            raise ValueError("expected 22 rows")
        for row in square:
            if not isinstance(row, list) or len(row) != 22 or any(type(x) is not int for x in row) or set(row) != symbols:
                raise ValueError("row is not a permutation of 0..21")
        if any(set(col) != symbols for col in zip(*square)):
            raise ValueError("column is not a permutation of 0..21")
        flat.append(tuple(x for row in square for x in row))
    if any(len(set(zip(a, b))) != 484 for a, b in combinations(flat, 2)):
        raise ValueError("squares are not pairwise orthogonal")
    return len(flat)


def mutations(doc):
    squares = doc["squares"]
    bad_row = [row[:] for row in squares[0]]
    bad_row[0][0] = bad_row[0][1]
    bad_col = [squares[0][0][:] for _ in range(22)]
    bad_bool = [row[:] for row in squares[0]]
    for r in range(22):
        for c in range(22):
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
            if not args.candidate.is_file():
                raise OSError(f"{args.candidate} is not a regular file")
            if args.candidate.stat().st_size > MAX_BYTES:
                raise ValueError(f"candidate exceeds {MAX_BYTES} bytes")
            with args.candidate.open("rb") as stream:
                data = stream.read(MAX_BYTES + 1)
            if len(data) > MAX_BYTES:
                raise ValueError(f"candidate exceeds {MAX_BYTES} bytes")
            text = data.decode("utf-8", errors="strict")
            value = check(
                json.loads(text, object_pairs_hook=_no_dup_pairs, parse_constant=_no_nonfinite),
                args.require_improvement,
            )
            print(json.dumps({"verified": True, "metric_value": value}))
        else:
            parser.error("expected a candidate or --self-test")
    except (OSError, ValueError, UnicodeDecodeError, RecursionError) as exc:
        parser.exit(1, f"ERROR: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
