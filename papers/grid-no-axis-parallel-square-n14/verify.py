#!/usr/bin/env python3
"""Exact verifier for 14 by 14 grid subsets with no axis-parallel square.

A witness lists distinct points [x, y] with 0 <= x, y < 14. No four of them may be the
corners (x, y), (x+d, y), (x, y+d), (x+d, y+d) of a square with side d >= 1. Tilted
squares are allowed. The score is the number of points. OEIS A227133 gives the lower
bound 112, found by Peter Karpov.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

SIDE = 14
BASELINE = 112
MAX_BYTES = 32_768
HERE = Path(__file__).resolve().parent
FIXTURE = "data/baseline.json"


def _is_strict_int(x: Any) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def _no_dup_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"duplicate JSON key {key!r}")
        out[key] = value
    return out


def _no_nonfinite(token: str) -> Any:
    raise ValueError(f"non-finite JSON constant {token!r} is not allowed")


def parse(data: bytes) -> Any:
    if len(data) > MAX_BYTES:
        raise ValueError(f"witness exceeds {MAX_BYTES} bytes")
    return json.loads(data.decode("utf-8"), object_pairs_hook=_no_dup_pairs,
                      parse_constant=_no_nonfinite)


def read_witness(path: Path) -> Any:
    if not path.is_file():
        raise ValueError(f"{path} is not a regular file")
    with path.open("rb") as source:
        return parse(source.read(MAX_BYTES + 1))


def score(doc: Any) -> int:
    """Return the number of points, or raise ValueError when the set is invalid."""
    if not isinstance(doc, dict) or set(doc) != {"points"}:
        raise ValueError("root must be an object with the single key 'points'")
    raw = doc["points"]
    if not isinstance(raw, list) or not 1 <= len(raw) <= SIDE * SIDE:
        raise ValueError(f"points must be a list of 1 to {SIDE * SIDE} points")
    points: set[tuple[int, int]] = set()
    for item in raw:
        if not isinstance(item, list) or len(item) != 2 or not all(
                _is_strict_int(v) and 0 <= v < SIDE for v in item):
            raise ValueError(f"each point must be [x, y] with integers from 0 to {SIDE - 1}")
        x, y = item
        if (x, y) in points:
            raise ValueError(f"point ({x}, {y}) is listed twice")
        points.add((x, y))
    for d in range(1, SIDE):
        for x in range(SIDE - d):
            for y in range(SIDE - d):
                if points.issuperset(((x, y), (x + d, y), (x, y + d), (x + d, y + d))):
                    raise ValueError(f"square of side {d} with lowest corner ({x}, {y})")
    return len(points)


def beats_baseline(value: int) -> bool:
    return value > BASELINE


def self_test() -> int:
    payload = (HERE / FIXTURE).read_bytes()
    pins = json.loads((HERE / "data" / "pins.json").read_text(encoding="utf-8"))
    if hashlib.sha256(payload).hexdigest() != pins["files"][FIXTURE]:
        raise ValueError("baseline SHA-256 mismatch")
    baseline = parse(payload)
    value = score(baseline)
    if value != BASELINE or beats_baseline(value):
        raise ValueError("the pinned baseline scored incorrectly")
    allowed = {
        "tilted square": [[1, 0], [0, 1], [2, 1], [1, 2]],
        "rectangle": [[0, 0], [2, 0], [0, 1], [2, 1]],
    }
    for name, points in allowed.items():
        if score({"points": points}) != len(points):
            raise ValueError(f"the allowed {name} scored incorrectly")

    points = baseline["points"]
    x0, y0 = points[0]  # (1, 0), so True and 1.0 below stand for the same coordinate
    last = SIDE - 1
    controls: dict[str, Any] = {
        "baseline plus (3, 3), a square of side 8": {"points": [*points, [3, 3]]},
        "smallest square in the far corner": {
            "points": [[x, y] for x in (last - 1, last) for y in (last - 1, last)]},
        "largest square": {"points": [[x, y] for x in (0, last) for y in (0, last)]},
        "repeated point": {"points": [*points, points[0]]},
        "bool coordinate": {"points": [[bool(x0), y0], *points[1:]]},
        "float coordinate": {"points": [[float(x0), y0], *points[1:]]},
        "string coordinate": {"points": [[str(x0), y0], *points[1:]]},
        "coordinate above the grid": {"points": [[SIDE, 0]]},
        "negative coordinate": {"points": [[-1, 0]]},
        "three coordinates": {"points": [[0, 0, 0]]},
        "point that is not a list": {"points": [0]},
        "empty set": {"points": []},
        "points as an object": {"points": {"0": 0}},
        "extra key": {**baseline, "n": SIDE},
        "bare list": points,
    }
    for name, doc in controls.items():
        try:
            score(doc)
        except ValueError:
            continue
        raise ValueError(f"negative control '{name}' was accepted")
    malformed = {
        "duplicate JSON key": b'{"points": [[0, 0]], "points": [[0, 0]]}',
        "non-finite constant": b'{"points": [[NaN, 0]]}',
        "invalid UTF-8": b'{"points": [[0, 0]]}\xff',
        "oversized file": b'{"points": [[0, 0]]}' + b" " * MAX_BYTES,
    }
    for name, data in malformed.items():
        try:
            parse(data)
        except ValueError:
            continue
        raise ValueError(f"malformed input '{name}' was accepted")
    print(f"OK: baseline {value} verified, {len(controls) + len(malformed)} negative controls rejected.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", nargs="?", type=Path)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--require-improvement", action="store_true",
                        help="Fail unless the witness beats the pinned baseline "
                             "(not the live record; scripts/check_witness.py checks that).")
    args = parser.parse_args(argv)
    if not args.self_test and args.candidate is None:
        parser.error("provide a candidate JSON or use --self-test")
    try:
        if args.self_test:
            return self_test()
        value = score(read_witness(args.candidate))
        if args.require_improvement and not beats_baseline(value):
            raise ValueError(f"valid witness ({value}) does not beat the pinned baseline {BASELINE}")
    except (OSError, ValueError, KeyError, RecursionError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({"verified": True, "metric_value": value}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
