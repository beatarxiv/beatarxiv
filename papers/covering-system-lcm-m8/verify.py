#!/usr/bin/env python3
"""Exact verifier for distinct covering systems with minimum modulus 8 (baseline LCM 20160 from arXiv:2611.01282)."""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

MIN_MODULUS = 8
BASELINE = 20160  # minimize L = lcm(moduli)
MAX_BYTES = 1_000_000
MAX_CLASSES = 50_000
MAX_LCM = 500_000
BASELINE_FILE = Path(__file__).resolve().parent / "data" / "zhang_2026_m8_lcm20160.json"


def _is_strict_int(x: Any) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def verify_candidate(doc: Any) -> tuple[bool, list[str], int]:
    """Validate a distinct covering system with all moduli >= 8. Returns (ok, errors, lcm)."""
    if not isinstance(doc, dict):
        return False, ["root must be a JSON object"], 0

    min_mod = doc.get("min_modulus")
    if not _is_strict_int(min_mod) or min_mod != MIN_MODULUS:
        return False, [f"min_modulus must be exact integer {MIN_MODULUS}"], 0

    congruences = doc.get("congruences")
    if not isinstance(congruences, list) or not congruences:
        return False, ["congruences must be a non-empty list of [residue, modulus] pairs"], 0
    if len(congruences) > MAX_CLASSES:
        return False, [f"at most {MAX_CLASSES} congruences allowed (resource cap)"], 0

    seen_moduli: set[int] = set()
    parsed: list[tuple[int, int]] = []
    lcm_val = 1

    for idx, item in enumerate(congruences):
        if not isinstance(item, list) or len(item) != 2:
            return False, [f"congruences[{idx}] must be a 2-element list [residue, modulus]"], 0
        residue, modulus = item
        if not _is_strict_int(residue) or not _is_strict_int(modulus):
            return False, [f"congruences[{idx}] entries must be exact integers"], 0
        if modulus < MIN_MODULUS:
            return False, [f"congruences[{idx}] modulus {modulus} < minimum {MIN_MODULUS}"], 0
        if modulus in seen_moduli:
            return False, [f"duplicate modulus {modulus}"], 0
        if residue < 0 or residue >= modulus:
            return False, [f"congruences[{idx}] residue {residue} must be in 0..{modulus - 1}"], 0
        seen_moduli.add(modulus)
        lcm_val = math.lcm(lcm_val, modulus)
        if lcm_val > MAX_LCM:
            return False, [f"lcm exceeds resource cap {MAX_LCM}"], 0
        parsed.append((residue, modulus))

    # Exact coverage check over Z / (lcm_val Z)
    covered = bytearray(lcm_val)
    for residue, modulus in parsed:
        covered[residue:lcm_val:modulus] = b"\x01" * ((lcm_val - 1 - residue) // modulus + 1)

    uncovered_idx = covered.find(0)
    if uncovered_idx != -1:
        return False, [f"integer {uncovered_idx} (mod {lcm_val}) is not covered by any congruence"], 0

    return True, [], lcm_val


def beats_baseline(value: int) -> bool:
    return value < BASELINE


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

    base_congs = [list(pair) for pair in baseline_doc["congruences"]]
    # Negative control 1: drop one congruence class so coverage fails
    bad_uncovered = base_congs[:-1]
    # Negative control 2: duplicate modulus
    bad_dup = base_congs + [[0, base_congs[0][1]]]
    # Negative control 3: modulus below minimum (7 < 8)
    bad_small_mod = [[0, 7]] + base_congs
    # Negative control 4: bool-as-int residue
    bad_bool = [[True, base_congs[0][1]]] + base_congs[1:]
    # Negative control 5: residue out of range
    bad_res = [[base_congs[0][1], base_congs[0][1]]] + base_congs[1:]

    negatives = {
        "incomplete cover": {"min_modulus": MIN_MODULUS, "congruences": bad_uncovered},
        "duplicate modulus": {"min_modulus": MIN_MODULUS, "congruences": bad_dup},
        "modulus below 8": {"min_modulus": MIN_MODULUS, "congruences": bad_small_mod},
        "bool as int": {"min_modulus": MIN_MODULUS, "congruences": bad_bool},
        "residue out of range": {"min_modulus": MIN_MODULUS, "congruences": bad_res},
        "wrong root type": base_congs,
    }
    for name, doc in negatives.items():
        if verify_candidate(doc)[0]:
            print(f"SELF-TEST FAILED: negative control '{name}' was accepted", file=sys.stderr)
            return 1

    print(f"OK: baseline LCM={val} verified, {len(negatives) + 1} rejection controls rejected.")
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
        doc = json.loads(args.candidate.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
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
