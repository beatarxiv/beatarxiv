#!/usr/bin/env python3
"""Exact truth-table verifier for the Fides-80 5-bit S-box multiplicative complexity.

Evaluates an unrestricted Boolean circuit over {XOR, AND, NOT} on all 2^5 = 32 inputs
in bit-parallel integer arithmetic and counts the number of 2-input AND gates.
Pinned baseline: 10 AND gates (arXiv:2405.20713 Appendix B-C, Figure 8).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

BASELINE = 10
N_INPUTS = 5
N_OUTPUTS = 5
FULL_MASK = (1 << (1 << N_INPUTS)) - 1  # 32-bit all-ones mask
MAX_BYTES = 1_000_000
MAX_GATES = 10_000
BASELINE_PATH = Path(__file__).resolve().parent / "data" / "baseline_and10.json"

# Exact Fides-80 5-bit S-box truth table (arXiv:2405.20713 Appendix B-C, Fig. 8),
# indexed by v = x0 + 2*x1 + 4*x2 + 8*x3 + 16*x4, output = y0 + 2*y1 + 4*y2 + 8*y3 + 16*y4.
FIDES_5BIT_TT = (
    1, 0, 25, 26, 17, 29, 21, 27,
    20, 5, 4, 23, 14, 18, 2, 28,
    15, 8, 6, 3, 13, 7, 24, 16,
    30, 9, 31, 10, 22, 12, 11, 19,
)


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


def _input_and_target_masks() -> tuple[list[int], list[int]]:
    inputs = [
        sum(((v >> i) & 1) << v for v in range(1 << N_INPUTS))
        for i in range(N_INPUTS)
    ]
    targets = [
        sum(((FIDES_5BIT_TT[v] >> i) & 1) << v for v in range(1 << N_INPUTS))
        for i in range(N_OUTPUTS)
    ]
    return inputs, targets


def verify_candidate(doc: Any) -> tuple[bool, list[str], int]:
    """Verify an XOR-AND-NOT circuit for the Fides-80 5-bit S-box. Returns (ok, errors, and_count)."""
    if not isinstance(doc, dict):
        return False, ["root must be a JSON object"], 0

    n_in = doc.get("inputs")
    if not _is_strict_int(n_in) or n_in != N_INPUTS:
        return False, [f"inputs must be the exact integer {N_INPUTS}"], 0

    gates = doc.get("gates")
    if not isinstance(gates, list):
        return False, ["gates must be a list"], 0
    if len(gates) > MAX_GATES:
        return False, [f"at most {MAX_GATES} gates allowed (resource cap)"], 0

    outputs = doc.get("outputs")
    if not isinstance(outputs, list) or len(outputs) != N_OUTPUTS:
        return False, [f"outputs must be a list of {N_OUTPUTS} wire indices"], 0

    wires, targets = _input_and_target_masks()
    and_count = 0

    for g_idx, gate in enumerate(gates):
        if not isinstance(gate, dict):
            return False, [f"gates[{g_idx}] must be a JSON object"], 0
        op = gate.get("op")
        ins = gate.get("in")
        if not isinstance(ins, list):
            return False, [f"gates[{g_idx}].in must be a list of wire indices"], 0
        cur_wire = N_INPUTS + g_idx

        if op in ("XOR", "AND"):
            if len(ins) != 2:
                return False, [f"gates[{g_idx}] ({op}) must have exactly 2 inputs"], 0
            u, v = ins
            if not _is_strict_int(u) or not _is_strict_int(v):
                return False, [f"gates[{g_idx}] wire indices must be exact integers"], 0
            if not (0 <= u < cur_wire and 0 <= v < cur_wire):
                return False, [f"gates[{g_idx}] references out-of-range wire index"], 0
            if op == "XOR":
                wires.append(wires[u] ^ wires[v])
            else:
                wires.append(wires[u] & wires[v])
                and_count += 1
        elif op == "NOT":
            if len(ins) != 1:
                return False, [f"gates[{g_idx}] (NOT) must have exactly 1 input"], 0
            u = ins[0]
            if not _is_strict_int(u) or not (0 <= u < cur_wire):
                return False, [f"gates[{g_idx}] references invalid wire index"], 0
            wires.append(FULL_MASK ^ wires[u])
        else:
            return False, [f"gates[{g_idx}].op must be 'XOR', 'AND', or 'NOT'"], 0

    total_wires = len(wires)
    for out_idx, w in enumerate(outputs):
        if not _is_strict_int(w) or not (0 <= w < total_wires):
            return False, [f"outputs[{out_idx}] is not a valid wire index"], 0
        if wires[w] != targets[out_idx]:
            return False, [f"output bit y_{out_idx} does not match Fides-80 5-bit S-box"], 0

    return True, [], and_count


def beats_baseline(value: int) -> bool:
    return value < BASELINE


def self_test() -> int:
    try:
        baseline_doc = json.loads(BASELINE_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"SELF-TEST FAILED (cannot load baseline): {exc}", file=sys.stderr)
        return 1

    ok, errs, val = verify_candidate(baseline_doc)
    if not ok or val != BASELINE:
        print(f"SELF-TEST FAILED (baseline): ok={ok}, val={val}, errs={errs}", file=sys.stderr)
        return 1
    if beats_baseline(val):
        print("SELF-TEST FAILED: baseline counted as an improvement", file=sys.stderr)
        return 1

    bad_and_to_xor = json.loads(json.dumps(baseline_doc))
    bad_and_to_xor["gates"][0]["op"] = "XOR"

    bad_bool = json.loads(json.dumps(baseline_doc))
    bad_bool["gates"][0]["in"][0] = False

    bad_op = json.loads(json.dumps(baseline_doc))
    bad_op["gates"][0]["op"] = "NAND"

    bad_cycle = json.loads(json.dumps(baseline_doc))
    bad_cycle["gates"][0]["in"] = [0, 5]

    bad_outputs = json.loads(json.dumps(baseline_doc))
    bad_outputs["outputs"] = bad_outputs["outputs"][::-1]

    negatives = {
        "replaced AND with XOR": bad_and_to_xor,
        "bool as wire index": bad_bool,
        "disallowed NAND gate": bad_op,
        "forward/cyclic wire reference": bad_cycle,
        "permuted output bits": bad_outputs,
        "wrong root type": [baseline_doc],
    }
    for name, doc in negatives.items():
        if verify_candidate(doc)[0]:
            print(f"SELF-TEST FAILED: negative control '{name}' was accepted", file=sys.stderr)
            return 1

    print(f"OK: baseline {val} AND gates verified, {len(negatives) + 1} rejection controls rejected.")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", nargs="?", type=Path)
    p.add_argument("--self-test", action="store_true")
    p.add_argument(
        "--require-improvement",
        action="store_true",
        help="Fail unless the witness beats the pinned paper baseline (< 10 AND gates).",
    )
    args = p.parse_args(argv)
    if args.self_test:
        return self_test()
    if args.candidate is None:
        p.error("provide a candidate JSON or use --self-test")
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
        for e in errs:
            print(f"ERROR: {e}", file=sys.stderr)
        return 1
    if args.require_improvement and not beats_baseline(val):
        print(
            f"ERROR: valid witness ({val} AND gates) does not beat the paper baseline {BASELINE}",
            file=sys.stderr,
        )
        return 1
    print(json.dumps({"verified": True, "metric_value": val}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
