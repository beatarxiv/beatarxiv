#!/usr/bin/env python3
"""Three-petal sunflower avoidance with four-element sets."""
import argparse
import json
import sys
from pathlib import Path

BASELINE = 54
MAXIMIZE = True
W = 4
K = 3

def packing_at_least(petals,k):
    if k == 0:
        return True
    if len(petals) < k:
        return False
    union = 0
    for p in petals:
        union |= p
    if union.bit_count() < k*petals[0].bit_count():
        return False
    for i in range(len(petals)-k+1):
        if packing_at_least([q for q in petals[i+1:] if not petals[i] & q], k-1):
            return True
    return False

def score(doc):
    a = doc["sets"]
    if not isinstance(a,list) or not 1 <= len(a) <= 500:
        raise ValueError("invalid family size")
    if any(not isinstance(e,list) or len(e) != W or any(type(x) is not int or not 0 <= x <= 10**12 for x in e) or len(set(e)) != W for e in a):
        raise ValueError("each set must consist of W distinct bounded integer labels")
    labels = {x:i for i,x in enumerate(sorted({v for e in a for v in e}))}
    masks = [sum(1<<labels[x] for x in e) for e in a]
    if len(set(masks)) != len(a):
        raise ValueError("duplicate set")
    buckets = {}
    for m in masks:
        c = (m-1)&m
        while True:
            buckets.setdefault(c,[]).append(m^c)
            if not c:
                break
            c = (c-1)&m
    for c,ps in buckets.items():
        if packing_at_least(ps,K):
            raise ValueError(f"{K}-sunflower with a core of size {c.bit_count()}")
    return len(a)

def controls(doc):
    # Include every possible core size, including the empty core.
    return [{"sets":[list(range(c))+list(range(c+i*(W-c),c+(i+1)*(W-c))) for i in range(K)]} for c in range(W)] + [{"sets":[doc["sets"][0]]*2}]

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
