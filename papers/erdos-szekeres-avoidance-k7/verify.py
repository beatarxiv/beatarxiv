#!/usr/bin/env python3
"""General-position planar points without a convex heptagon."""
import argparse
from functools import cmp_to_key
from itertools import combinations
import json
import sys
from pathlib import Path

BASELINE = 32
MAXIMIZE = True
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


def cross(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def score(doc):
    p = doc["points"]
    if not isinstance(p, list) or not 1 <= len(p) <= 80:
        raise ValueError("invalid point count")
    if any(not isinstance(v, list) or len(v) != 2 or any(type(x) is not int or abs(x) > 10**100 for x in v) for v in p):
        raise ValueError("malformed plane coordinates")
    p = sorted(map(tuple, p))
    n = len(p)
    if len(set(p)) != n:
        raise ValueError("duplicate point")
    for a, b, c in combinations(range(n), 3):
        if cross(p[a], p[b], p[c]) == 0:
            raise ValueError(f"collinear triple {a},{b},{c}")
    # Exact O(n^4) anchored convex-chain DP: every convex 7-gon has a unique
    # lexicographically smallest vertex p0, and its remaining vertices appear in
    # strictly increasing CCW angle order around p0 within the half-plane x >= p0.x.
    for i in range(n - 6):
        p0 = p[i]
        rest = sorted(p[i + 1:], key=cmp_to_key(lambda u, v, o=p0: -1 if cross(o, u, v) > 0 else 1))
        m = len(rest)
        dp = [[3] * m for _ in range(m)]
        for b in range(1, m - 1):
            qb = rest[b]
            row_b = dp[b]
            for a in range(b):
                qa = rest[a]
                nv = dp[a][b] + 1
                for c in range(b + 1, m):
                    if cross(qa, qb, rest[c]) > 0:
                        if nv >= 7:
                            raise ValueError("convex heptagon")
                        if nv > row_b[c]:
                            row_b[c] = nv
    return n


def controls(doc):
    return [
        {"points": [[i, i * i] for i in range(7)]},
        {"points": [[0, 0], [1, 1], [2, 2]]},
        {"points": [[0, 0], [0, 0]]},
        {"points": [[True, 0]]},
    ]


def self_test():
    baseline = load_candidate(Path(__file__).resolve().parent / "data" / "baseline.json")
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
        if not isinstance(obj, dict):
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
