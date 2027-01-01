#!/usr/bin/env python3
"""Exact verifier for Kobon triangles with 51 lines (OEIS A006066, n = 51).

Draw 51 different straight lines in the plane. They cut it into regions. metric_value is the
number of bounded regions that are triangles, so larger is better. Parallel lines are allowed,
and so are points where three or more lines meet. Regions are counted once each and never
overlap. A triangle that another line cuts is not a region, so it does not count.

A line is a triple of integers [a, b, c] for a*x + b*y = c. All decisions use integers: two
points on a line are compared by cross-multiplying, never by dividing or rounding.

Published baseline: 818 triangles (A. Zarzuelo Urdiales, doi:10.5281/zenodo.23355255,
Theorem 1.1). Zero third-party dependencies. Never relies on `assert`, so the rejection
controls stay active under `python -O`.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from functools import cmp_to_key
from math import gcd
from pathlib import Path
from typing import Any

N_LINES = 51
BASELINE = 818
MAX_DIGITS = 1_000     # per integer; keeps the worst case to a second or two
MAX_BYTES = 200_000
BASELINE_PATH = Path(__file__).resolve().parent / "data" / "baseline.json"
BASELINE_FILE_SHA256 = "b5bf5c73fd1c2d73b2aeb9ce6d5d23ad5a87804f9cd24e4fcc37b4e93d7c6680"

Line = tuple[int, int, int]


def _ranks_on_line(lines: list[Line], i: int) -> list[int | None]:
    """Order the crossing points on line i. Entry j is the rank of the point where line j
    crosses line i: 0 for the first point, 1 for the next one, and so on. Lines that cross at
    the same point share a rank. The entry is None when j = i or the two lines are parallel.
    """
    a, b, c = lines[i]
    points: list[tuple[int, int, int]] = []
    for j, (d, e, f) in enumerate(lines):
        det = a * e - b * d
        if j == i or det == 0:
            continue
        # The crossing point is (x, y) = ((c*e - b*f) / det, (a*f - c*d) / det). Points on a
        # line are in order of x, or of y if the line is vertical. Kept as num / den, den > 0.
        num = c * e - b * f if b != 0 else a * f - c * d
        points.append((num, det, j) if det > 0 else (-num, -det, j))

    def compare(p: tuple[int, int, int], q: tuple[int, int, int]) -> int:
        left, right = p[0] * q[1], q[0] * p[1]
        return (left > right) - (left < right)

    points.sort(key=cmp_to_key(compare))
    ranks: list[int | None] = [None] * len(lines)
    rank = 0
    for t, point in enumerate(points):
        if t and compare(points[t - 1], point) != 0:
            rank += 1
        ranks[point[2]] = rank
    return ranks


def count_triangles(lines: list[Line]) -> int:
    """Number of bounded triangular regions of an arrangement of distinct lines.

    Lines i, j, k bound such a region exactly when, on each of the three lines, the crossing
    points with the other two are neighbours. If they are, no line can enter the triangle: it
    would have to leave through the inside of a side, and that side would hold another point.
    If the three lines meet in one point, the two crossing points on a line have equal rank,
    so the triple is not counted.
    """
    n = len(lines)
    rank = [_ranks_on_line(lines, i) for i in range(n)]

    def neighbours(line: int, first: int, second: int) -> bool:
        r, s = rank[line][first], rank[line][second]
        return r is not None and s is not None and (r - s == 1 or s - r == 1)

    total = 0
    for i in range(n):
        for j in range(i + 1, n):
            for k in range(j + 1, n):
                if neighbours(i, j, k) and neighbours(j, i, k) and neighbours(k, i, j):
                    total += 1
    return total


def _is_strict_int(x: Any) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def _parse(doc: Any) -> tuple[str, list[Line]]:
    if not isinstance(doc, dict) or set(doc) != {"lines"}:
        return 'the witness must be a JSON object with the single key "lines"', []
    raw = doc["lines"]
    if not isinstance(raw, list) or len(raw) != N_LINES:
        return f"lines must be a list of exactly {N_LINES} lines", []
    limit = 10**MAX_DIGITS
    lines: list[Line] = []
    seen: dict[Line, int] = {}
    for index, item in enumerate(raw):
        if not isinstance(item, list) or len(item) != 3:
            return f"line {index} must be a list [a, b, c]", []
        if not all(_is_strict_int(v) for v in item):
            return f"line {index} must hold three exact integers (no booleans, fractions or strings)", []
        if any(abs(v) >= limit for v in item):
            return f"line {index} has an integer with more than {MAX_DIGITS} digits", []
        a, b, c = item
        if a == 0 and b == 0:
            return f"line {index} is not a line, because a = b = 0", []
        # Two triples give the same line exactly when one is a multiple of the other.
        g = gcd(a, b, c)
        if a < 0 or (a == 0 and b < 0):
            g = -g
        line = (a // g, b // g, c // g)
        if line in seen:
            return f"lines {seen[line]} and {index} are the same line", []
        seen[line] = index
        lines.append(line)
    return "", lines


def verify_candidate(doc: Any) -> tuple[bool, list[str], int]:
    """Check a set of 51 lines. Returns (ok, errors, number of triangular regions)."""
    err, lines = _parse(doc)
    if err:
        return False, [err], 0
    return True, [], count_triangles(lines)


def beats_baseline(value: int) -> bool:
    return value > BASELINE


def _no_dup_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"duplicate JSON key {key[:20]!r}")
        out[key] = value
    return out


def _no_constant(token: str) -> Any:
    raise ValueError(f"non-finite JSON constant {token!r} is not allowed")


def _no_float(token: str) -> Any:
    raise ValueError(f"non-integer number {token[:20]!r} is not allowed")


def _bounded_int(token: str) -> int:
    if len(token) > MAX_DIGITS + 1:
        raise ValueError(f"integer with more than {MAX_DIGITS} digits")
    return int(token)


def strict_loads(raw: bytes) -> Any:
    """Parse JSON. Duplicate keys, NaN, fractions, huge integers and bad UTF-8 raise ValueError."""
    return json.loads(
        raw.decode("utf-8"),
        object_pairs_hook=_no_dup_pairs,
        parse_constant=_no_constant,
        parse_float=_no_float,
        parse_int=_bounded_int,
    )


def _load(path: Path) -> tuple[Any, str]:
    try:
        if not path.is_file():
            return None, f"{path.name} is not a regular file"
        with path.open("rb") as stream:
            raw = stream.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            return None, f"{path.name} exceeds {MAX_BYTES} bytes"
        return strict_loads(raw), ""
    except (OSError, ValueError, RecursionError) as exc:
        return None, f"cannot read {path.name}: {exc}"


def _count_by_separation(lines: list[Line]) -> int:
    """Slow second count for the self-test: a triangle is a region when no line has one of its
    corners strictly on one side and another corner strictly on the other side."""
    n, total = len(lines), 0

    def corner(p: Line, q: Line) -> tuple[int, int, int]:
        det = p[0] * q[1] - p[1] * q[0]
        x, y = p[2] * q[1] - p[1] * q[2], p[0] * q[2] - p[2] * q[0]
        return (x, y, det) if det > 0 else (-x, -y, -det)

    for i in range(n):
        for j in range(i + 1, n):
            for k in range(j + 1, n):
                corners = [corner(lines[i], lines[j]), corner(lines[i], lines[k]), corner(lines[j], lines[k])]
                if any(det == 0 for _, _, det in corners):
                    continue
                x, y, det = corners[0]
                a, b, c = lines[k]
                if a * x + b * y == c * det:
                    continue
                for a, b, c in lines:
                    sides = [a * x + b * y - c * det for x, y, det in corners]
                    if min(sides) < 0 < max(sides):
                        break
                else:
                    total += 1
    return total


_SQUARE: list[Line] = [(1, 0, 0), (1, 0, 1), (0, 1, 0), (0, 1, 1)]
_SMALL: dict[str, tuple[list[Line], int]] = {
    "three lines": ([(1, 0, 0), (0, 1, 0), (1, 1, 1)], 1),
    "three lines through one point": ([(1, 0, 0), (0, 1, 0), (1, 1, 0)], 0),
    "two parallel lines and a third": ([(1, 0, 0), (1, 0, 1), (0, 1, 0)], 0),
    "four lines in general position": ([(1, 0, 0), (0, 1, 0), (1, 1, 4), (1, 3, 6)], 2),
    "the sides of a square": (_SQUARE, 0),
    "a square and one diagonal": (_SQUARE + [(1, 1, 1)], 2),
    "a square and both diagonals": (_SQUARE + [(1, 1, 1), (1, -1, 0)], 4),
    "a five-pointed star": ([(100, 0, 100), (31, 95, 100), (-81, 59, 100), (-81, -59, 100), (31, -95, 100)], 5),
    "a triangle and its medians": ([(1, 0, 0), (0, 1, 0), (1, 1, 6), (1, -1, 0), (1, 2, 6), (2, 1, 6)], 6),
}


def self_test() -> int:
    def fail(msg: str) -> int:
        print(f"SELF-TEST FAILED: {msg}", file=sys.stderr)
        return 1

    # 1. Small drawings whose triangles can be counted by hand, moved and rescaled.
    for name, (lines, expected) in _SMALL.items():
        if count_triangles(lines) != expected or _count_by_separation(lines) != expected:
            return fail(f"{name}: expected {expected} triangles")
        # The map (x, y) -> (2x + y + 3, x + y - 5) turns a*x + b*y = c into the line below.
        moved = [(-7 * (a - b), -7 * (2 * b - a), -7 * (c + 8 * a - 13 * b)) for a, b, c in reversed(lines)]
        if count_triangles(moved) != expected:
            return fail(f"{name}: the count changed after an affine map")
    # A mesh with many parallel lines and many points on three lines.
    mesh = [(1, 0, t) for t in range(4)] + [(0, 1, t) for t in range(4)] + [(1, 1, t) for t in range(1, 6)]
    if count_triangles(mesh) != _count_by_separation(mesh):
        return fail("the two counts disagree on a triangular mesh")

    # 2. The pinned arrangement of 51 lines.
    try:
        raw = BASELINE_PATH.read_bytes()
    except OSError as exc:
        return fail(f"cannot read the baseline: {exc}")
    if hashlib.sha256(raw).hexdigest() != BASELINE_FILE_SHA256:
        return fail("data/baseline.json does not match its pinned SHA-256")
    baseline, err = _load(BASELINE_PATH)
    if err:
        return fail(err)
    ok, errs, value = verify_candidate(baseline)
    if not ok or value != BASELINE:
        return fail(f"baseline: ok={ok}, value={value}, errors={errs}")
    if beats_baseline(value) or not beats_baseline(value + 1):
        return fail("only more than 818 triangles may count as an improvement")

    # 3. Inputs that must be rejected.
    good: list[list[int]] = baseline["lines"]
    negatives: dict[str, Any] = {
        "50 lines": {"lines": good[:-1]},
        "52 lines": {"lines": good + [[1, 2, 3]]},
        "a repeated line": {"lines": good[:-1] + [good[0]]},
        "a repeated line, scaled by -3": {"lines": good[:-1] + [[-3 * v for v in good[0]]]},
        "a = b = 0": {"lines": good[:-1] + [[0, 0, 1]]},
        "a boolean used as 1": {"lines": good[:-1] + [[True, 2, 3]]},
        "a float": {"lines": good[:-1] + [[1.0, 2, 3]]},
        "a string": {"lines": good[:-1] + [["1", 2, 3]]},
        "two numbers instead of three": {"lines": good[:-1] + [[1, 2]]},
        "an integer that is too long": {"lines": good[:-1] + [[1, 2, 10**MAX_DIGITS]]},
        "an extra key": {"lines": good, "triangles": 819},
        "a bare list": good,
    }
    for name, doc in negatives.items():
        if verify_candidate(doc)[0]:
            return fail(f"negative control accepted: {name}")
    for text in (b'{"lines": [], "lines": []}', b'{"lines": NaN}', b'{"lines": [[1.5, 2, 3]]}',
                 b'{"lines": [[1e3, 2, 3]]}', b'{"lines": [[' + b"9" * (MAX_DIGITS + 2) + b"]]}", b"\xff", b"{"):
        try:
            strict_loads(text)
        except ValueError:
            continue
        return fail(f"malformed JSON accepted: {text[:30]!r}")
    # Swinging one line of the baseline to a new place loses triangles.
    changed = verify_candidate({"lines": [[1, 1, 1]] + good[1:]})
    if not changed[0] or changed[2] >= BASELINE:
        return fail("moving a line of the baseline should lose triangles")

    print(f"OK: baseline {BASELINE} verified, {len(negatives)} bad witnesses rejected.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Exact verifier for Kobon triangles with 51 lines.")
    parser.add_argument("candidate", nargs="?", type=Path)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--require-improvement", action="store_true",
                        help="fail unless the witness beats the pinned baseline of 818 "
                             "(scripts/check_witness.py compares with the live record)")
    args = parser.parse_args(argv)
    if args.self_test:
        return self_test()
    if args.candidate is None:
        parser.error("provide a candidate JSON file or use --self-test")
    doc, err = _load(args.candidate)
    if err:
        print(f"ERROR: {err}", file=sys.stderr)
        return 1
    ok, errs, value = verify_candidate(doc)
    if not ok:
        for message in errs:
            print(f"ERROR: {message}", file=sys.stderr)
        return 1
    if args.require_improvement and not beats_baseline(value):
        print(f"ERROR: valid witness ({value}) does not beat the baseline {BASELINE}", file=sys.stderr)
        return 1
    print(json.dumps({"verified": True, "metric_value": value}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
