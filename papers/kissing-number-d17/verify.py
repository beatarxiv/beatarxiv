#!/usr/bin/env python3
"""Kissing number in 17 dimensions."""
import argparse
import array
import json
import math
import sys
from pathlib import Path

BASELINE = 5730
MAXIMIZE = True
DIM = 17
MAX_POINTS = 7500
MAX_BYTES = 1_500_000
_S = 1 << 10
_S2 = _S * _S
# Truncating each unit-vector coordinate to floor(S * |hat_y_i|) gives error < 1/S per coordinate
# and ||u / S||_2 <= 1, so |hat_y_j . hat_y_k - (u_j . u_k)/S^2| < 2*sqrt(17)/S < 9/S.
_THRESH = (_S2 // 2) - 9 * _S
_SHIFT_BIT = 1 << 31
_SUMPROD = getattr(math, "sumprod", None)


def _dot(a, b):
    if _SUMPROD is not None:
        return _SUMPROD(a, b)
    return sum(x * y for x, y in zip(a, b))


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


def bounded(x):
    return type(x) is int and abs(x) <= 10**100


def qsign(a, b):
    if not a:
        return (b > 0) - (b < 0)
    s = (a > 0) - (a < 0)
    if not b or (a > 0) == (b > 0):
        return s
    z = a * a - 2 * b * b
    return s * ((z > 0) - (z < 0))


def _approx_zsqrt2(a, b, nra, nrb):
    if b == 0 and nrb == 0:
        mag = math.isqrt((_S2 * a * a) // nra)
        return mag if a >= 0 else -mag
    sgn = qsign(a, b)
    if sgn == 0:
        return 0
    xa = _S2 * (a * a + 2 * b * b)
    xb = _S2 * (2 * a * b)
    lo, hi = 0, _S
    while lo < hi:
        mid = (lo + hi + 1) >> 1
        m2 = mid * mid
        if qsign(xa - m2 * nra, xb - m2 * nrb) >= 0:
            lo = mid
        else:
            hi = mid - 1
    return lo if sgn > 0 else -lo


def _swar_verify_pairs(u, check_pair):
    n = len(u)
    usum = [sum(row) for row in u]
    block = 512
    c_fixed = _SHIFT_BIT - 1 - _THRESH - DIM * _S2
    for start in range(0, n, block):
        end = min(n, start + block)
        m = end - start
        cols = [
            int.from_bytes(array.array("I", (u[k][i] + _S for k in range(start, end))).tobytes(), "little")
            for i in range(DIM)
        ]
        base_p = int.from_bytes(array.array("I", (c_fixed - _S * usum[k] for k in range(start, end))).tobytes(), "little")
        ones_p = int.from_bytes(array.array("I", [1] * m).tobytes(), "little")
        high_mask = ones_p << 31
        for j in range(start + 1, n):
            uj = u[j]
            acc = base_p - (_S * usum[j]) * ones_p
            for i in range(DIM):
                c = uj[i] + _S
                if c:
                    acc += c * cols[i]
            lim = min(j - start, m)
            hi = (acc & high_mask).to_bytes(4 * m, "little")[3 : 4 * lim : 4]
            pos = hi.find(0x80)
            while pos != -1:
                check_pair(j, start + pos)
                pos = hi.find(0x80, pos + 1)


def score(doc):
    if "vectors" in doc and "coordinates" not in doc:
        v = doc["vectors"]
        w = doc.get("weights", [1] * DIM)
        if (
            not isinstance(v, list)
            or not 1 <= len(v) <= MAX_POINTS
            or not isinstance(w, list)
            or len(w) != DIM
            or any(not bounded(x) or x <= 0 for x in w)
        ):
            raise ValueError("invalid vector count or positive coordinate weights")
        if any(not isinstance(p, list) or len(p) != DIM or not all(map(bounded, p)) for p in v):
            raise ValueError("invalid integer directions")
        vt = [tuple(p) for p in v]
        vw = [tuple(x * wi for x, wi in zip(p, w)) for p in v]
        norms = [_dot(a, b) for a, b in zip(vt, vw)]
        if min(norms) <= 0:
            raise ValueError("zero vector")
        u = [
            [math.isqrt((_S2 * x * x * wi) // nr) * (1 if x >= 0 else -1) for x, wi in zip(p, w)]
            for p, nr in zip(v, norms)
        ]

        def check_vec(j, k):
            t = _dot(vw[j], vt[k])
            if t > 0 and 4 * t * t > norms[j] * norms[k]:
                raise ValueError(f"overlap between {k} and {j}")

        _swar_verify_pairs(u, check_vec)
        return len(v)
    if "coordinates" not in doc or "vectors" in doc or "weights" in doc:
        raise ValueError("choose exactly one supported direction format")
    v = doc["coordinates"]
    if (
        not isinstance(v, list)
        or not 1 <= len(v) <= MAX_POINTS
        or any(
            not isinstance(p, list)
            or len(p) != DIM
            or any(not isinstance(t, list) or len(t) != 2 or not all(map(bounded, t)) for t in p)
            for p in v
        )
    ):
        raise ValueError("invalid quadratic directions")
    As = [tuple(t[0] for t in p) for p in v]
    Bs = [tuple(t[1] for t in p) for p in v]
    Bs2 = [tuple(2 * t[1] for t in p) for p in v]
    hasB = [any(b) for b in Bs]
    na = [_dot(a, a) + _dot(b2, b) for a, b, b2 in zip(As, Bs, Bs2)]
    nb = [2 * _dot(a, b) for a, b in zip(As, Bs)]
    if any(qsign(a, b) <= 0 for a, b in zip(na, nb)):
        raise ValueError("zero vector")
    u = [
        [_approx_zsqrt2(t[0], t[1], nra, nrb) for t in p]
        for p, nra, nrb in zip(v, na, nb)
    ]

    def check_coord(j, k):
        za = _dot(As[j], As[k]) + (_dot(Bs2[j], Bs[k]) if (hasB[j] and hasB[k]) else 0)
        zb = (_dot(As[j], Bs[k]) if hasB[k] else 0) + (_dot(Bs[j], As[k]) if hasB[j] else 0)
        if qsign(za, zb) > 0:
            ca = 4 * (za * za + 2 * zb * zb) - (na[j] * na[k] + 2 * nb[j] * nb[k])
            cb = 8 * za * zb - (na[j] * nb[k] + nb[j] * na[k])
            if qsign(ca, cb) > 0:
                raise ValueError(f"overlap between {k} and {j}")

    _swar_verify_pairs(u, check_coord)
    return len(v)


def controls(doc):
    e = [1] + [0] * (DIM - 1)
    t = [[x, 0] for x in e]
    # Include a near-60-degree acute pair (cos = 500001/1000000 > 1/2)
    a1 = [1000000, 0] + [0] * (DIM - 2)
    a2 = [500001, 866025] + [0] * (DIM - 2)
    return [
        {"vectors": [e, e]},
        {"vectors": [[0] * DIM]},
        {"vectors": [e], "weights": [0] * DIM},
        {"vectors": [a1, a2]},
        {"coordinates": [t, t]},
        {"coordinates": [[[True, 0], *t[1:]]]},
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
