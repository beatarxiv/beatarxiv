#!/usr/bin/env python3
"""Exact verifier for binary constant-weight code A(51, 10, 6) = packing P(2, 6, 51)."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any

TARGET_N = 51
TARGET_D = 10
TARGET_W = 6
BASELINE_SIZE = 79
MAX_BYTES = 200_000
MAX_CODEWORDS = 200
MAX_INT_DIGITS = 20
LIMIT = 1 << TARGET_N
ALLOWED_KEYS = frozenset({"n", "d", "w", "codewords", "size"})


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj: dict[str, Any] = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON key {key!r}")
        obj[key] = value
    return obj


def _reject_constant(token: str) -> Any:
    raise ValueError(f"non-finite JSON constant {token!r} is not allowed")


def _reject_float(token: str) -> Any:
    raise ValueError(f"floating-point number {token!r} is not allowed")


def _parse_small_int(token: str) -> int:
    digits = token[1:] if token.startswith("-") else token
    if len(digits) > MAX_INT_DIGITS:
        raise ValueError("integer token exceeds magnitude cap")
    return int(token)


def parse_json_strict(raw: bytes) -> dict[str, Any]:
    obj = json.loads(
        raw.decode("utf-8"),
        object_pairs_hook=_unique_object,
        parse_constant=_reject_constant,
        parse_float=_reject_float,
        parse_int=_parse_small_int,
    )
    if not isinstance(obj, dict):
        raise ValueError("expected a JSON object")
    return obj


def read_witness(path: Path) -> dict[str, Any]:
    if not path.is_file() or path.stat().st_size > MAX_BYTES:
        raise ValueError("expected a regular JSON file within the byte cap")
    with path.open("rb") as source:
        data = source.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("file exceeds byte cap")
    return parse_json_strict(data)


def _parse_word(item: Any) -> int:
    if type(item) is int:
        if not 0 <= item < LIMIT:
            raise ValueError("integer codeword out of [0, 2^51) range")
        return item
    if isinstance(item, str) and len(item) == TARGET_N and set(item) <= {"0", "1"}:
        return int(item, 2)
    raise ValueError("each codeword must be an integer in [0, 2^51) or a 51-bit '0'/'1' string")


def verify_code(doc: Any) -> int:
    if not isinstance(doc, dict):
        raise ValueError("root must be a JSON object")
    unknown = set(doc) - ALLOWED_KEYS
    if unknown:
        raise ValueError(f"unexpected top-level keys: {sorted(unknown)}")
    for key, expected in (("n", TARGET_N), ("d", TARGET_D), ("w", TARGET_W)):
        val = doc.get(key)
        if type(val) is not int or val != expected:
            raise ValueError(f"{key} must equal {expected}")
    raw_words = doc.get("codewords")
    if not isinstance(raw_words, list) or not raw_words:
        raise ValueError("codewords must be a non-empty list")
    if len(raw_words) > MAX_CODEWORDS:
        raise ValueError(f"at most {MAX_CODEWORDS} codewords allowed (resource cap)")
    if "size" in doc:
        declared = doc["size"]
        if type(declared) is not int or declared != len(raw_words):
            raise ValueError("declared size does not match len(codewords)")

    words: list[int] = []
    seen: set[int] = set()
    for idx, item in enumerate(raw_words):
        word = _parse_word(item)
        if word.bit_count() != TARGET_W:
            raise ValueError(f"codeword {idx} has weight {word.bit_count()}, expected {TARGET_W}")
        if word in seen:
            raise ValueError(f"duplicate codeword at index {idx}")
        seen.add(word)
        words.append(word)

    for i in range(len(words)):
        wi = words[i]
        for j in range(i + 1, len(words)):
            dist = (wi ^ words[j]).bit_count()
            if dist < TARGET_D:
                raise ValueError(f"codewords {i} and {j} have Hamming distance {dist} < {TARGET_D}")
    return len(words)


def beats_baseline(value: int) -> bool:
    return value > BASELINE_SIZE


def self_test() -> int:
    fixture = Path(__file__).resolve().parent / "data" / "baseline.json"
    witness = read_witness(fixture)
    value = verify_code(witness)
    if value != BASELINE_SIZE or beats_baseline(value):
        raise ValueError(f"baseline scored {value}, expected {BASELINE_SIZE}")
    base_words = witness["codewords"]
    # Two weight-6 words sharing 2 bits -> distance 8 < 10
    close_a = (1 << 6) - 1
    close_b = ((1 << 6) - 1) << 4
    negative_docs: list[Any] = [
        {"n": 51, "d": 10, "w": 6, "codewords": [base_words[0], base_words[0]]},
        {"n": 51, "d": 10, "w": 6, "codewords": [close_a, close_b]},
        {"n": 51, "d": 10, "w": 6, "codewords": [(1 << 5) - 1]},
        {"n": 51, "d": 10, "w": 6, "codewords": [True]},
        {"n": 51, "d": 10, "w": 6, "codewords": [LIMIT | ((1 << 5) - 1)]},
        {"n": 50, "d": 10, "w": 6, "codewords": [close_a]},
        {"n": 51, "d": 10, "w": 6, "size": 2, "codewords": [close_a]},
        {"n": 51, "d": 10, "w": 6, "codewords": [close_a], "extra": 1},
    ]
    for bad in negative_docs:
        try:
            verify_code(bad)
        except ValueError:
            continue
        raise ValueError(f"negative control accepted: {bad!r}")
    negative_raws = [
        b'{"n": 51, "n": 51, "d": 10, "w": 6, "codewords": [63]}',
        b'{"n": 51, "d": 10, "w": 6, "codewords": [NaN]}',
        b'{"n": 51, "d": 10, "w": 6, "codewords": [63.0]}',
        b'{"n": 51, "d": 10, "w": 6, "codewords": [' + b"9" * 5000 + b"]}",
    ]
    for raw in negative_raws:
        try:
            parse_json_strict(raw)
        except ValueError:
            continue
        raise ValueError("parser negative control accepted")
    print(f"OK: baseline {value}; {len(negative_docs) + len(negative_raws) + 1} negative controls rejected.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", nargs="?", type=Path)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument(
        "--require-improvement",
        action="store_true",
        help="Fail unless the witness beats the pinned paper baseline (79).",
    )
    args = parser.parse_args(argv)
    try:
        if args.self_test:
            return self_test()
        if args.candidate is None:
            parser.error("supply a candidate JSON file or --self-test")
        value = verify_code(read_witness(args.candidate))
        if args.require_improvement and not beats_baseline(value):
            raise ValueError(f"valid witness ({value}) does not improve the pinned baseline {BASELINE_SIZE}")
        print(json.dumps({"verified": True, "metric_value": value}))
        return 0
    except (OSError, ValueError, RecursionError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
