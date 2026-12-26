#!/usr/bin/env python3
"""Exhaustive 0-1 principle verifier for 19-channel sorting-network depth.

Adapted from the repository's 19-channel verifier; the baseline is the
87-comparator depth-11 network in Bert Dobbelaere's published catalog.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

BASELINE = 11
N_CHANNELS = 19
MAX_BYTES = 1_000_000
MAX_LAYERS = 200
BASELINE_PATH = Path(__file__).resolve().parent / "data" / "baseline_depth11.json"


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


def _is_strict_int(x: Any) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def _initial_wires(n: int) -> list[int]:
    """Build bit-parallel truth vectors for all 2^n binary inputs."""
    total_bits = 1 << n
    wires: list[int] = []
    for i in range(n):
        half = 1 << i
        mask = ((1 << half) - 1) << half
        step = half << 1
        while step < total_bits:
            mask |= mask << step
            step <<= 1
        wires.append(mask)
    return wires


def verify_candidate(doc: Any) -> tuple[bool, list[str], int]:
    """Check validity of an 19-channel sorting network. Returns (ok, errors, depth)."""
    if not isinstance(doc, dict):
        return False, ["root must be a JSON object"], 0

    n = doc.get("n")
    if not _is_strict_int(n) or n != N_CHANNELS:
        return False, [f"n must be the exact integer {N_CHANNELS}"], 0

    layers = doc.get("layers")
    if not isinstance(layers, list) or not layers:
        return False, ["layers must be a non-empty list of parallel comparator layers"], 0
    if len(layers) > MAX_LAYERS:
        return False, [f"at most {MAX_LAYERS} layers allowed (resource cap)"], 0

    parsed_layers: list[list[tuple[int, int]]] = []
    for l_idx, layer in enumerate(layers):
        if not isinstance(layer, list) or not layer:
            return False, [f"layers[{l_idx}] must be a non-empty list of comparators"], 0
        if len(layer) > N_CHANNELS // 2:
            return False, [f"layers[{l_idx}] has too many comparators for {N_CHANNELS} channels"], 0
        used_wires: set[int] = set()
        parsed_layer: list[tuple[int, int]] = []
        for c_idx, comp in enumerate(layer):
            if not isinstance(comp, list) or len(comp) != 2:
                return False, [f"layers[{l_idx}][{c_idx}] must be a 2-element list [u, v]"], 0
            u, v = comp
            if not _is_strict_int(u) or not _is_strict_int(v):
                return False, [f"layers[{l_idx}][{c_idx}] endpoints must be exact integers"], 0
            if not (0 <= u < v < N_CHANNELS):
                return (
                    False,
                    [f"layers[{l_idx}][{c_idx}] must satisfy 0 <= u < v < {N_CHANNELS}"],
                    0,
                )
            if u in used_wires or v in used_wires:
                return (
                    False,
                    [f"layers[{l_idx}] reuses a channel within the same parallel layer"],
                    0,
                )
            used_wires.add(u)
            used_wires.add(v)
            parsed_layer.append((u, v))
        parsed_layers.append(parsed_layer)

    # Exhaustive 0-1 principle check over all 2^19 binary inputs.
    wires = _initial_wires(N_CHANNELS)
    for layer in parsed_layers:
        for u, v in layer:
            a, b = wires[u], wires[v]
            wires[u] = a & b
            wires[v] = a | b

    for i in range(N_CHANNELS - 1):
        if (wires[i] & ~wires[i + 1]) != 0:
            return (
                False,
                [f"network fails to sort all 2^{N_CHANNELS} binary inputs (inversion at wires {i}, {i + 1})"],
                0,
            )

    return True, [], len(parsed_layers)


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

    # Negative controls
    bad_drop_layer = json.loads(json.dumps(baseline_doc))
    bad_drop_layer["layers"] = bad_drop_layer["layers"][:-1]

    bad_wire_conflict = json.loads(json.dumps(baseline_doc))
    bad_wire_conflict["layers"][0] = bad_wire_conflict["layers"][0] + [[0, 2]]

    bad_bool = json.loads(json.dumps(baseline_doc))
    bad_bool["layers"][0][0] = [False, True]

    bad_reversed = json.loads(json.dumps(baseline_doc))
    bad_reversed["layers"][0][0] = [1, 0]

    bad_wrong_n = json.loads(json.dumps(baseline_doc))
    bad_wrong_n["n"] = 17

    negatives = {
        "dropped final layer": bad_drop_layer,
        "wire conflict in same layer": bad_wire_conflict,
        "bool as int": bad_bool,
        "reversed comparator endpoints": bad_reversed,
        "wrong channel count": bad_wrong_n,
        "wrong root type": [baseline_doc],
    }
    for name, doc in negatives.items():
        if verify_candidate(doc)[0]:
            print(f"SELF-TEST FAILED: negative control '{name}' was accepted", file=sys.stderr)
            return 1

    print(f"OK: baseline depth {val} verified, {len(negatives) + 1} rejection controls rejected.")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", nargs="?", type=Path)
    p.add_argument("--self-test", action="store_true")
    p.add_argument(
        "--require-improvement",
        action="store_true",
        help="Fail unless the witness beats the pinned paper baseline (depth < 11).",
    )
    args = p.parse_args(argv)
    if args.self_test:
        return self_test()
    if args.candidate is None:
        p.error("provide a candidate JSON or use --self-test")
    try:
        doc = load(args.candidate)
    except (OSError, ValueError, RecursionError) as exc:
        print(f"ERROR: cannot read {args.candidate}: {exc}", file=sys.stderr)
        return 1

    ok, errs, val = verify_candidate(doc)
    if not ok:
        for e in errs:
            print(f"ERROR: {e}", file=sys.stderr)
        return 1
    if args.require_improvement and not beats_baseline(val):
        print(
            f"ERROR: valid witness (depth {val}) does not beat the paper baseline {BASELINE}",
            file=sys.stderr,
        )
        return 1
    print(json.dumps({"verified": True, "metric_value": val}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
