#!/usr/bin/env python3
"""Cover an 8×8×8 chessboard with as few queens as possible."""
import argparse
import json
import sys
from pathlib import Path

BASELINE = 16
MAXIMIZE = False
N = 8

from itertools import product

def score(doc):
    q = doc["queens"]
    if not isinstance(q, list) or not 1 <= len(q) <= N**3:
        raise ValueError("invalid queen count")
    if any(not isinstance(v, list) or len(v) != 3 or any(type(x) is not int or not 0 <= x < N for x in v) for v in q):
        raise ValueError("queen outside board or malformed coordinates")
    cells = set(map(tuple, q))
    if len(cells) != len(q):
        raise ValueError("duplicate queen")
    for p in product(range(N), repeat=3):
        if not any(len({abs(a-b) for a,b in zip(p,v)} - {0}) <= 1 for v in cells):
            raise ValueError(f"uncovered cell {p}")
    return len(q)

def controls(doc):
    return [{"queens":doc["queens"][1:]}, {"queens":[doc["queens"][0]]*2}, {"queens":[[N,0,0]]}, {"queens":[[False,0,0]]}]

def self_test():
    baseline = json.loads((Path(__file__).resolve().parent/"data"/"baseline.json").read_text(encoding="utf-8"))
    result = score(baseline)
    if result != BASELINE:
        raise ValueError(f"baseline mismatch: got {result}, expected {BASELINE}")
    for bad in controls(baseline):
        try:
            score(bad)
        except (TypeError, ValueError, KeyError):
            continue
        raise ValueError("negative control accepted")
    print(f"OK: baseline {result}; all negative controls rejected.")
    return 0

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", nargs="?", type=Path)
    p.add_argument("--self-test", action="store_true")
    p.add_argument("--require-improvement", action="store_true")
    a = p.parse_args()
    try:
        if a.self_test:
            return self_test()
        if a.candidate is None:
            p.error("supply a candidate JSON or --self-test")
        if not a.candidate.is_file() or a.candidate.stat().st_size > 1_500_000:
            raise ValueError("expected a regular JSON file of at most 1.5 MB")
        obj = json.loads(a.candidate.read_text(encoding="utf-8"))
        if not isinstance(obj,dict):
            raise ValueError("expected a JSON object")
        result = score(obj)
        if a.require_improvement and not (result > BASELINE if MAXIMIZE else result < BASELINE):
            raise ValueError(f"valid witness ({result}) does not improve the pinned baseline")
        print(json.dumps({"verified": True, "metric_value": result}))
        return 0
    except (OSError, ValueError, KeyError, TypeError, RecursionError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
