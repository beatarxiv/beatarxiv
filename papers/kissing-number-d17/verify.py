#!/usr/bin/env python3
"""Kissing number in 17 dimensions."""
import argparse
import json
import sys
from pathlib import Path

BASELINE = 5730
MAXIMIZE = True
DIM = 17
MAX_POINTS = 7500

from itertools import combinations

def bounded(x):
    return type(x) is int and abs(x) <= 10**100

def qsign(u):
    a,b = u
    if not a:
        return (b>0)-(b<0)
    s = (a>0)-(a<0)
    if not b or (a>0)==(b>0):
        return s
    z = a*a-2*b*b
    return s*((z>0)-(z<0))

def qmul(u,v):
    a,b = u
    c,d = v
    return a*c+2*b*d,a*d+b*c

def qdot(p,q):
    a=b=0
    for (x,y),(u,v) in zip(p,q):
        a+=x*u+2*y*v
        b+=x*v+y*u
    return a,b

def score(doc):
    if "vectors" in doc and "coordinates" not in doc:
        v = doc["vectors"]
        w = doc.get("weights",[1]*DIM)
        if not isinstance(v,list) or not 1 <= len(v) <= MAX_POINTS or not isinstance(w,list) or len(w) != DIM or any(not bounded(x) or x<=0 for x in w):
            raise ValueError("invalid vector count or positive coordinate weights")
        if any(not isinstance(p,list) or len(p)!=DIM or not all(map(bounded,p)) for p in v):
            raise ValueError("invalid integer directions")
        # Positive coordinate weights specify the Euclidean rescaling sqrt(w_i).
        sparse=[[(i,x*w[i]) for i,x in enumerate(p) if x] for p in v]
        norms=[sum(x*v[j][i] for i,x in p) for j,p in enumerate(sparse)]
        if min(norms)<=0:
            raise ValueError("zero vector")
        for j,p in enumerate(sparse):
            nr=norms[j]
            for k in range(j):
                q=v[k]
                t=0
                for i,x in p:
                    t+=x*q[i]
                if t>0 and 4*t*t>nr*norms[k]:
                    raise ValueError(f"overlap between {k} and {j}")
        return len(v)
    if "coordinates" not in doc or "vectors" in doc or "weights" in doc:
        raise ValueError("choose exactly one supported direction format")
    v=doc["coordinates"]
    if not isinstance(v,list) or not 1 <= len(v) <= MAX_POINTS or any(not isinstance(p,list) or len(p)!=DIM or any(not isinstance(t,list) or len(t)!=2 or not all(map(bounded,t)) for t in p) for p in v):
        raise ValueError("invalid quadratic directions")
    norms=[qdot(p,p) for p in v]
    if any(qsign(n)<=0 for n in norms):
        raise ValueError("zero vector")
    for j,p in enumerate(v):
        for k in range(j):
            z=qdot(p,v[k])
            if qsign(z)>0:
                a,b = qmul(z,z)
                c,d = qmul(norms[j],norms[k])
                if qsign((4*a-c,4*b-d))>0:
                    raise ValueError(f"overlap between {k} and {j}")
    return len(v)

def controls(doc):
    e=[1]+[0]*(DIM-1)
    t=[[x,0] for x in e]
    return [{"vectors":[e,e]}, {"vectors":[[0]*DIM]}, {"vectors":[e],"weights":[0]*DIM},
            {"coordinates":[t,t]}, {"coordinates":[[[True,0],*t[1:]]]}]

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
