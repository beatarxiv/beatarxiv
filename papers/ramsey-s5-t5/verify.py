#!/usr/bin/env python3
"""Exact verifier for classical Ramsey number R(5, 5) (baseline 43 from Exoo 1989 / McKay-Radziszowski 1997; upper bound 46 from arXiv:2409.15709)."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

CLIQUE_S = 5
IND_T = 5
BASELINE = 43  # R(5, 5) >= 43 from a 42-vertex K_5-free, I_5-free graph
MAX_BYTES = 1_000_000
MAX_N = 64
BASELINE_FILE = Path(__file__).resolve().parent / "data" / "exoo_mckay_r55_n42.json"


def _is_strict_int(x: Any) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def _no_dup_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k, v in pairs:
        if k in out:
            raise ValueError(f"duplicate JSON key {k!r}")
        out[k] = v
    return out


def _no_nonfinite(token: str) -> Any:
    raise ValueError(f"non-finite JSON constant {token!r} is not allowed")


def _find_clique(adj: list[int], k: int) -> list[int] | None:
    """Return a k-clique as a list of vertex indices, or None if no k-clique exists."""
    n = len(adj)

    def _search(cand: int, remaining: int, chosen: list[int]) -> list[int] | None:
        if remaining == 0:
            return list(chosen)
        if cand.bit_count() < remaining:
            return None
        while cand:
            lsb = cand & -cand
            v = lsb.bit_length() - 1
            cand ^= lsb
            chosen.append(v)
            hit = _search(cand & adj[v], remaining - 1, chosen)
            if hit is not None:
                return hit
            chosen.pop()
            if cand.bit_count() < remaining:
                return None
        return None

    return _search((1 << n) - 1, k, [])


def verify_candidate(doc: Any) -> tuple[bool, list[str], int]:
    """Validate a simple graph on n vertices with no K_5 and no independent set of size 5. Returns (ok, errors, n + 1)."""
    if not isinstance(doc, dict):
        return False, ["root must be a JSON object"], 0

    s = doc.get("s")
    t = doc.get("t")
    n = doc.get("n")
    if not _is_strict_int(s) or s != CLIQUE_S:
        return False, [f"s must be exact integer {CLIQUE_S}"], 0
    if not _is_strict_int(t) or t != IND_T:
        return False, [f"t must be exact integer {IND_T}"], 0
    if not _is_strict_int(n) or n < 1 or n > MAX_N:
        return False, [f"n must be an exact integer in 1..{MAX_N}"], 0

    edges_raw = doc.get("edges")
    if not isinstance(edges_raw, list):
        return False, ["edges must be a list of [u, v] pairs"], 0
    max_edges = n * (n - 1) // 2
    if len(edges_raw) > max_edges:
        return False, [f"simple graph on {n} vertices has at most {max_edges} edges"], 0

    adj = [0] * n
    seen: set[tuple[int, int]] = set()
    for idx, edge in enumerate(edges_raw):
        if not isinstance(edge, list) or len(edge) != 2:
            return False, [f"edges[{idx}] must be a 2-element list [u, v]"], 0
        u, v = edge
        if not _is_strict_int(u) or not _is_strict_int(v):
            return False, [f"edges[{idx}] endpoints must be exact integers"], 0
        if u < 0 or u >= n or v < 0 or v >= n:
            return False, [f"edges[{idx}] endpoints must be in 0..{n - 1}"], 0
        if u == v:
            return False, [f"edges[{idx}] is a self-loop [{u}, {v}]"], 0
        canon = (u, v) if u < v else (v, u)
        if canon in seen:
            return False, [f"duplicate edge {list(canon)}"], 0
        seen.add(canon)
        adj[u] |= 1 << v
        adj[v] |= 1 << u

    clique = _find_clique(adj, CLIQUE_S)
    if clique is not None:
        return False, [f"graph contains K_{CLIQUE_S} on vertices {clique}"], 0

    full = (1 << n) - 1
    comp = [full ^ adj[v] ^ (1 << v) for v in range(n)]
    ind_set = _find_clique(comp, IND_T)
    if ind_set is not None:
        return False, [f"graph contains independent set of size {IND_T} on vertices {ind_set}"], 0

    return True, [], n + 1


def beats_baseline(value: int) -> bool:
    return value > BASELINE


def self_test() -> int:
    try:
        baseline_doc = json.loads(BASELINE_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"SELF-TEST FAILED: cannot load baseline {BASELINE_FILE}: {exc}", file=sys.stderr)
        return 1

    ok, errs, val = verify_candidate(baseline_doc)
    if not ok or val != BASELINE:
        print(f"SELF-TEST FAILED (baseline): ok={ok} val={val} errs={errs}", file=sys.stderr)
        return 1

    if beats_baseline(val):
        print("SELF-TEST FAILED: baseline counted as an improvement", file=sys.stderr)
        return 1

    base_edges = [list(e) for e in baseline_doc["edges"]]
    base_n = baseline_doc["n"]

    # Negative control 1: inject a K_5 on vertices {0, 1, 2, 3, 4}
    k5_set = {tuple(e) for e in base_edges}
    for u in range(5):
        for v in range(u + 1, 5):
            k5_set.add((u, v))
    # Negative control 2: inject an independent set of size 5 on {0, 1, 2, 3, 4}
    i5_edges = [e for e in base_edges if not (e[0] < 5 and e[1] < 5)]
    # Negative control 3: duplicate edge
    bad_dup = base_edges + [base_edges[0]]
    # Negative control 4: self-loop
    bad_loop = [[0, 0]] + base_edges
    # Negative control 5: bool-as-int vertex
    bad_bool = [[False, True]] + base_edges[1:]

    negatives = {
        "contains K_5": {"s": CLIQUE_S, "t": IND_T, "n": base_n, "edges": [list(e) for e in sorted(k5_set)]},
        "contains I_5": {"s": CLIQUE_S, "t": IND_T, "n": base_n, "edges": i5_edges},
        "duplicate edge": {"s": CLIQUE_S, "t": IND_T, "n": base_n, "edges": bad_dup},
        "self-loop": {"s": CLIQUE_S, "t": IND_T, "n": base_n, "edges": bad_loop},
        "bool as int": {"s": CLIQUE_S, "t": IND_T, "n": base_n, "edges": bad_bool},
        "wrong root type": base_edges,
    }
    for name, doc in negatives.items():
        if verify_candidate(doc)[0]:
            print(f"SELF-TEST FAILED: negative control '{name}' was accepted", file=sys.stderr)
            return 1

    print(f"OK: baseline R(5,5) >= {val} verified, {len(negatives) + 1} rejection controls rejected.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", nargs="?", type=Path)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument(
        "--require-improvement",
        action="store_true",
        help="Fail unless the witness beats the pinned paper baseline.",
    )
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.candidate is None:
        parser.error("provide a candidate JSON or use --self-test")

    try:
        if not args.candidate.is_file():
            print(f"ERROR: {args.candidate} is not a regular file", file=sys.stderr)
            return 1
        if args.candidate.stat().st_size > MAX_BYTES:
            print(f"ERROR: {args.candidate} exceeds {MAX_BYTES} bytes", file=sys.stderr)
            return 1
        doc = json.loads(
            args.candidate.read_text(encoding="utf-8"),
            object_pairs_hook=_no_dup_pairs,
            parse_constant=_no_nonfinite,
        )
    except (OSError, ValueError, UnicodeDecodeError, RecursionError) as exc:
        print(f"ERROR: cannot read {args.candidate}: {exc}", file=sys.stderr)
        return 1

    ok, errs, val = verify_candidate(doc)
    if not ok:
        for err in errs:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1

    if args.require_improvement and not beats_baseline(val):
        print(f"ERROR: valid witness ({val}) does not beat the paper baseline {BASELINE}", file=sys.stderr)
        return 1

    print(json.dumps({"verified": True, "metric_value": val}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
