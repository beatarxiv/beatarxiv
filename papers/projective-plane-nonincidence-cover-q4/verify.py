#!/usr/bin/env python3
"""Exact verifier for non-incidence rectangle covers of the projective plane PG(2, 4).

Points and lines are numbered 0 to 20. Point p lies on line l exactly when
(p - l) mod 21 is in the Singer difference set {0, 1, 4, 14, 16}. A witness lists
rectangles (A, B) in which no point of A lies on a line of B. Together they must cover
all 336 pairs (p, l) with p not on l. The score is the number of rectangles.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from itertools import combinations
from pathlib import Path
from typing import Any

SIZE = 21
DIFFERENCE_SET = frozenset({0, 1, 4, 14, 16})
# LINES_THROUGH[p] is the bitmask of the lines that contain point p.
LINES_THROUGH = tuple(
    sum(1 << l for l in range(SIZE) if (p - l) % SIZE in DIFFERENCE_SET) for p in range(SIZE)
)
ALL_LINES = (1 << SIZE) - 1
NONINCIDENT_PAIRS = SIZE * (SIZE - len(DIFFERENCE_SET))
BASELINE = 15
MAX_BYTES = 262_144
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


def read_witness(path: Path) -> Any:
    if not path.is_file():
        raise ValueError(f"{path} is not a regular file")
    with path.open("rb") as source:
        data = source.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError(f"{path} exceeds {MAX_BYTES} bytes")
    return json.loads(data.decode("utf-8"), object_pairs_hook=_no_dup_pairs,
                      parse_constant=_no_nonfinite)


def _indices(value: Any, name: str) -> list[int]:
    if not isinstance(value, list) or not 1 <= len(value) <= SIZE:
        raise ValueError(f"{name} must be a list of 1 to {SIZE} indices")
    if not all(_is_strict_int(v) and 0 <= v < SIZE for v in value):
        raise ValueError(f"{name} must contain integers from 0 to {SIZE - 1}")
    if len(set(value)) != len(value):
        raise ValueError(f"{name} repeats an index")
    return value


def score(doc: Any) -> int:
    """Return the number of rectangles, or raise ValueError when the cover is invalid."""
    if not isinstance(doc, dict) or set(doc) != {"rectangles"}:
        raise ValueError("root must be an object with the single key 'rectangles'")
    rectangles = doc["rectangles"]
    if not isinstance(rectangles, list) or not 1 <= len(rectangles) <= NONINCIDENT_PAIRS:
        raise ValueError(f"rectangles must be a list of 1 to {NONINCIDENT_PAIRS} rectangles")
    covered = [0] * SIZE
    for index, rectangle in enumerate(rectangles):
        if not isinstance(rectangle, dict) or set(rectangle) != {"points", "lines"}:
            raise ValueError(f"rectangle {index} must have exactly the keys 'points' and 'lines'")
        points = _indices(rectangle["points"], f"rectangle {index} points")
        lines = sum(1 << l for l in _indices(rectangle["lines"], f"rectangle {index} lines"))
        for p in points:
            if LINES_THROUGH[p] & lines:
                raise ValueError(f"rectangle {index} has point {p} on one of its lines")
            covered[p] |= lines
    for p in range(SIZE):
        missing = ALL_LINES & ~LINES_THROUGH[p] & ~covered[p]
        if missing:
            line = (missing & -missing).bit_length() - 1
            raise ValueError(f"point {p} and line {line} are not incident and not covered")
    return len(rectangles)


def beats_baseline(value: int) -> bool:
    return value < BASELINE


def self_test() -> int:
    pins = json.loads((HERE / "data" / "pins.json").read_text(encoding="utf-8"))
    if hashlib.sha256((HERE / FIXTURE).read_bytes()).hexdigest() != pins["files"][FIXTURE]:
        raise ValueError("baseline SHA-256 mismatch")
    if any((LINES_THROUGH[p] & LINES_THROUGH[q]).bit_count() != 1
           for p, q in combinations(range(SIZE), 2)):
        raise ValueError("two points do not lie on exactly one common line")
    baseline = read_witness(HERE / FIXTURE)
    value = score(baseline)
    if value != BASELINE or beats_baseline(value):
        raise ValueError("the pinned baseline scored incorrectly")
    trivial = [{"points": [p], "lines": [l for l in range(SIZE) if not LINES_THROUGH[p] >> l & 1]}
               for p in range(SIZE)]
    if score({"rectangles": trivial}) != SIZE:
        raise ValueError("the cover with one rectangle per point scored incorrectly")
    first, *rest = trivial
    controls = {
        "uncovered pair": [{**first, "lines": first["lines"][1:]}, *rest],
        "missing rectangle": baseline["rectangles"][1:],
        "incident pair": [{**first, "lines": list(range(SIZE))}, *rest],
        "bool as int": [{"points": [True], "lines": rest[0]["lines"]}, first, *rest[1:]],
        "index out of range": [*trivial, {"points": [SIZE], "lines": [0]}],
        "repeated point": [{**first, "points": [0, 0]}, *rest],
        "empty side": [*trivial, {"points": [], "lines": [0]}],
        "extra key": [{**first, "weight": 1}, *rest],
        "no rectangles": [],
    }
    for name, rectangles in controls.items():
        try:
            score({"rectangles": rectangles})
        except ValueError:
            continue
        raise ValueError(f"negative control '{name}' was accepted")
    print(f"OK: baseline {value} verified, {len(controls)} negative controls rejected.")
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
