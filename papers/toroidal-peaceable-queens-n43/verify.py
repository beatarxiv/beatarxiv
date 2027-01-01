#!/usr/bin/env python3
"""Exact verifier for peaceable queens on the 43 by 43 torus (OEIS A279405, n = 43).

Put white and black queens on a 43 by 43 board whose opposite edges are joined. A queen
attacks along her row, her column and both diagonals, and a diagonal that runs off one edge
comes back in on the opposite edge. No white queen may share a line with a black queen.
Queens of one colour may share lines. metric_value is the size of the smaller army, so larger
is better.

This is not the ordinary board. There a diagonal stops at the edge (OEIS A250000).

Published baseline: 162 queens of each colour (K. Clinch, M. Drescher, T. Huynh and
A. Saffidine, arXiv:2406.06974, Appendix A). Zero third-party dependencies. Never relies on
`assert`, so the rejection controls stay active under `python -O`.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

N = 43
BASELINE = 162
MAX_BYTES = 20_000
MAX_INT_DIGITS = 20  # a witness holds no numbers; this only keeps the parser quick
BASELINE_PATH = Path(__file__).resolve().parent / "data" / "baseline.json"
BASELINE_FILE_SHA256 = "a7f405d0510eab631932747570de335d44a3730a8dc379db3e9797ab76a3b4c1"

WHITE, BLACK, EMPTY = "W", "B", "."


def _lines_through(r: int, c: int) -> tuple[tuple[str, int], ...]:
    """The four wraparound lines through row r, column c."""
    return (("row", r), ("column", c), ("down-left diagonal", (r + c) % N), ("down-right diagonal", (r - c) % N))


def verify_candidate(doc: Any) -> tuple[bool, list[str], int]:
    """Check a board. Returns (ok, errors, size of the smaller army)."""
    if not isinstance(doc, dict) or set(doc) != {"board"}:
        return False, ['the witness must be a JSON object with the single key "board"'], 0
    board = doc["board"]
    if not isinstance(board, list) or len(board) != N:
        return False, [f"board must be a list of exactly {N} rows"], 0
    for r, row in enumerate(board):
        if not isinstance(row, str) or len(row) != N:
            return False, [f"row {r} must be a string of exactly {N} characters"], 0
        if not set(row) <= {WHITE, BLACK, EMPTY}:
            return False, [f'row {r} may contain only "W", "B" and "."'], 0
    queens = [(r, c, board[r][c]) for r in range(N) for c in range(N) if board[r][c] != EMPTY]
    first_on_line: dict[tuple[str, int], tuple[int, int, str]] = {}
    for r, c, colour in queens:
        for line in _lines_through(r, c):
            r0, c0, colour0 = first_on_line.setdefault(line, (r, c, colour))
            if colour0 != colour:
                return False, [f"queens of different colours at row {r0}, column {c0} and at row {r}, column {c} "
                               f"share a {line[0]}"], 0
    white = sum(1 for _, _, colour in queens if colour == WHITE)
    return True, [], min(white, len(queens) - white)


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
    if len(token) > MAX_INT_DIGITS:
        raise ValueError(f"integer with more than {MAX_INT_DIGITS} digits")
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


def _board(queens: dict[tuple[int, int], str]) -> dict[str, list[str]]:
    return {"board": ["".join(queens.get((r, c), EMPTY) for c in range(N)) for r in range(N)]}


def _attacks_by_walking(r: int, c: int) -> set[tuple[int, int]]:
    """Second way to find a queen's lines: step one square at a time, wrapping at the edges."""
    reached: set[tuple[int, int]] = set()
    for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
        y, x = r, c
        for _ in range(N):
            y, x = (y + dr) % N, (x + dc) % N
            reached.add((y, x))
    return reached


def self_test() -> int:
    def fail(msg: str) -> int:
        print(f"SELF-TEST FAILED: {msg}", file=sys.stderr)
        return 1

    # 1. One white queen near an edge. Walk her lines step by step. A black queen on any square
    # she reaches must be refused, and black queens on all the other squares must be allowed.
    home = (5, 40)
    attacked = _attacks_by_walking(*home)
    safe = {(r, c): BLACK for r in range(N) for c in range(N) if (r, c) not in attacked}
    if verify_candidate(_board(safe | {home: WHITE})) != (True, [], 1):
        return fail("a black queen was refused on a square that the white queen does not attack")
    for square in attacked - {home}:
        if verify_candidate(_board({home: WHITE, square: BLACK}))[0]:
            return fail(f"a black queen was allowed at {square}, attacked from {home}")

    # 2. The published board.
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
        return fail("only more than 162 queens of each colour may count as an improvement")

    # 3. The torus has no edge, so moving the whole board around changes nothing.
    good: list[str] = baseline["board"]
    moved = [row[-5:] + row[:-5] for row in good[7:] + good[:7]]
    if verify_candidate({"board": moved}) != (True, [], BASELINE):
        return fail("the count changed after a wraparound shift")
    # The smaller army counts. Taking one white queen away must lower the score.
    fewer = [good[0].replace(WHITE, EMPTY, 1)] + good[1:]
    if verify_candidate({"board": fewer}) != (True, [], BASELINE - 1):
        return fail("the score must be the size of the smaller army")

    # 4. Inputs that must be rejected.
    negatives: dict[str, Any] = {
        "one queen changes colour": {"board": [good[0].replace(WHITE, BLACK, 1)] + good[1:]},
        "42 rows": {"board": good[:-1]},
        "44 rows": {"board": good + [EMPTY * N]},
        "a short row": {"board": good[:-1] + [good[-1][:-1]]},
        "a long row": {"board": good[:-1] + [good[-1] + EMPTY]},
        "a lower-case letter": {"board": [good[0].replace(WHITE, "w", 1)] + good[1:]},
        "a row given as a list": {"board": good[:-1] + [list(good[-1])]},
        "a boolean row": {"board": good[:-1] + [True]},
        "an extra key": {"board": good, "n": N},
        "a bare list": good,
    }
    for name, doc in negatives.items():
        if verify_candidate(doc)[0]:
            return fail(f"negative control accepted: {name}")
    for text in (b'{"board": [], "board": []}', b'{"board": NaN}', b'{"board": 1.5}',
                 b'{"board": ' + b"9" * (MAX_INT_DIGITS + 1) + b"}", b"\xff", b"{"):
        try:
            strict_loads(text)
        except ValueError:
            continue
        return fail(f"malformed JSON accepted: {text[:30]!r}")

    print(f"OK: baseline {BASELINE} verified, {len(negatives)} bad witnesses rejected.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Exact verifier for peaceable queens on the 43 by 43 torus.")
    parser.add_argument("candidate", nargs="?", type=Path)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--require-improvement", action="store_true",
                        help="fail unless the witness beats the pinned baseline of 162 "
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
