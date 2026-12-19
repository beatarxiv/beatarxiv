#!/usr/bin/env python3
"""General-position planar points without a convex heptagon."""
import argparse
import json
import sys
from pathlib import Path

BASELINE = 32
MAXIMIZE = True

from itertools import combinations

def cross(a,b,c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])

def score(doc):
    p = doc["points"]
    if not isinstance(p,list) or not 1 <= len(p) <= 80:
        raise ValueError("invalid point count")
    if any(not isinstance(v,list) or len(v) != 2 or any(type(x) is not int or abs(x) > 10**100 for x in v) for v in p):
        raise ValueError("malformed plane coordinates")
    p = sorted(map(tuple,p))
    n = len(p)
    if len(set(p)) != n:
        raise ValueError("duplicate point")
    turns = [bytearray(n*n) for _ in p]
    for a,b,c in combinations(range(n),3):
        z = cross(p[a],p[b],p[c])
        if not z:
            raise ValueError(f"collinear triple {a},{b},{c}")
        t = int(z>0)
        turns[a][b*n+c] = turns[b][c*n+a] = turns[c][a*n+b] = t
        turns[a][c*n+b] = turns[c][b*n+a] = turns[b][a*n+c] = 1-t
    def half(seq):
        h = []
        for k in seq:
            while len(h)>1 and not turns[h[-2]][h[-1]*n+k]:
                h.pop()
            h.append(k)
        return len(h)
    for seven in combinations(range(n),7):
        if half(seven)+half(reversed(seven)) == 9:
            raise ValueError(f"convex heptagon {seven}")
    return n

def controls(doc):
    return [{"points":[[i,i*i] for i in range(7)]}, {"points":[[0,0],[1,1],[2,2]]},
            {"points":[[0,0],[0,0]]}, {"points":[[True,0]]}]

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
