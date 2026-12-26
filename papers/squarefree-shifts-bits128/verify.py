"""Verify positive nonsquarefree remainders for a 128-bit odd integer."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import NamedTuple

BITS = 128
BASELINE = 12  # Hercher, Table 3, m = 12.
MAX_BYTES = 8192


def decimal(value: object, width: int) -> int:
    # Decimal strings preserve all bits across the browser JSON boundary.
    if not (
        isinstance(value, str)
        and 1 <= len(value) <= width
        and value.isascii()
        and value.isdecimal()
        and value[0] != "0"
    ):
        raise ValueError(f"expected a positive decimal string of at most {width} digits")
    return int(value)


class Witness(NamedTuple):
    n: int
    divisors: tuple[int, ...]

    @classmethod
    def parse(cls, doc: object) -> Witness:
        if not isinstance(doc, dict) or set(doc) != {"n", "divisors"}:
            raise ValueError("expected exactly n and divisors")
        n = decimal(doc["n"], 39)
        ds = doc["divisors"]
        if not isinstance(ds, list) or not 1 <= len(ds) < BITS:
            raise ValueError("expected 1 through 127 square divisors")
        return cls(n, tuple(decimal(d, 20) for d in ds))

    def score(self, require_improvement: bool = False) -> int:
        if self.n <= 1 or self.n >= (1 << BITS) or self.n % 2 == 0:
            raise ValueError("n must be odd and satisfy 1 < n < 2^128")
        for k, d in enumerate(self.divisors, 1):
            remainder = self.n - (1 << k)
            if remainder <= 0 or d < 2 or remainder % (d * d) != 0:
                raise ValueError(f"no valid square divisor at k = {k}")
        length = len(self.divisors)
        if require_improvement and length <= BASELINE:
            raise ValueError("the witness does not beat the pinned paper baseline")
        return length


def unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key")
        result[key] = value
    return result


def no_number(token: str) -> None:
    raise ValueError("all integers must be decimal strings")


def read(path: Path) -> Witness:
    if not path.is_file():
        raise ValueError("expected a regular file")
    with path.open("rb") as source:
        raw = source.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("witness exceeds the byte limit")
    doc = json.loads(
        raw.decode("utf-8"),
        object_pairs_hook=unique,
        parse_int=no_number,
        parse_float=no_number,
        parse_constant=no_number,
    )
    return Witness.parse(doc)


def self_test() -> int:
    base = read(Path(__file__).resolve().parent / "data" / "hercher_12.json")
    if base.n != 60690478781437 or base.score() != BASELINE:
        raise ValueError("wrong Hercher example")
    if Witness.parse({"n": "83", "divisors": ["9"]}).score() != 1:
        raise ValueError("composite divisor rejected")
    negatives = (
        {"n": "6", "divisors": ["2"]},  # even, despite 4 dividing 6 - 2
        {"n": "11", "divisors": ["1"]},  # vacuous square
        {"n": "11", "divisors": ["9"]},  # divides the remainder only once
        {"n": "11", "divisors": ["3", "3"]},  # false extension
        {"n": "11", "divisors": [True]},
        {"n": "11", "divisors": []},
        {"n": "011", "divisors": ["3"]},
        {"n": "11", "divisors": [3]},
        {"n": "11", "divisors": ["3"], "score": 20},
        {"n": str((1 << BITS) + 7), "divisors": ["3"]},
    )
    for doc in negatives:
        try:
            Witness.parse(doc).score()
        except ValueError:
            continue
        raise ValueError("accepted an invalid witness")
    try:
        base.score(require_improvement=True)
    except ValueError:
        return BASELINE
    raise ValueError("accepted baseline as an improvement")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", nargs="?", type=Path)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument(
        "--require-improvement",
        action="store_true",
        help="Require more shifts than in Hercher's pinned example.",
    )
    args = parser.parse_args()
    if args.self_test and (args.candidate is not None or args.require_improvement):
        parser.error("run --self-test alone")
    if not args.self_test and args.candidate is None:
        parser.error("supply a candidate file or --self-test")
    try:
        length = (
            self_test() if args.self_test else read(args.candidate).score(args.require_improvement)
        )
    except (ValueError, OSError, RecursionError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({"verified": True, "metric_value": length}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
