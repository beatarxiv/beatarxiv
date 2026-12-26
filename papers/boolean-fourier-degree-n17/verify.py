# SPDX-License-Identifier: Apache-2.0
"""Compute the squared absolute singleton sum divided by real degree on 17 signs."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from fractions import Fraction
from math import lcm
from pathlib import Path

DIMENSION = 17
SIZE = 1 << DIMENSION
# The parity saving applies to every even degree. See README.md.
SCALE = lcm(*(d * 4 ** (d - 1 - int(d % 2 == 0)) for d in range(1, DIMENSION + 1)))
BASELINE = SCALE
EXAMPLE = Path(__file__).with_name("data") / "dictator.json"
MAX_BYTES = 65536


class Invalid(ValueError):
    """The candidate is not a canonical nonconstant truth table."""


def unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise Invalid("duplicate key")
        result[key] = value
    return result


def reject_nonfinite(_value: str) -> None:
    raise Invalid("invalid JSON constant")


def parse(raw: bytes) -> bytes:
    if len(raw) > MAX_BYTES:
        raise Invalid("oversize witness")
    doc = json.loads(
        raw.decode("utf-8"),
        object_pairs_hook=unique_object,
        parse_constant=reject_nonfinite,
    )
    if not isinstance(doc, dict) or doc.keys() != {"truth_table_hex"}:
        raise Invalid("expected only truth_table_hex")
    encoded = doc["truth_table_hex"]
    if not isinstance(encoded, str) or len(encoded) != SIZE // 4:
        raise Invalid(f"expected {SIZE // 4} hexadecimal characters")
    packed = bytes.fromhex(encoded)
    if packed.hex() != encoded:
        raise Invalid("use lowercase hex with no whitespace")
    return packed


def read(path: Path) -> bytes:
    if not path.is_file():
        raise Invalid("expected a regular file")
    with path.open("rb") as src:
        return parse(src.read(MAX_BYTES + 1))


def walsh(signs: list[int]) -> list[int]:
    spectrum = signs.copy()
    width = 1
    while width < len(spectrum):
        for start in range(0, len(spectrum), 2 * width):
            for i in range(start, start + width):
                j = i + width
                a, b = spectrum[i], spectrum[j]
                spectrum[i], spectrum[j] = a + b, a - b
        width *= 2
    return spectrum


@dataclass(frozen=True)
class Score:
    degree: int
    singleton_numerator: int

    @property
    def value(self) -> int:
        answer, remainder = divmod(
            SCALE * self.singleton_numerator**2, self.degree * SIZE**2
        )
        if remainder:
            raise ArithmeticError("inexact score")
        return answer


def evaluate(packed: bytes) -> Score:
    if len(packed) != SIZE // 8:
        raise Invalid("wrong table length")
    signs = [1 - 2 * ((packed[i // 8] >> (i % 8)) & 1) for i in range(SIZE)]
    spectrum = walsh(signs)
    degree = max(mask.bit_count() for mask, total in enumerate(spectrum) if total)
    if not degree:
        raise Invalid("constant functions are excluded")
    return Score(degree, sum(abs(spectrum[1 << i]) for i in range(DIMENSION)))


def self_test() -> None:
    raw = EXAMPLE.read_bytes()
    if evaluate(parse(raw)) != Score(1, SIZE) or BASELINE != 3288935631421440:
        raise ArithmeticError("dictator baseline")
    if parse(raw) != b"\xaa" * (SIZE // 8):
        raise ArithmeticError("baseline coordinate or bit convention")

    # Last two rows exercise normalization at high odd and even degrees.
    cases = (
        (b"\x55" * (SIZE // 8), 1, Fraction(1)),
        (b"\x66" * (SIZE // 8), 2, Fraction(0)),
        (b"\xe8" * (SIZE // 8), 3, Fraction(3, 2)),
        (b"\xd4" * (SIZE // 8), 3, Fraction(3, 2)),
        (b"\x01" + bytes(SIZE // 8 - 1), 17, Fraction(17, 1 << 16)),
        ((b"\x01" + bytes(SIZE // 16 - 1)) * 2, 16, Fraction(16, 1 << 15)),
    )
    for packed, degree, singleton in cases:
        score = evaluate(packed)
        if (
            score.degree != degree
            or Fraction(score.singleton_numerator, SIZE) != singleton
        ):
            raise ArithmeticError("degree or absolute singleton control")
        if score.value != SCALE * singleton**2 / degree or score.value > BASELINE:
            raise ArithmeticError("normalization control")

    token = b'"' + b"aa" * (SIZE // 8) + b'"'
    pair = b'"truth_table_hex":' + token
    invalid = [
        b'{"truth_table_hex":true}',
        b"[]",
        b"{" + pair + b',"degree":1}',
        b"{" + pair + b"," + pair + b"}",
        b'{"truth_table_hex":NaN}',
        b"\xff",
        b" " * MAX_BYTES + raw,
    ]
    for text in (
        "aa" * (SIZE // 8 - 1),
        "aa" * (SIZE // 8 + 1),
        "00" * (SIZE // 8),
        "ff" * (SIZE // 8),
        "AA" * (SIZE // 8),
        "ga" * (SIZE // 8),
        "aa  " * (SIZE // 16),
    ):
        invalid.append(json.dumps({"truth_table_hex": text}).encode())
    for candidate in invalid:
        try:
            evaluate(parse(candidate))
        except ValueError:
            continue
        raise ArithmeticError("invalid witness accepted")

    small = [1, -1, 1, 1, -1, -1, -1, 1]
    direct = [
        sum(s * (-1) ** ((i & mask).bit_count()) for i, s in enumerate(small))
        for mask in range(len(small))
    ]
    if walsh(small) != direct:
        raise ArithmeticError("Walsh convention")
    print(
        f"OK: dictator, {len(cases)} exact scores, {len(invalid)} rejections and direct Walsh sums"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path, nargs="?")
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--require-improvement", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return 0
    if args.candidate is None:
        parser.error("provide a witness or use --self-test")
    try:
        score = evaluate(read(args.candidate))
    except (OSError, ValueError, RecursionError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    if args.require_improvement and score.value <= BASELINE:
        print("ERROR: no improvement on the dictator", file=sys.stderr)
        return 1
    print(json.dumps({"verified": True, "metric_value": score.value}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
