#!/usr/bin/env python3
"""Exact verifier for nonattacking black-square queens on the 61 by 61 board.

A witness lists cells [r, c] with 0 <= r, c < 61. Every cell must be black, meaning
r + c is even, and the queens must have distinct rows, columns, sums r + c and
differences r - c. The score is the number of queens. OEIS A352241 gives 47 as the
value for n = 60, so 47 is a lower bound for n = 61.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

SIDE = 61
BASELINE = 47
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


def score(doc: Any) -> int:
    """Return the number of queens, or raise ValueError when the placement is invalid."""
    if not isinstance(doc, dict) or set(doc) != {"queens"}:
        raise ValueError("root must be an object with the single key 'queens'")
    queens = doc["queens"]
    if not isinstance(queens, list) or not 1 <= len(queens) <= SIDE:
        raise ValueError(f"queens must be a list of 1 to {SIDE} cells")
    rows: set[int] = set()
    columns: set[int] = set()
    sums: set[int] = set()
    differences: set[int] = set()
    for cell in queens:
        if not isinstance(cell, list) or len(cell) != 2 or not all(
                _is_strict_int(v) and 0 <= v < SIDE for v in cell):
            raise ValueError(f"each queen must be [row, column] with integers from 0 to {SIDE - 1}")
        r, c = cell
        if (r + c) % 2 != 0:
            raise ValueError(f"({r}, {c}) is a white square")
        for name, line, used in (("row", r, rows), ("column", c, columns),
                                 ("sum diagonal", r + c, sums),
                                 ("difference diagonal", r - c, differences)):
            if line in used:
                raise ValueError(f"two queens share {name} {line}")
            used.add(line)
    return len(queens)


def beats_baseline(value: int) -> bool:
    return value > BASELINE


def self_test() -> int:
    pins = json.loads((HERE / "data" / "pins.json").read_text(encoding="utf-8"))
    if hashlib.sha256((HERE / FIXTURE).read_bytes()).hexdigest() != pins["files"][FIXTURE]:
        raise ValueError("baseline SHA-256 mismatch")
    baseline = read_witness(HERE / FIXTURE)
    value = score(baseline)
    if value != BASELINE or beats_baseline(value):
        raise ValueError("the pinned baseline scored incorrectly")
    if score({"queens": [[0, 0], [1, 3]]}) != 2:
        raise ValueError("a small valid placement scored incorrectly")
    controls = {
        "white square": [[0, 1]],
        "shared row": [[0, 0], [0, 2]],
        "shared column": [[0, 0], [2, 0]],
        "shared sum diagonal": [[0, 2], [2, 0]],
        "shared difference diagonal": [[0, 0], [2, 2]],
        "repeated queen": [*baseline["queens"], baseline["queens"][0]],
        "off the board": [[SIDE, 1]],
        "negative coordinate": [[-1, 1]],
        "bool as int": [[True, 1]],
        "empty placement": [],
    }
    for name, queens in controls.items():
        try:
            score({"queens": queens})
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
