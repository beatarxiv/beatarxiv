#!/usr/bin/env python3
"""Exact truth-table verifier for 5-term binary polynomial multiplication multiplicative complexity.

Evaluates an unrestricted Boolean circuit over {XOR, AND, NOT} on all 2^10 = 1024 inputs
in bit-parallel integer arithmetic and counts the number of 2-input AND gates.
Pinned baseline: 13 AND gates (Montgomery division-free construction; open unrestricted
Boolean problem in arXiv:2608.30238 Section 10).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

BASELINE = 13
N_TERMS = 5
N_INPUTS = 2 * N_TERMS  # 10: a_0..a_4, b_0..b_4
N_OUTPUTS = 2 * N_TERMS - 1  # 9: c_0..c_8
FULL_MASK = (1 << (1 << N_INPUTS)) - 1
MAX_BYTES = 1_000_000
MAX_GATES = 10_000
BASELINE_PATH = Path(__file__).resolve().parent / "data" / "baseline_and13.json"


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
    total_bits = 1 << N_INPUTS
    inputs: list[int] = []
    for i in range(N_INPUTS):
        half = 1 << i
        mask = ((1 << half) - 1) << half
        step = half << 1
        while step < total_bits:
            mask |= mask << step
            step <<= 1
        inputs.append(mask)

    targets = [0] * N_OUTPUTS
    for i in range(N_TERMS):
        for j in range(N_TERMS):
            targets[i + j] ^= inputs[i] & inputs[N_TERMS + j]
    return inputs, targets


def verify_candidate(doc: Any) -> tuple[bool, list[str], int]:
    """Verify an XOR-AND-NOT circuit for Mul_5: F_2^10 -> F_2^9. Returns (ok, errors, and_count)."""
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
            return False, [f"output c_{out_idx} does not match Mul_5 over F_2^10"], 0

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
    for g in bad_and_to_xor["gates"]:
        if g["op"] == "AND":
            g["op"] = "XOR"
            break

    bad_bool = json.loads(json.dumps(baseline_doc))
    bad_bool["gates"][0]["in"][0] = False

    bad_op = json.loads(json.dumps(baseline_doc))
    bad_op["gates"][0]["op"] = "OR"

    bad_cycle = json.loads(json.dumps(baseline_doc))
    bad_cycle["gates"][0]["in"] = [0, 10]

    bad_outputs = json.loads(json.dumps(baseline_doc))
    bad_outputs["outputs"][0] = bad_outputs["outputs"][1]

    negatives = {
        "replaced AND with XOR": bad_and_to_xor,
        "bool as wire index": bad_bool,
        "disallowed OR gate": bad_op,
        "forward/cyclic wire reference": bad_cycle,
        "wrong output wire": bad_outputs,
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
        help="Fail unless the witness beats the pinned paper baseline (< 13 AND gates).",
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
