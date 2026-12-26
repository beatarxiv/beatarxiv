#!/usr/bin/env python3
"""Check a partition of an initial interval [1, N] into at most nine Sidon sets."""
from __future__ import annotations

import argparse
from itertools import combinations_with_replacement
import json
from pathlib import Path
import sys
from typing import Any

MAX_BYTES = 32_768
MAX_N = 512
MAX_PARTS = 9
BASELINE = 103
MAX_INT_DIGITS = 4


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


def score(doc: Any) -> int:
    if not isinstance(doc, dict) or set(doc) != {"parts"}:
        raise ValueError("expected a JSON object containing only 'parts'")
    parts = doc["parts"]
    if not isinstance(parts, list) or not 1 <= len(parts) <= MAX_PARTS:
        raise ValueError(f"expected between 1 and {MAX_PARTS} parts")
    points: list[int] = []
    for group in parts:
        if not isinstance(group, list) or not 1 <= len(group) <= MAX_N:
            raise ValueError(f"each part must be a nonempty list of at most {MAX_N} integers")
        if any(type(x) is not int or not 1 <= x <= MAX_N for x in group):
            raise ValueError(f"points must be exact integers in 1..{MAX_N}")
        points.extend(group)
    n = len(points)
    if n > MAX_N or sorted(points) != list(range(1, n + 1)):
        raise ValueError("parts must partition [1, N] without gaps or duplicates")
    for idx, group in enumerate(parts):
        seen: set[int] = set()
        for a, b in combinations_with_replacement(group, 2):
            s = a + b
            if s in seen:
                raise ValueError(f"repeated pair sum {s} in part {idx + 1}")
            seen.add(s)
    return n + 1


def beats_baseline(value: int) -> bool:
    return value > BASELINE


def self_test() -> int:
    fixture = Path(__file__).resolve().parent / "data" / "baseline.json"
    witness = read_witness(fixture)
    value = score(witness)
    if value != BASELINE or beats_baseline(value):
        raise ValueError(f"baseline scored {value}, expected {BASELINE}")
    negative_docs: list[Any] = [
        {"parts": [[1, 2, 3]]},
        {"parts": [[1], [3]]},
        {"parts": [[1], [1]]},
        {"parts": [[i] for i in range(1, 11)]},
        {"parts": [[True]]},
        {"parts": [[0, 1]]},
        {"parts": [[1]], "extra": 1},
    ]
    for bad in negative_docs:
        try:
            score(bad)
        except ValueError:
            continue
        raise ValueError(f"negative control accepted: {bad!r}")
    negative_raws = [
        b'{"parts": [[1]], "parts": [[1]]}',
        b'{"parts": [[NaN]]}',
        b'{"parts": [[1.0]]}',
        b'{"parts": [[' + b"9" * 5000 + b"]]}",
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
        help="Fail unless the witness beats the pinned paper baseline (103).",
    )
    args = parser.parse_args(argv)
    try:
        if args.self_test:
            return self_test()
        if args.candidate is None:
            parser.error("supply a candidate JSON file or --self-test")
        value = score(read_witness(args.candidate))
        if args.require_improvement and not beats_baseline(value):
            raise ValueError(f"valid witness ({value}) does not improve the pinned baseline {BASELINE}")
        print(json.dumps({"verified": True, "metric_value": value}))
        return 0
    except (OSError, ValueError, RecursionError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
