"""Exact finite-grid witness checker; no third-party dependencies."""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import math
import sys
from pathlib import Path

N = 96
DIM = 2
BASELINE = 92
MAX_POINTS = 192
MAX_BYTES = 32768
METRIC = "grid-complete-set"
ROOT = Path(__file__).resolve().parent


def distinct_keys(pairs):
    doc = {}
    for k, v in pairs:
        if k in doc:
            raise ValueError(f"duplicate JSON key: {k!r}")
        doc[k] = v
    return doc


def reject_number(_):
    raise ValueError("only small integer coordinates are accepted")


def bounded_int(s):
    if len(s) > 6:
        raise ValueError("integer is too long")
    return int(s)


def parse(raw):
    if len(raw) > MAX_BYTES:
        raise ValueError("candidate exceeds byte limit")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=distinct_keys,
                      parse_int=bounded_int, parse_float=reject_number,
                      parse_constant=reject_number)


def load(p):
    if not p.is_file():
        raise ValueError("candidate must be a regular file")
    with p.open("rb") as stream:
        return parse(stream.read(MAX_BYTES + 1))


def no_three(points):
    # At each anchor, any two partners on one unoriented rational direction
    # form a forbidden triple, including on opposite sides of the anchor.
    for i, p in enumerate(points):
        directions = set()
        for q in points[i+1:]:
            d = tuple(y - x for x, y in zip(p, q))
            g = math.gcd(*d)
            sign = 1 if next(x for x in d if x) > 0 else -1
            key = tuple(sign * x // g for x in d)
            if key in directions:
                return False
            directions.add(key)
    return True


def covered_grid(points):
    covered = set(points)
    for (x, y), (u, v) in itertools.combinations(points, 2):
        g = math.gcd(u - x, v - y)
        a, b = (u - x) // g, (v - y) // g
        i, j = x, y
        while 0 <= i-a < N and 0 <= j-b < N:
            i, j = i-a, j-b
        while 0 <= i < N and 0 <= j < N:
            covered.add((i, j))
            i, j = i+a, j+b
    return covered


def score(doc, require_improvement=False):
    if type(doc) is not dict or set(doc) != {"points"} or type(doc["points"]) is not list:
        raise ValueError('expected one JSON field "points" containing an array')
    raw = doc["points"]
    if not 1 <= len(raw) <= MAX_POINTS:
        raise ValueError("point count is outside the instance bounds")
    points = []
    for p in raw:
        if type(p) is not list or len(p) != DIM or any(type(v) is not int or not 0 <= v < N for v in p):
            raise ValueError(f"each point must have {DIM} integer coordinates in 0..{N-1}")
        points.append(tuple(p))
    if len(set(points)) != len(points):
        raise ValueError("duplicate point")
    if not no_three(points):
        raise ValueError("three points are collinear")
    covered = covered_grid(points)
    if len(covered) != N*N:
        x, y = next((x, y) for x in range(N) for y in range(N) if (x, y) not in covered)
        raise ValueError(f"uncovered grid point ({x}, {y})")
    if require_improvement and len(points) >= BASELINE:
        raise ValueError("not a strict improvement over the paper baseline")
    return len(points)


def self_test():
    rel = "data/baseline.json"
    pins = load(ROOT / "data/pins.json")["files"]
    payload = (ROOT / rel).read_bytes()
    if hashlib.sha256(payload).hexdigest() != pins[rel]:
        raise ValueError("baseline pin mismatch")
    baseline = parse(payload)
    if score(baseline) != BASELINE:
        raise ValueError("incorrect published baseline score")
    negatives = [
        {"points": [[0]*DIM, [0]*DIM]},
        {"points": [[False]+[0]*(DIM-1)]},
        {"points": [[N]+[0]*(DIM-1)]},
        {"points": [[i]+[0]*(DIM-1) for i in range(3)]},
    ]
    negatives.append({"points": [[0,0],[1,1]]})
    for mutation in negatives:
        try:
            score(mutation)
        except ValueError:
            continue
        raise ValueError("invalid geometry passed")
    try:
        score(baseline, True)
    except ValueError:
        pass
    else:
        raise ValueError("baseline passed as an improvement")
    print(f"OK: self-test passed (score {BASELINE}; {len(negatives)+1} negative controls)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", nargs="?", type=Path)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--require-improvement", action="store_true")
    args = parser.parse_args()
    try:
        if args.self_test:
            self_test()
        elif args.candidate is not None:
            n = score(load(args.candidate), args.require_improvement)
            print(json.dumps({"verified": True, "metric_value": n, "n": N, "metric_name": METRIC}))
        else:
            parser.error("provide a candidate or --self-test")
    except (OSError, ValueError, KeyError, TypeError, RecursionError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
