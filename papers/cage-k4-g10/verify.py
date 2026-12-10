#!/usr/bin/env python3
"""Exact verifier for small 4-regular graphs of girth 10 (the cage problem, n(4, 10)).

n(k, g) is the smallest number of vertices of a k-regular graph whose shortest cycle has
length exactly g. A witness is a simple graph on vertices 0..n-1 given by its edge list;
it is accepted when every vertex has exactly 4 neighbours and the girth is exactly 10.
metric_value is n, so smaller is better. Published baseline: n = 320 (arXiv:2511.07247,
Table 2). That graph is GPL-3.0 data, so only its SHA-256 is pinned here; see README.md.

Zero third-party dependencies, integer arithmetic only. Never relies on `assert`, so the
rejection controls stay active under `python -O`.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

DEGREE = 4
GIRTH = 10
BASELINE = 320
MAX_N = 5_000
MAX_BYTES = 2_000_000
PROBLEM_DIR = Path(__file__).resolve().parent
BASELINE_RECORD = PROBLEM_DIR / "data" / "baseline.json"
BASELINE_SHA256 = "8f06a031d5ac073199426fd4a73544278eda86618ce1e188943e6f92a4f0ccdf"
EXAMPLE_PATH = PROBLEM_DIR / "data" / "example_n3420.json"
EXAMPLE_VALUE = 3420


def _is_strict_int(x: Any) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def check_regular_girth(n: int, edges: list[tuple[int, int]], degree: int, girth: int) -> str:
    """Return "" when the simple graph is degree-regular with girth exactly `girth`, else the reason."""
    adj: list[list[int]] = [[] for _ in range(n)]
    seen: set[tuple[int, int]] = set()
    for u, v in edges:
        if u == v:
            return f"loop at vertex {u}"
        key = (u, v) if u < v else (v, u)
        if key in seen:
            return f"edge {key[0]}-{key[1]} is listed more than once"
        seen.add(key)
        adj[u].append(v)
        adj[v].append(u)
    for v in range(n):
        if len(adj[v]) != degree:
            return f"vertex {v} has degree {len(adj[v])}, expected {degree}"

    # Shortest cycle by breadth-first search from every vertex. A non-tree edge {u, v} seen
    # while scanning u closes a walk of length dist[u] + dist[v] + 1 >= 2 * dist[u] + 1, so
    # the search from one source can stop once that cannot beat the best length so far.
    # Starting from girth + 1 keeps every search within radius girth / 2.
    best = girth + 1
    dist = [-1] * n
    parent = [-1] * n
    for source in range(n):
        touched = [source]
        dist[source] = 0
        head = 0
        while head < len(touched):
            u = touched[head]
            head += 1
            du = dist[u]
            if 2 * du + 1 >= best:
                break
            for v in adj[u]:
                if dist[v] < 0:
                    dist[v] = du + 1
                    parent[v] = u
                    touched.append(v)
                elif parent[u] != v:
                    length = du + dist[v] + 1
                    if length < best:
                        best = length
        for v in touched:
            dist[v] = -1
            parent[v] = -1
        if best < girth:
            return f"the graph has a cycle of length {best}, shorter than {girth}"
    if best > girth:
        return f"the graph has no cycle of length {girth} or less, so its girth is not {girth}"
    return ""


def _parse(doc: Any) -> tuple[str, int, list[tuple[int, int]]]:
    if not isinstance(doc, dict):
        return "root must be a JSON object", 0, []
    if not _is_strict_int(doc.get("k")) or doc["k"] != DEGREE:
        return f"k must be the exact integer {DEGREE}", 0, []
    if not _is_strict_int(doc.get("g")) or doc["g"] != GIRTH:
        return f"g must be the exact integer {GIRTH}", 0, []
    n = doc.get("n")
    if not _is_strict_int(n) or n < 1:
        return "n must be a positive exact integer", 0, []
    if n > MAX_N:
        return f"n must be at most {MAX_N} (resource cap)", 0, []
    raw = doc.get("edges")
    if not isinstance(raw, list):
        return "edges must be a list of [u, v] pairs", 0, []
    if 2 * len(raw) != DEGREE * n:
        return f"a {DEGREE}-regular graph on {n} vertices has exactly {DEGREE * n // 2} edges", 0, []
    edges: list[tuple[int, int]] = []
    for e in raw:
        if not isinstance(e, list) or len(e) != 2 or not _is_strict_int(e[0]) or not _is_strict_int(e[1]):
            return "every edge must be a list of two exact integers", 0, []
        if not (0 <= e[0] < n and 0 <= e[1] < n):
            return f"edge {e} has an endpoint outside 0..{n - 1}", 0, []
        edges.append((e[0], e[1]))
    return "", n, edges


def verify_candidate(doc: Any) -> tuple[bool, list[str], int]:
    """Check a 4-regular graph of girth exactly 10. Returns (ok, errors, n)."""
    err, n, edges = _parse(doc)
    if err:
        return False, [err], 0
    err = check_regular_girth(n, edges, DEGREE, GIRTH)
    if err:
        return False, [err], 0
    return True, [], n


def canonical_sha256(doc: Any) -> str:
    """SHA-256 of a valid witness: 'n k g' then the edges 'u v' with u < v, sorted, one per line."""
    _, n, edges = _parse(doc)
    lines = [f"{n} {DEGREE} {GIRTH}"] + [f"{u} {v}" for u, v in sorted((min(e), max(e)) for e in edges)]
    return hashlib.sha256("\n".join(lines).encode("ascii")).hexdigest()


def beats_baseline(value: int) -> bool:
    return value < BASELINE


def self_test() -> int:
    def fail(msg: str) -> int:
        print(f"SELF-TEST FAILED: {msg}", file=sys.stderr)
        return 1

    err = _check_record()
    if err:
        return fail(err)

    # Known cages exercise the degree and girth routine at other parameters.
    petersen = [(i, (i + 1) % 5) for i in range(5)] + [(i, i + 5) for i in range(5)] + [(5 + i, 5 + (i + 2) % 5) for i in range(5)]
    heawood = [(i, (i + 1) % 14) for i in range(14)] + [(i, (i + 5) % 14) for i in range(0, 14, 2)]
    k5 = [(i, j) for i in range(5) for j in range(i + 1, 5)]
    k44 = [(i, 4 + j) for i in range(4) for j in range(4)]
    for name, n, edges, k, g in (("Petersen", 10, petersen, 3, 5), ("Heawood", 14, heawood, 3, 6), ("K5", 5, k5, 4, 3), ("K4,4", 8, k44, 4, 4)):
        if check_regular_girth(n, edges, k, g):
            return fail(f"{name} must be accepted as a ({k}, {g})-graph")
        if not check_regular_girth(n, edges, k, g + 1) or not check_regular_girth(n, edges, k, g - 1):
            return fail(f"{name} must be rejected for girth {g + 1} and girth {g - 1}")
        if not check_regular_girth(n, edges, k + 1, g):
            return fail(f"{name} must be rejected for degree {k + 1}")

    example, err = _load(EXAMPLE_PATH)
    if err:
        return fail(err)
    ok, errs, val = verify_candidate(example)
    if not ok or val != EXAMPLE_VALUE:
        return fail(f"example witness: ok={ok}, val={val}, errs={errs}")
    if beats_baseline(val) or canonical_sha256(example) == BASELINE_SHA256:
        return fail("the example witness must be larger than the baseline and must not be the baseline")

    def clone() -> Any:
        return json.loads(json.dumps(example))

    edges = [tuple(e) for e in example["edges"]]
    adj: dict[int, list[int]] = {}
    for u, v in edges:
        adj.setdefault(u, []).append(v)
        adj.setdefault(v, []).append(u)
    negatives: dict[str, Any] = {}

    doc = clone()
    doc["edges"].pop()
    negatives["one edge removed"] = doc

    doc = clone()
    doc["edges"][0] = list(doc["edges"][1])
    negatives["one edge listed twice in place of another"] = doc

    doc = clone()
    doc["edges"][0] = [doc["edges"][0][0], doc["edges"][0][0]]
    negatives["loop"] = doc

    # 4-regular but with a triangle: for a path a - b - c, replace edges a-x and c-y by a-c and x-y.
    a = 0
    b = adj[a][0]
    c = next(w for w in adj[b] if w != a)
    x = next(w for w in adj[a] if w != b)
    y = next(w for w in adj[c] if w != b and w != x and w not in adj[x])
    doc = clone()
    drop = {(min(a, x), max(a, x)), (min(c, y), max(c, y))}
    doc["edges"] = [list(e) for e in edges if (min(e), max(e)) not in drop] + [[a, c], [x, y]]
    negatives["4-regular graph with a triangle"] = doc

    doc = clone()
    doc["n"] = EXAMPLE_VALUE - 1
    negatives["n understated"] = doc

    doc = clone()
    doc["n"] = EXAMPLE_VALUE + 1
    negatives["n overstated"] = doc

    doc = clone()
    doc["edges"][0][0] = True
    negatives["bool as vertex"] = doc

    doc = clone()
    doc["edges"][0][0] = float(doc["edges"][0][0])
    negatives["float as vertex"] = doc

    doc = clone()
    doc["edges"][0] = [doc["edges"][0][0], EXAMPLE_VALUE]
    negatives["vertex out of range"] = doc

    doc = clone()
    doc["g"] = 9
    negatives["wrong girth parameter"] = doc

    doc = clone()
    doc["k"] = 3
    negatives["wrong degree parameter"] = doc

    negatives["K5 (girth 3)"] = {"k": 4, "g": 10, "n": 5, "edges": [list(e) for e in k5]}
    negatives["empty graph"] = {"k": 4, "g": 10, "n": 1, "edges": []}
    negatives["wrong root type"] = [example]

    for name, bad in negatives.items():
        if verify_candidate(bad)[0]:
            return fail(f"negative control '{name}' was accepted")

    print(
        f"OK: example graph on {val} vertices verified (baseline {BASELINE} is pinned by SHA-256 only), "
        f"4 known cages checked, {len(negatives)} rejection controls rejected."
    )
    return 0


def _load(path: Path) -> tuple[Any, str]:
    try:
        if not path.is_file():
            return None, f"{path} is not a regular file"
        if path.stat().st_size > MAX_BYTES:
            return None, f"{path} exceeds {MAX_BYTES} bytes"
        return json.loads(path.read_text(encoding="utf-8")), ""
    except (OSError, ValueError, RecursionError) as exc:
        return None, f"cannot read {path}: {exc}"


def _check_record() -> str:
    """The pinned baseline record must agree with the constants in this file."""
    record, err = _load(BASELINE_RECORD)
    if err:
        return err
    if not isinstance(record, dict):
        return "data/baseline.json must be a JSON object"
    if record.get("value") != BASELINE or record.get("witness_sha256") != BASELINE_SHA256:
        return "data/baseline.json disagrees with BASELINE or BASELINE_SHA256"
    return ""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", nargs="?", type=Path)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument(
        "--require-improvement",
        action="store_true",
        help=f"Fail unless the witness beats the pinned paper baseline {BASELINE}. "
        "scripts/check_witness.py compares with the live record.",
    )
    parser.add_argument(
        "--check-baseline",
        action="store_true",
        help="Also require the witness to be the published baseline itself (matched by SHA-256; see README.md).",
    )
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.candidate is None:
        parser.error("provide a candidate JSON or use --self-test")

    doc, err = _load(args.candidate)
    if err:
        print(f"ERROR: {err}", file=sys.stderr)
        return 1
    ok, errs, val = verify_candidate(doc)
    if not ok:
        for e in errs:
            print(f"ERROR: {e}", file=sys.stderr)
        return 1
    if args.check_baseline and (val != BASELINE or canonical_sha256(doc) != BASELINE_SHA256):
        print("ERROR: valid witness, but it is not the published baseline pinned by SHA-256", file=sys.stderr)
        return 1
    if args.require_improvement and not beats_baseline(val):
        print(f"ERROR: valid witness (value {val}) does not beat the paper baseline {BASELINE}", file=sys.stderr)
        return 1
    print(json.dumps({"verified": True, "metric_value": val}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
