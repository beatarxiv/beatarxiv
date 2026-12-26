#!/usr/bin/env python3
"""Verify a one-fold covering design C(13,7,5) by exhaustive exact coverage."""
import argparse
import json
import sys
from itertools import combinations
from pathlib import Path

BASELINE = 78
MAX_BYTES = 120_000
MAX_BLOCKS = 1716
POINTS = frozenset(range(1, 14))
ALL_FIVES = set(combinations(range(1, 14), 5))


def no_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def no_constants(token):
    raise ValueError(f"nonfinite number {token}")


def small_integer(token):
    if len(token) > 3:
        raise ValueError("integer token exceeds size limit")
    return int(token)


def no_floats(token):
    raise ValueError("floating-point values are not accepted")


def load(path):
    if not path.is_file() or path.stat().st_size > MAX_BYTES:
        raise ValueError("expected a regular JSON file within the size limit")
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("input exceeds byte limit")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=no_duplicate_keys,
                      parse_constant=no_constants, parse_int=small_integer,
                      parse_float=no_floats)


def check(doc):
    if not isinstance(doc, list) or not 1 <= len(doc) <= MAX_BLOCKS:
        raise ValueError(f"expected a nonempty list of at most {MAX_BLOCKS} blocks")
    blocks = set()
    for number, row in enumerate(doc, 1):
        if not isinstance(row, list) or len(row) != 7:
            raise ValueError(f"block {number}: expected seven labels")
        if any(type(point) is not int or point not in POINTS for point in row):
            raise ValueError(f"block {number}: labels must be integers from 1 through 13")
        block = tuple(sorted(row))
        if len(set(block)) != 7 or block in blocks:
            raise ValueError(f"block {number}: repeated label or duplicate block")
        blocks.add(block)
    missing = ALL_FIVES.copy()
    for block in blocks:
        missing.difference_update(combinations(block, 5))
    if missing:
        raise ValueError(f"{len(missing)} five-subsets are uncovered; example: {min(missing)}")
    return len(blocks)


def self_test():
    base = load(Path(__file__).with_name("data") / "baseline.json")
    if check(base) != BASELINE:
        raise ValueError("baseline does not match the pinned metric")
    controls = [base[:-1], base + [base[0][::-1]],
                [[True, *base[0][1:]], *base[1:]]]
    for idx, candidate in enumerate(controls, 1):
        try:
            check(candidate)
        except ValueError:
            continue
        raise ValueError(f"negative self-test {idx} passed")
    print(f"OK: baseline verified; {len(controls)} invalid controls rejected.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path, nargs="?")
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--require-improvement", action="store_true")
    args = parser.parse_args()
    if not args.self_test and args.candidate is None:
        parser.error("specify candidate JSON or --self-test")
    try:
        if args.self_test:
            self_test()
        else:
            value = check(load(args.candidate))
            if args.require_improvement and value >= BASELINE:
                raise ValueError(f"valid witness ({value}) does not improve {BASELINE}")
            print(json.dumps({"verified": True, "metric_value": value}))
    except (OSError, ValueError, RecursionError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
