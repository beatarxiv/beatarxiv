#!/usr/bin/env python3
"""Exact two-stamp prefix coverage with 25 denominations."""
import argparse
import hashlib
from itertools import combinations_with_replacement
import json
from pathlib import Path

BASELINE = 228
MAX_BYTES = 16_384
MAX_STAMP = 375


def score(doc, require_improvement=False):
    if not isinstance(doc, dict):
        raise ValueError("expected an object with denominations")
    stamps = doc.get("denominations")
    if not isinstance(stamps, list) or len(stamps) != 25:
        raise ValueError("expected exactly 25 denominations")
    if any(type(x) is not int or not 1 <= x <= MAX_STAMP for x in stamps):
        raise ValueError("denominations must be integers from 1 through 375")
    if len(set(stamps)) != 25:
        raise ValueError("denominations must be distinct")
    values = {a+b for a, b in combinations_with_replacement([0, *stamps], 2)}
    first_gap = next(n for n in range(1, 352) if n not in values)
    value = first_gap - 1
    if require_improvement and value <= BASELINE:
        raise ValueError("does not improve on the paper baseline")
    return value


def self_test():
    root = Path(__file__).resolve().parent
    raw = (root / "data/baseline.json").read_bytes()
    pins = json.loads((root / "data/pins.json").read_text(encoding="utf-8"))
    if hashlib.sha256(raw).hexdigest() != pins["files"]["data/baseline.json"]:
        raise ValueError("baseline hash mismatch")
    doc = json.loads(raw)
    if score(doc) != BASELINE:
        raise ValueError("baseline range does not match the paper")
    stamps = doc["denominations"]
    if score({"denominations": [375, *stamps[1:]]}) != 0:
        raise ValueError("prefix scoring ignored a hole at one")
    controls = [
        ({"denominations": [True, *stamps[1:]]}, False),
        ({"denominations": [stamps[1], *stamps[1:]]}, False),
        ({"denominations": stamps[:-1]}, False),
        ({"denominations": [376, *stamps[1:]]}, False),
        (doc, True),
    ]
    for sample, improve in controls:
        try:
            score(sample, improve)
        except ValueError:
            continue
        raise ValueError("invalid control accepted")
    print("OK: baseline and negative controls")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("candidate", nargs="?", type=Path)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--require-improvement", action="store_true")
    args = parser.parse_args()
    try:
        if args.self_test:
            self_test()
        elif args.candidate is not None:
            with args.candidate.open("rb") as stream:
                raw = stream.read(MAX_BYTES + 1)
            if len(raw) > MAX_BYTES:
                raise ValueError("candidate exceeds 16 KiB")
            value = score(json.loads(raw), args.require_improvement)
            print(json.dumps({"verified": True, "metric_value": value}))
        else:
            parser.error("expected a candidate or --self-test")
    except (OSError, ValueError, RecursionError) as exc:
        parser.exit(1, f"ERROR: {exc}\n")


if __name__ == "__main__":
    main()
