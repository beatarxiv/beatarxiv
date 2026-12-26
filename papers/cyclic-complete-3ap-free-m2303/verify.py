#!/usr/bin/env python3
"""Check ordinary inclusion-maximal 3-AP-free sets in an odd cyclic group."""

from __future__ import annotations

import argparse
import json
import sys
from itertools import combinations
from pathlib import Path

MODULUS = 2303
BASELINE = 64
MAX_BYTES = 200_000
BASELINE_PATH = Path(__file__).resolve().parent / "data" / "baseline.json"


def unique_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for name, value in pairs:
        if name in result:
            raise ValueError("duplicate JSON key")
        result[name] = value
    return result


def reject_number(token: str) -> None:
    raise ValueError("only integer numbers are allowed")


def small_integer(token: str) -> int:
    if len(token) > len(str(MODULUS)):
        raise ValueError("oversized integer token")
    return int(token)


def load(path: Path) -> object:
    if not path.is_file() or path.stat().st_size > MAX_BYTES:
        raise ValueError("expected a regular JSON file within the size limit")
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("input exceeds byte limit")
    return json.loads(
        raw.decode("utf-8"),
        object_pairs_hook=unique_keys,
        parse_constant=reject_number,
        parse_float=reject_number,
        parse_int=small_integer,
    )


def point_list(doc: object) -> list[int]:
    if not isinstance(doc, dict) or set(doc) != {"points"}:
        raise ValueError("expected an object containing only points")
    points = doc["points"]
    if not isinstance(points, list) or not 1 <= len(points) <= MODULUS:
        raise ValueError("invalid number of points")
    if any(type(x) is not int or not 0 <= x < MODULUS for x in points):
        raise ValueError("expected residues in the stated range")
    if len(set(points)) != len(points):
        raise ValueError("duplicate point")
    return points


def check(doc: object) -> int:
    points = point_list(doc)
    chosen = set(points)

    # In an odd cyclic group, two distinct terms allow either endpoint
    # or one midpoint. All completions are distinct from the given terms.
    inverse_two = (MODULUS + 1) // 2
    covered = chosen.copy()
    for x, y in combinations(points, 2):
        for z in (
            (2 * x - y) % MODULUS,
            (2 * y - x) % MODULUS,
            (x + y) * inverse_two % MODULUS,
        ):
            if z in chosen:
                raise ValueError("three distinct chosen terms form a progression")
            covered.add(z)
    if len(covered) != MODULUS:
        raise ValueError("an outside residue can still be added")
    return len(chosen)


def self_test() -> None:
    doc = load(BASELINE_PATH)
    if check(doc) != BASELINE:
        raise ValueError("baseline score mismatch")
    points = point_list(doc)
    extra = (2 * points[1] - points[0]) % MODULUS
    for bad in (
        points[:-1], points + [extra], points + [points[0]],
        [False] + points[1:], [MODULUS] + points[1:],
    ):
        try:
            check({"points": bad})
        except ValueError:
            continue
        raise ValueError("negative control passed")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path, nargs="?")
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--require-improvement", action="store_true")
    args = parser.parse_args()
    try:
        if args.self_test:
            self_test()
            print("Self-test passed")
            return 0
        if args.candidate is None:
            parser.error("provide candidate or --self-test")
        score = check(load(args.candidate))
        if args.require_improvement and score >= BASELINE:
            raise ValueError("does not beat the pinned baseline")
        print(json.dumps({"verified": True, "metric_value": score}))
    except (OSError, ValueError, RecursionError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
