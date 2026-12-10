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
    """Validate a distinct covering system with exact minimum modulus 8. Returns (ok, errors, lcm)."""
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

    if MIN_MODULUS not in seen_moduli:
        return False, [f"covering system must include exact minimum modulus {MIN_MODULUS}"], 0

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
    # Negative control 6: valid distinct covering system with all moduli >= 9 (missing exact min modulus 8)
    valid_min9_congs = [
        [0, 9], [1, 10], [2, 12], [4, 14], [7, 15], [8, 16], [3, 18], [13, 20],
        [13, 21], [20, 24], [0, 25], [6, 27], [15, 28], [17, 30], [16, 32], [14, 35],
        [30, 36], [23, 40], [10, 42], [42, 45], [11, 48], [5, 50], [24, 54], [12, 56],
        [29, 60], [58, 63], [19, 70], [12, 72], [10, 75], [3, 80], [22, 84], [79, 90],
        [32, 96], [45, 100], [28, 105], [42, 108], [36, 112], [119, 120], [16, 126], [69, 135],
        [59, 140], [48, 144], [35, 150], [15, 160], [166, 168], [140, 175], [109, 180], [163, 189],
        [165, 200], [196, 210], [204, 216], [64, 224], [60, 225], [43, 240], [226, 252], [159, 270],
        [179, 280], [28, 288], [295, 300], [4, 315], [250, 336], [165, 350], [123, 360], [100, 378],
        [65, 400], [70, 420], [96, 432], [95, 450], [179, 480], [418, 504], [40, 525], [409, 540],
        [204, 560], [95, 600], [289, 630], [544, 672], [420, 675], [115, 700], [515, 720], [604, 756],
        [265, 800], [148, 840], [35, 864], [815, 900], [94, 945], [82, 1008], [280, 1050], [49, 1080],
        [876, 1120], [665, 1200], [739, 1260], [645, 1350], [415, 1400], [1379, 1440], [250, 1512], [1140, 1575],
        [1660, 1680], [395, 1800], [1849, 1890], [754, 2016], [1120, 2100], [589, 2160], [1465, 2400], [419, 2520],
        [215, 2700], [2515, 2800], [2770, 3024], [915, 3150], [316, 3360], [1415, 3600], [1669, 3780], [2515, 4200],
        [2339, 4320], [2015, 4725], [3299, 5040], [3815, 5400], [4415, 5600], [3778, 6048], [215, 6300], [2265, 7200],
        [589, 7560], [3915, 8400], [9449, 9450], [6659, 10080], [10259, 10800], [10415, 12600], [3779, 15120], [4115, 16800],
    ]
    min9_lcm = math.lcm(*(m for _, m in valid_min9_congs))
    min9_cov = bytearray(min9_lcm)
    for r, m in valid_min9_congs:
        min9_cov[r:min9_lcm:m] = b"\x01" * ((min9_lcm - 1 - r) // m + 1)
    if min9_cov.find(0) != -1 or min(m for _, m in valid_min9_congs) < 9:
        print("SELF-TEST FAILED: min-9 control is not a valid covering system", file=sys.stderr)
        return 1

    negatives = {
        "incomplete cover": {"min_modulus": MIN_MODULUS, "congruences": bad_uncovered},
        "duplicate modulus": {"min_modulus": MIN_MODULUS, "congruences": bad_dup},
        "modulus below 8": {"min_modulus": MIN_MODULUS, "congruences": bad_small_mod},
        "bool as int": {"min_modulus": MIN_MODULUS, "congruences": bad_bool},
        "residue out of range": {"min_modulus": MIN_MODULUS, "congruences": bad_res},
        "valid min-9 cover missing modulus 8": {"min_modulus": MIN_MODULUS, "congruences": valid_min9_congs},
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
