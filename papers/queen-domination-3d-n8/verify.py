#!/usr/bin/env python3
"""Cover an 8×8×8 chessboard with as few queens as possible."""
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
