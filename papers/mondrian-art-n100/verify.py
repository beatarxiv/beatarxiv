#!/usr/bin/env python3
"""Exact verifier for Mondrian tilings of the 100 by 100 square (OEIS A276523, baseline defect 20).

A witness tiles the square with at least two integer rectangles, no two of them congruent
(w by h and h by w are the same shape). The value is the defect: largest area minus smallest
area. Smaller is better. Standard library only, integers only, and no use of `assert`.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

N = 100
BASELINE = 20
MAX_BYTES = 20_000
# Not a real restriction: the 208 smallest different shapes already have more area than the square.
MAX_RECTANGLES = 210
BASELINE_FILE = Path(__file__).resolve().parent / "data" / "baseline.json"


def _no_dup_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"duplicate JSON key {key!a}")
        out[key] = value
    return out


def _no_nonfinite(token: str) -> Any:
    raise ValueError(f"non-finite JSON constant {token!a} is not allowed")


def parse_json(text: str) -> Any:
    """Strict JSON: duplicate keys and NaN / Infinity are errors."""
    return json.loads(text, object_pairs_hook=_no_dup_pairs, parse_constant=_no_nonfinite)


def load(path: Path) -> Any:
    if not path.is_file():
        raise ValueError("expected a regular file")
    with path.open("rb") as handle:
        raw = handle.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError(f"file exceeds {MAX_BYTES} bytes")
    return parse_json(raw.decode("utf-8"))


def defect(n: int, rectangles: Any) -> int:
    """Defect of a tiling of the n by n square. Raises ValueError if it is not a legal tiling."""
    if type(rectangles) is not list:
        raise ValueError("rectangles must be a list")
    if not 2 <= len(rectangles) <= MAX_RECTANGLES:
        raise ValueError(f"need between 2 and {MAX_RECTANGLES} rectangles")

    full_row = (1 << n) - 1
    rows = [0] * n                      # bit x of rows[y] is set once the cell (x, y) is covered
    shape_of: dict[tuple[int, int], int] = {}
    areas = []
    for index, rectangle in enumerate(rectangles):
        if type(rectangle) is not list or len(rectangle) != 4:
            raise ValueError(f"rectangle {index} must be a list [x, y, w, h]")
        if any(type(value) is not int for value in rectangle):
            raise ValueError(f"rectangle {index} has an entry that is not an integer")
        x, y, w, h = rectangle
        if not (0 <= x < n and 0 <= y < n and 1 <= w <= n - x and 1 <= h <= n - y):
            raise ValueError(f"rectangle {index} does not fit in the square")
        shape = (min(w, h), max(w, h))
        if shape in shape_of:
            raise ValueError(f"rectangles {shape_of[shape]} and {index} are congruent")
        shape_of[shape] = index
        strip = ((1 << w) - 1) << x
        for row in range(y, y + h):
            if rows[row] & strip:
                raise ValueError(f"rectangle {index} overlaps an earlier one")
            rows[row] |= strip
        areas.append(w * h)
    if any(row != full_row for row in rows):
        raise ValueError("some cells of the square are not covered")
    return max(areas) - min(areas)


def score(doc: Any) -> int:
    if type(doc) is not dict or set(doc) != {"rectangles"}:
        raise ValueError('expected a JSON object with the single key "rectangles"')
    return defect(N, doc["rectangles"])


def _rejected(check: Any, argument: Any) -> bool:
    try:
        check(argument)
    except (ValueError, RecursionError):
        return True
    return False


def self_test() -> None:
    """Raise ValueError unless the baseline verifies and every negative control is rejected."""
    good = load(BASELINE_FILE)["rectangles"]
    # A piece with room beside it, so that moving or widening it overlaps a neighbour.
    first, rest = good[1], [good[0], *good[2:]]
    halves = [[0, 0, 1, N], [1, 0, N - 1, N]]

    # Legal tilings with known values.
    for name, n, rectangles, want in (
        ("baseline", N, good, BASELINE),
        ("baseline in reverse order", N, good[::-1], BASELINE),
        ("baseline turned by 90 degrees", N, [[N - y - h, x, h, w] for x, y, w, h in good], BASELINE),
        ("a strip one cell wide and the rest", N, halves, N * (N - 2)),
        # 3 by 3: areas 2, 3 and 4. OEIS lists 2 as the best value.
        ("best tiling of side 3", 3, [[0, 0, 1, 3], [1, 0, 2, 2], [1, 2, 2, 1]], 2),
        # Side 9: areas 27, 30 and 24. OEIS lists 6 as the best value.
        ("best tiling of side 9", 9, [[0, 0, 3, 9], [3, 0, 6, 5], [3, 5, 6, 4]], 6),
        # Similar shapes of different size, 1 by 2 and 2 by 4, are not congruent.
        ("similar shapes", 4, [[0, 0, 4, 2], [0, 2, 1, 2], [1, 2, 3, 2]], 6),
    ):
        if defect(n, rectangles) != want:
            raise ValueError(f"{name}: expected defect {want}")

    fifth = N // 5
    bad: dict[str, Any] = {
        # The next three would have defect 0, or none at all, if the rules were not enforced.
        "one rectangle, the whole square": [[0, 0, N, N]],
        "no rectangles": [],
        "five equal strips": [[i * fifth, 0, fifth, N] for i in range(5)],
        # A true tiling whose only fault is that 55 by 45 and 45 by 55 both appear.
        "a shape and its rotation": [[0, 0, 55, 45], [55, 0, 45, 55], [0, 45, 55, 55], [55, 55, 45, 45]],
        "the same rectangle twice": good + [first],
        "one rectangle missing": rest,
        "one extra cell on top": good + [[0, 0, 1, 1]],
        "one rectangle moved by one cell": [[first[0] + 1, *first[1:]], *rest],
        "one rectangle wider by one cell": [[*first[:2], first[2] + 1, first[3]], *rest],
        "one rectangle narrower by one cell": [[*first[:2], first[2] - 1, first[3]], *rest],
        "past the right edge": [halves[0], [1, 0, N, N]],
        "past the bottom edge": [halves[0], [1, 1, N - 1, N]],
        "a side longer than the square": [halves[0], [1, 0, N - 1, N + 1]],
        "a negative x": [[-1, 0, 2, N], halves[1]],
        "a negative y, which wraps around in Python": [[0, -1, 1, N], halves[1]],
        "a rectangle of width 0": halves + [[0, 0, 0, N]],
        "negative sides": halves + [[5, 5, -2, -3]],
        "a huge side": [halves[0], [1, 0, 10**40, N]],
        "true in place of 1": [[0, 0, True, N], halves[1]],
        "false in place of 0": [[False, 0, 1, N], halves[1]],
        "a float": [[0, 0, 1.0, N], halves[1]],
        "a string": [[0, 0, "1", N], halves[1]],
        "null": [[0, 0, None, N], halves[1]],
        "three entries": [[0, 0, 1], halves[1]],
        "five entries": [[0, 0, 1, N, 0], halves[1]],
        "a rectangle as an object": [{"x": 0, "y": 0, "w": 1, "h": N}, halves[1]],
        "too many rectangles": [[0, 0, 1, 1]] * (MAX_RECTANGLES + 1),
        "a string in place of the list": "[[0, 0, 1, 100], [1, 0, 99, 100]]",
        "an object in place of the list": {"0": halves[0], "1": halves[1]},
    }
    for name, rectangles in bad.items():
        if not _rejected(score, {"rectangles": rectangles}):
            raise ValueError(f"negative control was accepted: {name}")
    docs = {"a bare list": good, "an extra key": {"rectangles": good, "n": N}, "no key": {}, "null": None}
    for name, doc in docs.items():
        if not _rejected(score, doc):
            raise ValueError(f"negative control was accepted: {name}")
    texts = ('{"rectangles": [], "rectangles": [1]}', '{"rectangles": [[NaN]]}',
             '{"rectangles": [[-Infinity]]}', '{"rectangles": [[0, 0', "[" * 19_000)
    for text in texts:
        if not _rejected(parse_json, text):
            raise ValueError("malformed JSON was accepted")
    print(f"OK: baseline defect {BASELINE} with {len(good)} rectangles, known small tilings, "
          f"and {len(bad) + len(docs) + len(texts)} rejection controls")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", nargs="?", type=Path)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--require-improvement", action="store_true",
                        help=f"fail unless the defect is below the pinned baseline {BASELINE}")
    args = parser.parse_args()
    if not args.self_test and args.candidate is None:
        parser.error("provide a candidate JSON file or use --self-test")
    try:
        if args.self_test:
            self_test()
            return 0
        value = score(load(args.candidate))
        if args.require_improvement and value >= BASELINE:
            raise ValueError(f"valid tiling with defect {value}, but an improvement needs at most {BASELINE - 1}")
    except (ValueError, OSError, RecursionError) as exc:
        print(f"ERROR: {ascii(str(exc))}", file=sys.stderr)
        return 1
    print(json.dumps({"verified": True, "metric_value": value}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
