"""Exact finite-grid witness checker; no third-party dependencies."""
from __future__ import annotations

import argparse
from collections import deque
import hashlib
import json
import sys
from pathlib import Path

R = 5
G = 5
BASELINE = 50
MAX_BYTES = 32768
METRIC = "mixed-cage"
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

def cycle_within(out, limit):
    """Shortest orientation-respecting simple cycle of length at most limit."""
    best = limit + 1
    for start, neighbors in enumerate(out):
        for head in neighbors:
            # The first undirected edge cannot be reused immediately in reverse.
            # BFS then finds a shortest simple return path, if any.
            seen = {head}
            q = deque([(head, 1)])
            while q:
                v, d = q.popleft()
                if d >= min(best - 1, limit):
                    continue
                for w in out[v]:
                    if w == start:
                        if v != head:
                            best = min(best, d + 1)
                    elif w not in seen:
                        seen.add(w)
                        q.append((w, d + 1))
    return best if best <= limit else None


def score(doc, require_improvement=False):
    if type(doc) is not dict or set(doc) != {"n", "edges", "arcs"}:
        raise ValueError('expected exactly "n", "edges", and "arcs"')
    n = doc["n"]
    if type(n) is not int or not 1 <= n <= 512:
        raise ValueError("invalid vertex count; this verifier caps n at 512")
    edges, arcs = doc["edges"], doc["arcs"]
    if any(type(t) is not list for t in (edges, arcs)) or len(edges)*2 != R*n or len(arcs) != n:
        raise ValueError("wrong edge or arc count")
    out = [set() for _ in range(n)]
    used = set()
    degrees, outgoing, incoming = [0]*n, [0]*n, [0]*n
    for directed, rows in ((False, edges), (True, arcs)):
        for pair in rows:
            if type(pair) is not list or len(pair) != 2 or any(type(x) is not int or not 0 <= x < n for x in pair):
                raise ValueError("pair must have two integer endpoints in range")
            u, v = pair
            if u == v:
                raise ValueError("loops are not permitted")
            key = (min(u, v), max(u, v))
            if key in used:
                raise ValueError("duplicate or overlapping edge/arc")
            used.add(key)
            out[u].add(v)
            if directed:
                outgoing[u] += 1
                incoming[v] += 1
            else:
                out[v].add(u)
                degrees[u] += 1
                degrees[v] += 1
    if degrees != [R]*n or outgoing != [1]*n or incoming != [1]*n:
        raise ValueError("wrong undirected, in-arc, or out-arc degree")
    g = cycle_within(out, G)
    if g != G:
        raise ValueError(f"wrong mixed girth: {g if g is not None else 'greater than '+str(G)}")
    if require_improvement and n >= BASELINE:
        raise ValueError("not a strict improvement over the paper baseline")
    return n


def check_controls(doc):
    n = R * 2
    negative = [
        ({**doc, "arcs": doc["arcs"][:-1]+[doc["edges"][0]]}, "overlap"),
        ({"n":n, "edges":[[i,j] for i in range(R) for j in range(R,n)],
          "arcs":[[i*R+j,i*R+(j+1)%R] for i in range(2) for j in range(R)]}, "girth"),
        (doc, "strict improvement"),
    ]
    for candidate, reason in negative:
        try:
            score(candidate, reason == "strict improvement")
        except ValueError as exc:
            if reason in str(exc):
                continue
            raise
        raise ValueError(f"control passed without rejecting {reason}")
    if cycle_within([{(i+1)%8} for i in range(8)], 7) is not None:
        raise ValueError("long arc cycle counted as short")
    if cycle_within([{1}, {0}], 3) is not None:
        raise ValueError("traversing one edge twice counted as a cycle")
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
