#!/usr/bin/env python3
"""Exact verifier for C_4-free subgraphs of the 8-dimensional hypercube Q_8 (baseline 682 from arXiv:2603.29127)."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

DIM = 8
NUM_VERTS = 1 << DIM  # 256
MAX_EDGES = DIM * (NUM_VERTS // 2)  # 1024 edges in Q_8
BASELINE = 682
MAX_BYTES = 1_000_000
BASELINE_FILE = Path(__file__).resolve().parent / "data" / "minamoto_2026_q8_682.json"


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


def verify_candidate(doc: Any) -> tuple[bool, list[str], int]:
    """Validate a C_4-free subgraph of Q_8. Returns (ok, errors, edge_count)."""
    if not isinstance(doc, dict):
        return False, ["root must be a JSON object"], 0

    n = doc.get("n")
    if not _is_strict_int(n) or n != DIM:
        return False, [f"n must be exact integer {DIM}"], 0

    edges_raw = doc.get("edges")
    if not isinstance(edges_raw, list):
        return False, ["edges must be a list of [u, v] pairs"], 0
    if len(edges_raw) > MAX_EDGES:
        return False, [f"Q_{DIM} has at most {MAX_EDGES} edges"], 0

    edge_set: set[tuple[int, int]] = set()
    for idx, edge in enumerate(edges_raw):
        if not isinstance(edge, list) or len(edge) != 2:
            return False, [f"edges[{idx}] must be a 2-element list [u, v]"], 0
        u, v = edge
        if not _is_strict_int(u) or not _is_strict_int(v):
            return False, [f"edges[{idx}] endpoints must be exact integers"], 0
        if u < 0 or u >= NUM_VERTS or v < 0 or v >= NUM_VERTS:
            return False, [f"edges[{idx}] endpoints must be in 0..{NUM_VERTS - 1}"], 0
        if u == v or (u ^ v).bit_count() != 1:
            return False, [f"edges[{idx}] = [{u}, {v}] is not a hypercube edge (Hamming distance != 1)"], 0
        canon = (u, v) if u < v else (v, u)
        if canon in edge_set:
            return False, [f"duplicate edge {list(canon)}"], 0
        edge_set.add(canon)

    # Every 4-cycle in Q_n is uniquely a 2-dimensional face {x, x^2^i, x^2^j, x^2^i^2^j}
    # where bits i and j of x are both 0 and 0 <= i < j < n.
    for i in range(DIM):
        bi = 1 << i
        for j in range(i + 1, DIM):
            bj = 1 << j
            mask = bi | bj
            for x in range(NUM_VERTS):
                if x & mask:
                    continue
                xi = x | bi
                xj = x | bj
                xij = x | mask
                if (
                    (x, xi) in edge_set
                    and (x, xj) in edge_set
                    and (xi, xij) in edge_set
                    and (xj, xij) in edge_set
                ):
                    return (
                        False,
                        [f"contains 4-cycle ({x}, {xi}, {xij}, {xj})"],
                        0,
                    )

    return True, [], len(edge_set)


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
    # Negative control 1: inject a 4-cycle (0, 1, 3, 2)
    c4_edges = {tuple(e) for e in base_edges}
    for e in ((0, 1), (0, 2), (1, 3), (2, 3)):
        c4_edges.add(e)
    # Negative control 2: duplicate edge
    bad_dup = base_edges + [base_edges[0]]
    # Negative control 3: non-hypercube edge (Hamming distance 2)
    bad_hamming = [[0, 3]] + base_edges[1:]
    # Negative control 4: bool-as-int vertex
    bad_bool = [[False, True]] + base_edges[1:]

    negatives = {
        "contains C_4": {"n": DIM, "edges": [list(e) for e in sorted(c4_edges)]},
        "duplicate edge": {"n": DIM, "edges": bad_dup},
        "non-hypercube edge": {"n": DIM, "edges": bad_hamming},
        "bool as int": {"n": DIM, "edges": bad_bool},
        "wrong root type": base_edges,
    }
    for name, doc in negatives.items():
        if verify_candidate(doc)[0]:
            print(f"SELF-TEST FAILED: negative control '{name}' was accepted", file=sys.stderr)
            return 1

    print(f"OK: baseline ex(Q_8, C_4) >= {val} verified, {len(negatives) + 1} rejection controls rejected.")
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
