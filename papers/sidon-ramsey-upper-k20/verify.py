#!/usr/bin/env python3
"""Verify an upper bound on SR(20) by a signed window or a forced endpoint matching."""

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import sys

K = 20
BASELINE = 510
MAX_BYTES = 200_000
MAX_PERIOD = 8192
MAX_ABS = 10**18


@dataclass(frozen=True)
class Window:
    n: int
    values: tuple[int, ...]

    @classmethod
    def parse(cls, obj: object) -> "Window":
        if not isinstance(obj, dict) or set(obj) != {"k", "n", "values"}:
            raise ValueError("expected exactly k, n and values")
        k, n, v = obj["k"], obj["n"], obj["values"]
        if type(k) is not int or k != K:
            raise ValueError("wrong number of colours")
        if type(n) is not int or not 1 <= n <= BASELINE:
            raise ValueError("interval length out of range")
        if not isinstance(v, list) or not 1 <= len(v) <= MAX_PERIOD:
            raise ValueError("invalid window length")
        if any(type(x) is not int or abs(x) > MAX_ABS for x in v):
            raise ValueError("expected bounded signed integers")
        return cls(n, tuple(v))

    def bounds(self) -> tuple[int, int]:
        """Upper and lower bounds for L times the sum of pairwise squares."""
        n, v = self.n, self.values
        period = len(v)
        upper = (K - 1) * n * sum(x * x for x in v)
        for d in range(1, n):
            # Only the window wraps. Pairs at distance d lie in the interval.
            shift = d % period
            c = sum(x * y for x, y in zip(v, v[shift:] + v[:shift]))
            # Maximise over 0 <= P_d <= min(K,n-d) with the correct sign.
            pairs = min(K, n - d) if c > 0 else 0
            upper += 2 * (K * pairs - (n - d)) * c
        r = n % K
        lower = r * (K - r) * sum(v) ** 2
        return period * upper, lower

    def score(self) -> int:
        upper, lower = self.bounds()
        if upper >= lower:
            raise ValueError("the window does not give a strict contradiction")
        return self.n


# The distributed.net enumeration gives one optimal 25-mark ruler up to
# translation and reversal. The minimum spans at 25 and 26 are 480 and 492.
MARKS = 25
SPAN = 480
NEXT_SPAN = 492


@dataclass(frozen=True)
class Endpoints:
    n: int
    marks: tuple[int, ...]

    @classmethod
    def parse(cls, obj: object) -> "Endpoints":
        if not isinstance(obj, dict) or set(obj) != {"k", "n", "marks"}:
            raise ValueError("expected k, n and marks")
        k, n, marks = obj["k"], obj["n"], obj["marks"]
        if type(k) is not int or k != K:
            raise ValueError("wrong number of colours")
        if type(n) is not int or not SPAN < n <= NEXT_SPAN:
            raise ValueError("unsupported endpoint interval")
        if not isinstance(marks, list) or len(marks) != MARKS:
            raise ValueError("wrong ruler size")
        if any(type(x) is not int or not 0 <= x <= SPAN for x in marks):
            raise ValueError("invalid mark")
        if marks[0] != 0 or marks[-1] != SPAN:
            raise ValueError("expected an optimal normalized ruler")
        distances: set[int] = set()
        for j, x in enumerate(marks):
            for y in marks[:j]:
                if x <= y or x-y in distances:
                    raise ValueError("unordered marks or repeated distance")
                distances.add(x-y)
        return cls(n, tuple(marks))

    def score(self) -> int:
        # There are at least n - 24K = n - SPAN classes of size 25.
        # Their minima exhaust [0,r), their maxima [SPAN,n). The sum
        # of all r spans is r*SPAN, so each is exactly SPAN.
        r = self.n - (MARKS-1)*K
        if r != self.n-SPAN or not 1 <= r <= K:
            raise ValueError("no forced matching")
        shapes = (sum(1 << x for x in self.marks),
                  sum(1 << (SPAN-x) for x in self.marks))

        def possible(start: int, used: int) -> bool:
            if start == r:
                return True
            for shape in shapes:
                row = shape << start
                if not used & row and possible(start+1, used | row):
                    return True
            return False

        if possible(0, 0):
            raise ValueError("the forced placements are compatible")
        return self.n


def score(obj: object) -> int:
    if isinstance(obj, dict) and "values" in obj:
        return Window.parse(obj).score()
    return Endpoints.parse(obj).score()


def unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    obj: dict[str, object] = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate JSON key")
        obj[key] = value
    return obj


def reject_noninteger(_: str) -> None:
    raise ValueError("expected integer values")


def integer(token: str) -> int:
    if len(token) > 32:
        raise ValueError("integer too large")
    return int(token)


def read_witness(path: Path) -> object:
    if not path.is_file() or path.stat().st_size > MAX_BYTES:
        raise ValueError("expected a regular file within the byte cap")
    with path.open("rb") as source:
        data = source.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("file exceeds byte cap")
    obj = json.loads(data.decode("utf-8"), object_pairs_hook=unique_object,
                     parse_int=integer, parse_float=reject_noninteger, parse_constant=reject_noninteger)
    return obj


def self_test() -> int:
    path = Path(__file__).resolve().parent / "data" / "baseline.json"
    window = Window.parse(read_witness(path))
    upper, _ = window.bounds()
    if window.score() != BASELINE or upper != -50_587_617_718 * len(window.values):
        raise ValueError("incorrect quadratic window excess")
    # Independently exercise the critical one-point change. Only one
    # 25-mark class is needed at 481 and it fits.
    ruler = [0, 12, 29, 39, 72, 91, 146, 157, 160, 161, 166, 191,
             207, 214, 258, 290, 316, 354, 372, 394, 396, 431, 459, 467, 480]
    for marks in (ruler, [SPAN-x for x in reversed(ruler)]):
        if score({"k": K, "n": 482, "marks": marks}) != 482:
            raise ValueError("endpoint control failed")
    for bad in (
        {"k": K, "n": 481, "marks": ruler},
        {"k": K, "n": 482, "marks": [False, *ruler[1:]]},
        {"k": K, "n": 482, "marks": [0, 1, 2, *ruler[3:]]},
        {"k": K, "n": 482, "marks": ruler[:-1]},
        {"k": K, "n": NEXT_SPAN+1, "marks": ruler},
        {"k": K+1, "n": 482, "marks": ruler},
        {"k": K, "n": BASELINE-1, "values": list(window.values)},
        {"k": K, "n": BASELINE, "values": [0]},
        {"k": K, "n": BASELINE, "values": [1, -1]},
        {"k": K, "n": BASELINE, "values": [True, *window.values[1:]]},
    ):
        try:
            score(bad)
        except ValueError:
            continue
        raise ValueError("negative control accepted")
    print(f"OK: baseline {BASELINE}, endpoint controls and invalid inputs")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", nargs="?", type=Path)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--require-improvement", action="store_true")
    args = parser.parse_args()
    try:
        if args.self_test:
            return self_test()
        if args.candidate is None:
            parser.error("supply a candidate JSON file or --self-test")
        value = score(read_witness(args.candidate))
        if args.require_improvement and value >= BASELINE:
            raise ValueError("the pinned upper bound must decrease")
        print(json.dumps({"verified": True, "metric_value": value}))
        return 0
    except (OSError, ValueError, RecursionError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
