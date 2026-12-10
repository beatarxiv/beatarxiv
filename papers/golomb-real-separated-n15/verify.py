#!/usr/bin/env python3
"""Shortest 15-mark 1-separated real Golomb ruler."""
import argparse
import json
import sys
from pathlib import Path

BASELINE = 151000000000
MAXIMIZE = False

from itertools import combinations

def score(doc):
    d, a = doc["denominator"], doc["marks"]
    if type(d) is not int or not 1 <= d <= 10**100 or not isinstance(a,list) or len(a) != 15:
        raise ValueError("expected 15 scaled integer marks and a positive bounded denominator")
    if any(type(x) is not int or not 0 <= x <= 10**110 for x in a) or a[0] != 0:
        raise ValueError("invalid coordinate or origin")
    if any(v-u < d for u,v in zip(a,a[1:])):
        raise ValueError("marks must increase by at least one")
    diffs = sorted(b-a for a,b in combinations(a,2))
    if any(y-x < d for x,y in zip(diffs,diffs[1:])):
        raise ValueError("positive differences must be separated by at least one")
    return (10**9*a[-1]+d-1)//d

def controls(doc):
    a = doc["marks"]
    return [{"denominator":1,"marks":list(range(15))}, {"denominator":2,"marks":[2*x for x in a[:-1]]+[2*a[-1]-1]}, {"denominator":True,"marks":a}, {"denominator":1,"marks":[a[1],a[0],*a[2:]]}]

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
