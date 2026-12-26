#!/usr/bin/env python3
"""Angular separation of 52 points in 24 dimensions."""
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

BASELINE = 45454546
MAXIMIZE = False

def psd_rank(a):
    # Bareiss elimination of symmetric Schur complements, with positive diagonal pivots.
    n, prev = len(a), 1
    for k in range(n):
        if any(a[i][i] < 0 for i in range(k,n)):
            raise ValueError("negative Schur diagonal")
        j = next((i for i in range(k,n) if a[i][i]),None)
        if j is None:
            if any(a[i][h] for i in range(k,n) for h in range(k,n)):
                raise ValueError("zero Schur diagonal with nonzero off-diagonal")
            return k
        if k == 24:
            raise ValueError("Gram rank exceeds dimension 24")
        if j != k:
            a[j],a[k] = a[k],a[j]
            for row in a:
                row[j],row[k] = row[k],row[j]
        pivot = a[k][k]
        for i in range(k+1,n):
            for j in range(i,n):
                z, r = divmod(pivot*a[i][j]-a[i][k]*a[k][j],prev)
                if r:
                    raise ValueError("nonexact elimination")
                a[i][j] = a[j][i] = z
        prev = pivot
    return n

def score(doc):
    d, g = doc["denominator"], doc["gram_lower"]
    if type(d) is not int or not 1 <= d <= 10**100 or not isinstance(g,list) or len(g) != 52:
        raise ValueError("expected 52 strict lower Gram rows and a bounded positive integer denominator")
    a = [[0]*52 for _ in g]
    m = -d
    for i,row in enumerate(g):
        if not isinstance(row,list) or len(row) != i or any(type(x) is not int or abs(x) > d for x in row):
            raise ValueError(f"invalid lower row {i}")
        a[i][i] = d
        if row:
            m = max(m, max(row))
        for j,x in enumerate(row):
            a[i][j] = a[j][i] = x
    if m == d:
        raise ValueError("duplicate point")
    if psd_rank(a) > 24:
        raise ValueError("Gram rank exceeds dimension 24")
    return (m*10**9+d-1)//d

def controls(doc):
    # Pairwise values and scores alone cannot certify a Gram matrix.
    lower = [row.copy() for row in doc["gram_lower"]]
    lower[1][0] = -doc["denominator"]
    return [{"denominator":1,"gram_lower":[[0]*i for i in range(52)]},
            {"denominator":doc["denominator"],"gram_lower":lower},
            {"denominator":True,"gram_lower":doc["gram_lower"]}]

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
