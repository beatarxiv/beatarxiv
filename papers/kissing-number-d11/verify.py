#!/usr/bin/env python3
"""Kissing number in 11 dimensions."""
import argparse
import json
import sys
from pathlib import Path

MAX_BYTES = 1_500_000


def _no_dup_pairs(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise ValueError(f"duplicate JSON key {k!r}")
        out[k] = v
    return out


def _no_nonfinite(token):
    raise ValueError(f"non-finite JSON constant {token!r}")


def _finite_float(token):
    val = float(token)
    if not (val == val and val != float("inf") and val != float("-inf")):
        raise ValueError(f"non-finite JSON float {token!r}")
    return val


def load_json_bytes(raw):
    return json.loads(
        raw.decode("utf-8"),
        object_pairs_hook=_no_dup_pairs,
        parse_constant=_no_nonfinite,
        parse_float=_finite_float,
    )


def load_candidate(path):
    if not path.is_file() or path.stat().st_size > MAX_BYTES:
        raise ValueError("expected a regular JSON file of at most 1.5 MB")
    with path.open("rb") as fh:
        raw = fh.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("expected a regular JSON file of at most 1.5 MB")
    return load_json_bytes(raw)

BASELINE = 604
MAXIMIZE = True
DIM = 11
MAX_POINTS = 1000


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
    baseline = load_candidate(Path(__file__).resolve().parent/"data"/"baseline.json")
    result = score(baseline)
    if result != BASELINE:
        raise ValueError(f"baseline mismatch: got {result}, expected {BASELINE}")
    if result > BASELINE if MAXIMIZE else result < BASELINE:
        raise ValueError("baseline counted as an improvement")
    for bad in controls(baseline):
        try:
            score(bad)
        except (TypeError, ValueError, KeyError):
            continue
        raise ValueError("negative control accepted")
    for raw in (b'{"a":1,"a":2}', b'{"a":NaN}', b'{"a":Infinity}', b'{"a":1e1000}'):
        try:
            load_json_bytes(raw)
        except ValueError:
            continue
        raise ValueError("parser negative control accepted")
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
        obj = load_candidate(a.candidate)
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
