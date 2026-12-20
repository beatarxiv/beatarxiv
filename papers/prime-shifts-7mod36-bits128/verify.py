"""Check prime witnesses for the one-power problem in the class 7 modulo 36."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import NamedTuple

BITS = 128
BASELINE = 5  # Harman and Paquin, Theorem 7 and Table 2, p = 4851151.
MAX_BYTES = 32768


def decimal(value: object, width: int = 39) -> int:
    if not (
        isinstance(value, str)
        and 1 <= len(value) <= width
        and value.isascii()
        and value.isdecimal()
        and value[0] != "0"
    ):
        raise ValueError("expected a canonical positive decimal string")
    return int(value)


class Step(NamedTuple):
    p: int
    base: int

    @classmethod
    def parse(cls, item: object) -> Step:
        if not isinstance(item, list) or len(item) != 2:
            raise ValueError("expected a [prime, base] pair")
        return cls(decimal(item[0]), decimal(item[1]))

    def check(self, known: list[int]) -> None:
        if not known[-1] < self.p < 1 << BITS or not 1 < self.base < self.p:
            raise ValueError("prime labels must increase and the base must be in range")
        # Lucas's criterion. Divide out every power of each certified prime.
        # If no cofactor remains, the checked order is exactly p - 1.
        order = self.p - 1
        if pow(self.base, order, self.p) != 1:
            raise ValueError("base does not satisfy the full power test")
        rest = order
        for q in known:
            if rest % q == 0:
                if pow(self.base, order // q, self.p) == 1:
                    raise ValueError("order too small")
                while rest % q == 0:
                    rest //= q
        if rest != 1:
            raise ValueError("missing a prime factor of p minus one")


class Witness(NamedTuple):
    p: int
    divisors: tuple[int, ...]
    certificate: tuple[Step, ...]

    @classmethod
    def parse(cls, doc: object) -> Witness:
        if not isinstance(doc, dict) or set(doc) != {"p", "divisors", "certificate"}:
            raise ValueError("expected exactly p, divisors and certificate")
        p = decimal(doc["p"])
        ds, cert = doc["divisors"], doc["certificate"]
        if not isinstance(ds, list) or not 1 <= len(ds) <= BITS:
            raise ValueError("expected 1 through 128 square divisors")
        if not isinstance(cert, list) or not 1 <= len(cert) <= BITS:
            raise ValueError("expected 1 through 128 primality steps")
        return cls(
            p,
            tuple(decimal(d, 20) for d in ds),
            tuple(Step.parse(item) for item in cert),
        )

    def score(self, require_improvement: bool = False) -> int:
        if self.p >= 1 << BITS or self.p % 36 != 7:
            raise ValueError("p must be below 2^128 and congruent to 7 modulo 36")
        if self.certificate[-1].p != self.p:
            raise ValueError("certificate must end at the stated p")
        known = [2]
        for step in self.certificate:
            step.check(known)
            known.append(step.p)
        for k, d in enumerate(self.divisors):
            remainder = self.p - (1 << k)
            if remainder <= 0 or d < 2 or remainder % (d * d):
                raise ValueError(f"invalid square divisor at exponent {k}")
        r = len(self.divisors)
        if require_improvement and r <= BASELINE:
            raise ValueError("no improvement on the paper baseline")
        return r


def unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
    obj: dict[str, object] = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate key")
        obj[key] = value
    return obj


def no_number(token: str) -> None:
    raise ValueError("use decimal strings")


def read(path: Path) -> Witness:
    if not path.is_file():
        raise ValueError("expected a regular file")
    with path.open("rb") as source:
        raw = source.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("witness too large")
    doc = json.loads(
        raw.decode("utf-8"),
        object_pairs_hook=unique,
        parse_int=no_number,
        parse_float=no_number,
        parse_constant=no_number,
    )
    return Witness.parse(doc)


def self_test() -> int:
    base = read(Path(__file__).resolve().parent / "data" / "harman_paquin.json")
    if base.p != 4851151 or base.score() != BASELINE:
        raise ValueError("incorrect Table 2 control")
    # 19951 = 71 * 281 passes the base-2 Fermat test. It is 7 mod 36
    # and 25 divides 19950. The exact-order test must still reject it.
    composite = {
        "p": "19951",
        "divisors": ["5"],
        "certificate": [
            ["3", "2"],
            ["5", "2"],
            ["7", "3"],
            ["19", "2"],
            ["19951", "2"],
        ],
    }
    data = {
        "p": str(base.p),
        "divisors": list(map(str, base.divisors)),
        "certificate": [[str(step.p), str(step.base)] for step in base.certificate],
    }
    for bad in (
        composite,
        {**data, "divisors": ["409", "7", "53", "3"]},
        {**data, "divisors": [*data["divisors"], "3"]},
        {**data, "divisors": [True]},
        {**data, "certificate": data["certificate"][:-1]},
        {**data, "certificate": data["certificate"][1:]},
        {**data, "certificate": [["3", "1"], *data["certificate"][1:]]},
        {**data, "certificate": [["3", "2"], *data["certificate"]]},
    ):
        try:
            Witness.parse(bad).score()
        except ValueError:
            continue
        raise ValueError("accepted a negative control")
    try:
        base.score(require_improvement=True)
    except ValueError:
        return BASELINE
    raise ValueError("baseline incorrectly accepted as an improvement")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", nargs="?", type=Path)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--require-improvement", action="store_true")
    args = parser.parse_args()
    if args.self_test and (args.candidate is not None or args.require_improvement):
        parser.error("run --self-test alone")
    if not args.self_test and args.candidate is None:
        parser.error("supply a candidate or --self-test")
    try:
        val = (
            self_test()
            if args.self_test
            else read(args.candidate).score(args.require_improvement)
        )
    except (OSError, ValueError, RecursionError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({"verified": True, "metric_value": val}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
