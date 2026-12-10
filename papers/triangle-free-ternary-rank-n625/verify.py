"""Exact finite-grid witness checker; no third-party dependencies."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

N = 625
BASELINE = 309
MAX_BYTES = 65536
METRIC = "triangle-free-ternary-rank"
ROOT = Path(__file__).resolve().parent


def distinct_keys(pairs):
    doc = {}
    for k, v in pairs:
        if k in doc:
            raise ValueError(f"duplicate JSON key: {k!r}")
        doc[k] = v
    return doc


def reject_number(_):
    raise ValueError("only small integer coordinates are accepted")


def bounded_int(s):
    if len(s) > 6:
        raise ValueError("integer is too long")
    return int(s)


def parse(raw):
    if len(raw) > MAX_BYTES:
        raise ValueError("candidate exceeds byte limit")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=distinct_keys,
                      parse_int=bounded_int, parse_float=reject_number,
                      parse_constant=reject_number)


def load(p):
    if not p.is_file():
        raise ValueError("candidate must be a regular file")
    with p.open("rb") as stream:
        return parse(stream.read(MAX_BYTES + 1))

def unpack(doc):
    if type(doc) is not dict or set(doc) != {"n", "upper_triangle_hex"} or type(doc["n"]) is not int or doc["n"] != N:
        raise ValueError(f'expected n={N} and one "upper_triangle_hex" field')
    encoded = doc["upper_triangle_hex"]
    if type(encoded) is not str or len(encoded) != N*(N-1)//8 or any(c not in "0123456789abcdef" for c in encoded):
        raise ValueError("upper triangle has wrong size or is not lowercase ASCII hex")
    raw = bytes.fromhex(encoded)
    neighbors = [0]*N
    pos = 0
    for i in range(N):
        for j in range(i+1, N):
            if raw[pos >> 3] & (1 << (pos & 7)):
                neighbors[i] |= 1 << j
                neighbors[j] |= 1 << i
            pos += 1
    return neighbors


def rank_mod3(rows):
    """Eliminate exactly over F3 using one bitset each for 1 and 2."""
    rank = 0
    for col in range(N):
        bit = 1 << col
        pivot = next((i for i in range(rank, N) if (rows[i][0] | rows[i][1]) & bit), None)
        if pivot is None:
            continue
        rows[rank], rows[pivot] = rows[pivot], rows[rank]
        p, q = rows[rank]
        if q & bit:
            p, q = q, p  # Multiply pivot by 2.
        rows[rank] = p, q
        for i in range(rank+1, N):
            a, b = rows[i]
            if a & bit:
                c, d = q, p   # Add 2*pivot.
            elif b & bit:
                c, d = p, q
            else:
                continue
            zero_ab = ~(a | b)
            zero_cd = ~(c | d)
            rows[i] = ((a & zero_cd) | (zero_ab & c) | (b & d),
                       (b & zero_cd) | (zero_ab & d) | (a & c))
        rank += 1
    return rank


def score(doc, require_improvement=False):
    neighbors = unpack(doc)
    for u, nb in enumerate(neighbors):
        higher = nb >> (u + 1)
        while higher:
            bit = higher & -higher
            v = u+bit.bit_length()
            if nb & neighbors[v]:
                raise ValueError("graph contains a triangle")
            higher ^= bit
    rank = rank_mod3([(nb | (1 << u), 0) for u, nb in enumerate(neighbors)])
    if require_improvement and rank >= BASELINE:
        raise ValueError("not a strict improvement over the paper baseline")
    return rank


def fixture(edges):
    a = bytearray(N*(N-1)//16)
    for i, j in edges:
        k = i*(2*N-i-1)//2 + j-i-1
        a[k//8] |= 1 << (k%8)
    return {"n":N,"upper_triangle_hex":a.hex()}


def check_controls(doc):
    for edges, expected in [([],N), ([(0,1)],N-1), ([(0,1),(1,2),(2,3),(0,3)],N-1)]:
        if score(fixture(edges)) != expected:
            raise ValueError("wrong rank for known small direct summand")
    for candidate, require_beat, reason in [(fixture([(0,1),(0,2),(1,2)]),False,"triangle"),
        ({"n":N,"upper_triangle_hex":"00"},False,"wrong size"), (doc,True,"strict improvement")]:
        try:
            score(candidate,require_beat)
        except ValueError as exc:
            if reason in str(exc):
                continue
            raise
        raise ValueError(f"control passed without rejecting {reason}")
def self_test():
    rel = "data/baseline.json"
    pins = load(ROOT / "data/pins.json")["files"]
    payload = (ROOT / rel).read_bytes()
    if hashlib.sha256(payload).hexdigest() != pins[rel]:
        raise ValueError("baseline pin mismatch")
    doc = parse(payload)
    if score(doc) != BASELINE:
        raise ValueError("incorrect published baseline score")
    check_controls(doc)
    print(f"OK: self-test passed (score {BASELINE})")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", nargs="?", type=Path)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--require-improvement", action="store_true")
    args = parser.parse_args()
    try:
        if args.self_test:
            self_test()
        elif args.candidate is not None:
            value = score(load(args.candidate), args.require_improvement)
            print(json.dumps({"verified": True, "metric_value": value, "metric_name": METRIC}))
        else:
            parser.error("provide a candidate or --self-test")
    except (OSError, ValueError, KeyError, TypeError, RecursionError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
