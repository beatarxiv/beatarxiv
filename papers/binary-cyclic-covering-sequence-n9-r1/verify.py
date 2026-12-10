#!/usr/bin/env python3
"""Exact checker for binary cyclic (9,1)-covering sequences."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

BASELINE = "100001000010011010001001111001100111101011111110101010101100001010110111001011011101000001110"
WITNESS = "100001000010011010001001111001100111101011111110101010110000101011011100101101101000001110"
MAX_BYTES = 2_000_000


def _no_dup_pairs(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise ValueError(f"duplicate JSON key {k!r}")
        out[k] = v
    return out


def _no_nonfinite(token):
    raise ValueError(f"non-finite JSON constant {token!r} is not allowed")


def verify_candidate(doc, require_improvement=False):
    if not isinstance(doc, dict) or set(doc) != {"word"}:
        return False, ['expected a JSON object with just the "word" key'], 0
    word = doc["word"]
    if isinstance(word, str) and len(word) > 1_000_000:
        return False, ["word must be at most 1,000,000 bits (resource cap)"], 0
    if not isinstance(word, str) or len(word) < 9 or set(word) - {"0", "1"}:
        return False, ["word must contain at least nine binary digits"], 0

    wrapped = word + word[:8]
    windows = {int(wrapped[i:i+9], 2) for i in range(len(word))}
    covered = windows | {w ^ (1 << j) for w in windows for j in range(9)}
    missing = sorted(set(range(512)) - covered)
    if missing:
        return False, [f"{len(missing)} uncovered words; first is {missing[0]:09b}"], len(word)
    if require_improvement and len(word) >= len(BASELINE):
        return False, [f"length {len(word)} does not beat pinned length {len(BASELINE)}"], len(word)
    return True, [], len(word)


def self_test():
    cases = [
        ({"word": BASELINE}, False, True, 93),
        ({"word": WITNESS}, True, True, 90),
        ({"word": WITNESS[1:]}, False, False, 89),
        ({"word": BASELINE}, True, False, 93),
        ({"word": "2" + WITNESS}, False, False, 0),
    ]
    for doc, strict, success, length in cases:
        ok, errors, actual = verify_candidate(doc, strict)
        if (ok, actual) != (success, length):
            print(f"SELF-TEST FAIL: expected {(success, length)}, got {(ok, actual)}: {errors}", file=sys.stderr)
            return 1
    print("OK: pinned 93-bit baseline, 90-bit witness, and three rejection controls")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", nargs="?", type=Path)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--require-improvement", action="store_true",
                        help="Require a strict improvement over the pinned 93-bit paper baseline."
                             " Not the live record: scripts/check_witness.py checks that.")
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
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    ok, errors, score = verify_candidate(doc, args.require_improvement)
    if not ok:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(json.dumps({"verified": True, "metric_value": score, "covered": 512}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
