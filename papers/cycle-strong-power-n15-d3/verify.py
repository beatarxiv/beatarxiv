#!/usr/bin/env python3
"""Check an independent set in the third strong power of the 15-cycle."""
from __future__ import annotations

import argparse
import json
import sys
from itertools import product
from pathlib import Path

N = 15
DIMENSION = 3
BASELINE = 383
MAX_BYTES = 256 * 1024
OFFSETS = tuple(product((0, 1), repeat=DIMENSION))


def unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    obj: dict[str, object] = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate JSON key")
        obj[key] = value
    return obj


def reject_number(token: str) -> None:
    raise ValueError("coordinates must be finite integers")


def read_witness(path: Path) -> object:
    if not path.is_file() or path.stat().st_size > MAX_BYTES:
        raise ValueError("expected a regular file up to 256 KiB")
    with path.open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("witness too large")
    return json.loads(data.decode("utf-8"), object_pairs_hook=unique_object,
                      parse_float=reject_number, parse_constant=reject_number)


def score(doc: object) -> int:
    if not isinstance(doc, dict) or set(doc) != {"vertices"}:
        raise ValueError("expected an object containing only vertices")
    vertices = doc["vertices"]
    if not isinstance(vertices, list) or not 1 <= len(vertices) <= N ** DIMENSION:
        raise ValueError("invalid vertex count")

    # Two translates of {0,1}^3 intersect exactly when the starting points
    # are equal or adjacent in the strong product, including across the seam.
    occupied: set[tuple[int, ...]] = set()
    for vertex in vertices:
        if not isinstance(vertex, list) or len(vertex) != DIMENSION:
            raise ValueError("expected triples")
        if any(type(x) is not int or not 0 <= x < N for x in vertex):
            raise ValueError("coordinates must be integers from 0 through 14")
        for delta in OFFSETS:
            cell = tuple((x + step) % N for x, step in zip(vertex, delta))
            if cell in occupied:
                raise ValueError("duplicate or adjacent vertices")
            occupied.add(cell)
    return len(vertices)


def self_test() -> None:
    baseline = Path(__file__).with_name("data") / "baseline.json"
    if score(read_witness(baseline)) != BASELINE:
        raise ValueError("wrong baseline")
    if score({"vertices": [[0, 0, 0], [14, 1, 13]]}) != 2:
        raise ValueError("distance two was rejected")
    invalid = [
        [[1, 2, 3], [1, 2, 3]],
        [[0, 0, 0], [14, 1, 14]],
        [[1, 2, 3], [1, 2, 4]],
        [[False, 2, 3]],
        [[15, 1, 2]],
        [[0, 0]],
        [],
    ]
    for vertices in invalid:
        try:
            score({"vertices": vertices})
        except ValueError:
            continue
        raise ValueError("negative control accepted")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path, nargs="?")
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--require-improvement", action="store_true")
    args = parser.parse_args()
    try:
        if args.self_test:
            if args.candidate is not None or args.require_improvement:
                parser.error("run --self-test by itself")
            self_test()
            print("OK: baseline and controls passed")
            return 0
        if args.candidate is None:
            parser.error("provide a candidate or --self-test")
        value = score(read_witness(args.candidate))
        if args.require_improvement and value <= BASELINE:
            raise ValueError("the witness does not improve the paper baseline")
        print(json.dumps({"verified": True, "metric_value": value}))
        return 0
    except (OSError, ValueError, RecursionError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
