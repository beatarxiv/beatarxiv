#!/usr/bin/env python3
"""Exact verifier for Affine cap sets in F3^9."""

import argparse
import hashlib
import json
from itertools import combinations
from pathlib import Path

BASELINE = 1104
MAX_POINTS = 3024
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
    points = doc.get("points")
    if not isinstance(points, list) or not 1 <= len(points) <= MAX_POINTS:
        raise ValueError(f"expected 1 to {MAX_POINTS} points")
    for p in points:
        if not isinstance(p, list) or len(p) != 9 or any(type(x) is not int or x not in (0, 1, 2) for x in p):
            raise ValueError("expected a nine-trit point")
    unique = set(map(tuple, points))
    if len(unique) != len(points):
        raise ValueError("duplicate point")
    for a, b in combinations(unique, 2):
        if tuple((-x - y) % 3 for x, y in zip(a, b)) in unique:
            raise ValueError("collinear triple")
    return len(unique)


def mutations(doc):
    points = doc["points"]
    return [
        {"points": [points[0], points[0]]},
        {"points": [[0] * 9, [1] * 9, [2] * 9]},
        {"points": [[False] * 9]},
        {"points": [[3] * 9]},
        {"points": [[0] * 8]},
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
