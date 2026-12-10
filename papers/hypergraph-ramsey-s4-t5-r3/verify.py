#!/usr/bin/env python3
"""Exact verifier for Two-color 3-uniform Ramsey number R(4,5;3)."""

import argparse
import hashlib
import json
from itertools import combinations
from math import comb
from pathlib import Path

BASELINE = 37
MAX_VERTICES = 48
MAX_BYTES = 1_000_000


def _no_dup_pairs(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise ValueError(f"duplicate JSON key {k!r}")
        out[k] = v
    return out


def _no_nonfinite(token):
    raise ValueError(f"non-finite JSON constant {token!r} is not allowed")


def score(doc):
    n = doc.get("vertices")
    colors = doc.get("colors")
    if type(n) is not int or not 1 <= n <= MAX_VERTICES:
        raise ValueError(f"expected 1 to {MAX_VERTICES} vertices")
    if not isinstance(colors, str) or len(colors) != comb(n, 3) or set(colors) - {"0", "1"}:
        raise ValueError("expected one binary color per triple")
    red = {t for t, c in zip(combinations(range(n), 3), colors) if c == "0"}
    for subset in combinations(range(n), 4):
        if all(t in red for t in combinations(subset, 3)):
            raise ValueError("monochromatic color-0 four-set")
    for subset in combinations(range(n), 5):
        if all(t not in red for t in combinations(subset, 3)):
            raise ValueError("monochromatic color-1 five-set")
    return n


def mutations(doc):
    return [
        {"vertices": 4, "colors": "0000"},
        {"vertices": 5, "colors": "1" * 10},
        {"vertices": doc["vertices"], "colors": doc["colors"][:-1]},
        {"vertices": True, "colors": ""},
        {"vertices": 3, "colors": "2"},
        {"vertices": MAX_VERTICES + 1, "colors": "0" * comb(MAX_VERTICES + 1, 3)},
        [],
    ]


def check(doc, improvement=False):
    if not isinstance(doc, dict):
        raise ValueError("expected a JSON object")
    result = score(doc)
    if improvement and result <= BASELINE:
        raise ValueError("does not strictly improve on the pinned baseline")
    return result


def self_test():
    root = Path(__file__).resolve().parent
    pins = json.loads((root / "data/pins.json").read_text(encoding="utf-8"))
    raw = (root / "data/baseline.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != pins["files"]["data/baseline.json"]:
        raise ValueError("baseline hash mismatch")
    doc = json.loads(raw)
    if check(doc) != BASELINE:
        raise ValueError("wrong pinned value")
    for candidate, require_beat in [(m, False) for m in mutations(doc)] + [(doc, True)]:
        try:
            check(candidate, require_beat)
        except ValueError:
            continue
        raise ValueError("negative control accepted")
    print("OK: pinned baseline and negative controls")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("candidate", nargs="?", type=Path)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--require-improvement", action="store_true")
    args = parser.parse_args()
    try:
        if args.self_test:
            self_test()
        elif args.candidate:
            if not args.candidate.is_file():
                raise OSError(f"{args.candidate} is not a regular file")
            if args.candidate.stat().st_size > MAX_BYTES:
                raise ValueError(f"candidate exceeds {MAX_BYTES} bytes")
            with args.candidate.open("rb") as stream:
                data = stream.read(MAX_BYTES + 1)
            if len(data) > MAX_BYTES:
                raise ValueError(f"candidate exceeds {MAX_BYTES} bytes")
            text = data.decode("utf-8", errors="strict")
            value = check(
                json.loads(text, object_pairs_hook=_no_dup_pairs, parse_constant=_no_nonfinite),
                args.require_improvement,
            )
            print(json.dumps({"verified": True, "metric_value": value}))
        else:
            parser.error("expected a candidate or --self-test")
    except (OSError, ValueError, UnicodeDecodeError, RecursionError) as exc:
        parser.exit(1, f"ERROR: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
