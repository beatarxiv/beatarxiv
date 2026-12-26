#!/usr/bin/env python3
BASELINE = 64
import argparse
import json
import sys
from pathlib import Path

MAX_BYTES = 200_000
BASELINE_PATH = Path(__file__).resolve().parent / "data" / "baseline.json"


def no_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def no_constants(token):
    raise ValueError(f"nonfinite number {token}")


def small_integer(token):
    if len(token) > 3:
        raise ValueError("integer token exceeds size limit")
    return int(token)


def no_floats(token):
    raise ValueError("floating-point values are not accepted")


def load(path):
    if not path.is_file() or path.stat().st_size > MAX_BYTES:
        raise ValueError("expected a regular JSON file within the size limit")
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("input exceeds byte limit")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=no_duplicate_keys,
                      parse_constant=no_constants, parse_int=small_integer,
                      parse_float=no_floats)


def check(doc):
    if not isinstance(doc, dict):
        raise ValueError("expected a graph object")
    n, edges, colors = (doc.get(k) for k in ("n", "edges", "colors"))
    if type(n) is not int or not 4 <= n <= 64:
        raise ValueError("expected integer order in [4,64]")
    if not isinstance(edges, list) or len(edges) > n*(n-1)//2:
        raise ValueError("invalid edge list")
    if not isinstance(colors, list) or len(colors) != n or any(type(c) is not int or not 0 <= c < 4 for c in colors):
        raise ValueError("expected one color in [0,3] for each vertex")
    adj = [set() for _ in range(n)]
    for e in edges:
        if not isinstance(e, list) or len(e) != 2 or any(type(x) is not int for x in e):
            raise ValueError("expected pairs of integer vertices")
        a,b=e
        if not 0 <= a < b < n or b in adj[a]:
            raise ValueError("invalid or duplicate edge")
        if colors[a] == colors[b]:
            raise ValueError("improper four-coloring")
        adj[a].add(b)
        adj[b].add(a)
    # For each edge, shortest alternate endpoint path must have at least five edges.
    for a, ns in enumerate(adj):
        for b in ns:
            if a >= b:
                continue
            seen = {a}
            layer = {a}
            for _ in range(4):
                next_layer = {y for x in layer for y in adj[x] if (x,y) not in ((a,b),(b,a)) and y not in seen}
                if b in next_layer:
                    raise ValueError("cycle shorter than six")
                seen.update(next_layer)
                layer = next_layer
    assigned = [-1]*n
    nodes = 0
    def colorable(used):
        nonlocal nodes
        nodes += 1
        if nodes > 200_000:
            raise ValueError("three-color decision exceeded verifier budget; no verdict")
        best = (-1,-1)
        vertex = -1
        for u, us in enumerate(adj):
            if assigned[u] >= 0:
                continue
            mask = 0
            degree = 0
            for v in us:
                if assigned[v] < 0:
                    degree += 1
                else:
                    mask |= 1 << assigned[v]
            if mask == 7:
                return False
            rank = (mask.bit_count(), degree)
            if rank > best:
                vertex, best, forbidden = u, rank, mask
        if vertex < 0:
            return True
        for c in range(min(3, used+1)):
            if not forbidden & (1 << c):
                assigned[vertex] = c
                if colorable(max(used,c+1)):
                    return True
        assigned[vertex] = -1
        return False
    if colorable(0):
        raise ValueError("graph is three-colorable")
    return n

def negative_controls(doc):
    return [
        dict(doc, edges=doc["edges"] + doc["edges"][:1]),
        dict(doc, edges=[]),
        dict(doc, colors=[0]*doc["n"]),
        {"n": 4, "edges": [[0,1],[0,2],[1,2]], "colors": [0,1,2,3]},
    ]

def main():
    p = argparse.ArgumentParser()
    p.add_argument("candidate", type=Path, nargs="?")
    p.add_argument("--self-test", action="store_true")
    p.add_argument("--require-improvement", action="store_true")
    args = p.parse_args()
    try:
        if args.self_test:
            doc = load(BASELINE_PATH)
            if check(doc) != BASELINE:
                raise ValueError("baseline score mismatch")
            for mutant in negative_controls(doc):
                try:
                    check(mutant)
                except ValueError:
                    continue
                raise ValueError("negative control passed")
            print("Self-test passed")
        else:
            if args.candidate is None:
                p.error("provide candidate or --self-test")
            score = check(load(args.candidate))
            if args.require_improvement and score >= BASELINE:
                raise ValueError("does not beat the pinned baseline")
            print(json.dumps({"verified": True, "metric_value": score}))
    except (OSError, ValueError, RecursionError) as ex:
        print(f"ERROR: {ex}", file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
