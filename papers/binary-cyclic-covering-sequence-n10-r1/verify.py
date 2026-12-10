#!/usr/bin/env python3
"""Exact checker for binary cyclic (10,1)-covering sequences."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

N = 10
BASELINE = "0000101000000001010010110010100101111101001011011100110110111011110001110111111011101111001001111110010000111100100010111001000110000010001101010100011010011000110100000001101"


def verify_candidate(doc, require_improvement=False):
    if not isinstance(doc, dict) or set(doc) != {"word"}:
        return False, ['expected a JSON object with just the "word" key'], 0
    word = doc["word"]
    if isinstance(word, str) and len(word) > 1_000_000:
        return False, ["word must be at most 1,000,000 bits (resource cap)"], 0
    if not isinstance(word, str) or len(word) < N or set(word) - {"0", "1"}:
        return False, ["word must contain at least ten binary digits"], 0

    wrapped = word + word[:N - 1]
    windows = {int(wrapped[i:i+N], 2) for i in range(len(word))}
    covered = windows | {w ^ (1 << j) for w in windows for j in range(N)}
    missing = sorted(set(range(1 << N)) - covered)
    if missing:
        return False, [f"{len(missing)} uncovered words; first is {missing[0]:010b}"], len(word)
    if require_improvement and len(word) >= len(BASELINE):
        return False, [f"length {len(word)} does not beat pinned length {len(BASELINE)}"], len(word)
    return True, [], len(word)


def self_test():
    cases = [
        ({"word": BASELINE}, False, True, 175),
        ({"word": BASELINE}, True, False, 175),
        # fewer than 94 windows cannot cover 1,024 words with 11-word balls
        ({"word": BASELINE[:93]}, False, False, 93),
        ({"word": "0" * 175}, False, False, 175),
        ({"word": "01" * 500}, False, False, 1000),
        ({"word": "2" + BASELINE}, False, False, 0),
        ({"word": list(BASELINE)}, False, False, 0),
        ({"word": BASELINE, "length": 1}, False, False, 0),
    ]
    for doc, strict, success, length in cases:
        ok, errors, actual = verify_candidate(doc, strict)
        if (ok, actual) != (success, length):
            print(f"SELF-TEST FAIL: expected {(success, length)}, got {(ok, actual)}: {errors}", file=sys.stderr)
            return 1
    print("OK: pinned 175-bit baseline and seven rejection controls")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", nargs="?", type=Path)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--require-improvement", action="store_true",
                        help="Require a strict improvement over the pinned 175-bit paper baseline."
                             " Not the live record: scripts/check_witness.py checks that.")
    args = parser.parse_args(argv)
    if args.self_test:
        return self_test()
    if args.candidate is None:
        parser.error("provide a candidate JSON or use --self-test")
    try:
        if args.candidate.stat().st_size > 2_000_000:
            print("ERROR: candidate file exceeds 2,000,000 bytes", file=sys.stderr)
            return 1
        doc = json.loads(args.candidate.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    ok, errors, score = verify_candidate(doc, args.require_improvement)
    if not ok:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(json.dumps({"verified": True, "metric_value": score, "covered": 1024}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
