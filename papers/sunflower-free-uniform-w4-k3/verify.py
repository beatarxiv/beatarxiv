#!/usr/bin/env python3
"""Three-petal sunflower avoidance with quadruples."""
import argparse
import json
import sys
from pathlib import Path

BASELINE = 54
MAXIMIZE = True
W = 4
K = 3
MAX_SETS = 84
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


def _greedy_hitting_bound(petals, limit):
    # Every pairwise-disjoint packing uses at most one petal per hitting-set vertex.
    # If we hit all petals using strictly fewer than `limit` vertices, no `limit`-packing exists.
    rem = list(petals)
    used = 0
    while rem:
        if used >= limit:
            return limit
        counts = {}
        best_bit = 0
        best_cnt = 0
        for p in rem:
            x = p
            while x:
                b = x & -x
                x ^= b
                c = counts.get(b, 0) + 1
                counts[b] = c
                if c > best_cnt:
                    best_cnt = c
                    best_bit = b
        used += 1
        rem = [p for p in rem if not (p & best_bit)]
    return used


def packing_at_least(petals, k):
    if k == 0:
        return True
    if len(petals) < k:
        return False
    r = petals[0].bit_count()
    if r == 1:
        return True
    union = 0
    for p in petals:
        union |= p
    if union.bit_count() < k * r:
        return False
    # Fast greedy maximal packing: if >= k, sunflower found immediately.
    used_mask = 0
    g_cnt = 0
    for p in petals:
        if not (p & used_mask):
            used_mask |= p
            g_cnt += 1
            if g_cnt >= k:
                return True
    # Exact upper bound: hitting set of size < k proves no k-packing exists.
    if _greedy_hitting_bound(petals, k) < k:
        return False
    for i in range(len(petals) - k + 1):
        pi = petals[i]
        nxt = [q for q in petals[i + 1:] if not (pi & q)]
        if len(nxt) >= k - 1 and packing_at_least(nxt, k - 1):
            return True
    return False


def score(doc):
    a = doc["sets"]
    if not isinstance(a, list) or not 1 <= len(a) <= MAX_SETS:
        raise ValueError("invalid family size")
    if any(
        not isinstance(e, list)
        or len(e) != W
        or any(type(x) is not int or not 0 <= x <= 10**12 for x in e)
        or len(set(e)) != W
        for e in a
    ):
        raise ValueError("each set must consist of W distinct bounded integer labels")
    labels = {x: i for i, x in enumerate(sorted({v for e in a for v in e}))}
    masks = [sum(1 << labels[x] for x in e) for e in a]
    if len(set(masks)) != len(a):
        raise ValueError("duplicate set")
    buckets = {}
    for m in masks:
        c = (m - 1) & m
        while True:
            buckets.setdefault(c, []).append(m ^ c)
            if not c:
                break
            c = (c - 1) & m
    # Check largest cores first so nonempty-core sunflowers fail fast before empty core.
    for c, ps in sorted(buckets.items(), key=lambda kv: -kv[0].bit_count()):
        if packing_at_least(ps, K):
            raise ValueError(f"{K}-sunflower with a core of size {c.bit_count()}")
    return len(a)


def controls(doc):
    # Include every possible core size, including the empty core.
    return [
        {"sets": [list(range(c)) + list(range(c + i * (W - c), c + (i + 1) * (W - c))) for i in range(K)]}
        for c in range(W)
    ] + [{"sets": [doc["sets"][0]] * 2}]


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
