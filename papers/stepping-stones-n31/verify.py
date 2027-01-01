#!/usr/bin/env python3
"""Exact verifier for the stepping stones puzzle with 31 ones (OEIS A337663, a(31)).

The board is the infinite square grid; the neighbours of a cell are the eight cells that
differ from it by at most 1 in each coordinate. First 31 stones marked 1 are put on 31
distinct cells. Then stones marked 2, 3, 4, ..., m are placed in this order: stone k goes
on an empty cell whose neighbours hold, at that moment, stones summing to exactly k.
metric_value is m, the largest number placed, so larger is better.

A witness lists the cells of the ones and then the cells of stones 2, 3, ..., m in the
order of play, so the verifier replays the game move by move. Published baseline: m = 277
(Al Zimmermann's Programming Contests, Stepping Stones final report, improvement after the
contest by David Spencer, 5 Nov 2022). That board carries no licence, so only a SHA-256 of it is
pinned here; see README.md.

Zero third-party dependencies, integer arithmetic only. Never relies on `assert`, so the
rejection controls stay active under `python -O`.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

N_ONES = 31
BASELINE = 277
MAX_COORD = 9_999      # cells are [row, column] with 0 <= row, column <= MAX_COORD
MAX_STONES = 8_000     # stones 2..m; above the proved bound a(31) <= 5649, see README.md
MAX_BYTES = 500_000
MAX_INT_CHARS = 12     # longer integer literals are rejected while parsing
PROBLEM_DIR = Path(__file__).resolve().parent
BASELINE_RECORD = PROBLEM_DIR / "data" / "baseline.json"
BASELINE_SHA256 = "516f16f89b396226643072ed45f1df69e64b33dc6dd51afcf382589cd921ea30"
EXAMPLE_PATH = PROBLEM_DIR / "data" / "example_m188.json"
EXAMPLE_VALUE = 188
EXAMPLE_FILE_SHA256 = "352e894cf6c0f42a3a9aea5b14d08e3d184ee78950feeae89bd386cda3b946ef"

Cell = tuple[int, int]

# The eight neighbours of a cell: every (dr, dc) in {-1, 0, 1}^2 except (0, 0).
NEIGHBOURS: tuple[Cell, ...] = tuple((dr, dc) for dr in (-1, 0, 1) for dc in (-1, 0, 1) if dr != 0 or dc != 0)

# The eight symmetries of the square grid: (a, b, c, d) maps (row, col) to (a*row + b*col, c*row + d*col).
SYMMETRIES: tuple[tuple[int, int, int, int], ...] = (
    (1, 0, 0, 1), (1, 0, 0, -1), (-1, 0, 0, 1), (-1, 0, 0, -1),
    (0, 1, 1, 0), (0, 1, -1, 0), (0, -1, 1, 0), (0, -1, -1, 0),
)


def _is_strict_int(x: Any) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def replay(n_ones: int, ones: list[Cell], stones: list[Cell]) -> tuple[str, int]:
    """Replay a game. Returns ("", m) when every move is legal, else (reason, 0).

    `ones` are the cells of the stones marked 1 and `stones[i]` is the cell of stone i + 2.
    The board holds only the stones placed so far, so the neighbour sum of stone k counts
    the ones and the stones 2..k-1 and nothing placed later.
    """
    if len(ones) != n_ones:
        return f"exactly {n_ones} ones are required, got {len(ones)}", 0
    board: dict[Cell, int] = {}
    for cell in ones:
        if cell in board:
            return f"two ones on cell {list(cell)}", 0
        board[cell] = 1
    k = 1
    for cell in stones:
        k += 1
        if cell in board:
            return f"stone {k} is placed on cell {list(cell)}, which already holds {board[cell]}", 0
        r, c = cell
        total = 0
        for dr, dc in NEIGHBOURS:
            total += board.get((r + dr, c + dc), 0)
        if total != k:
            return f"stone {k} on cell {list(cell)} has neighbours summing to {total}, not {k}", 0
        board[cell] = k
    return "", k


def _cells(raw: Any, name: str) -> tuple[str, list[Cell]]:
    out: list[Cell] = []
    for item in raw:
        if not isinstance(item, list) or len(item) != 2:
            return f"every entry of {name} must be a list [row, column] of two integers", []
        r, c = item
        if not _is_strict_int(r) or not _is_strict_int(c):
            return f"every entry of {name} must hold two exact integers (no booleans, floats or strings)", []
        if not (0 <= r <= MAX_COORD and 0 <= c <= MAX_COORD):
            return f"cell {item} in {name} is outside 0..{MAX_COORD} (shift the board and close up empty gaps; resource cap)", []
        out.append((r, c))
    return "", out


def _parse(doc: Any) -> tuple[str, list[Cell], list[Cell]]:
    if not isinstance(doc, dict):
        return "root must be a JSON object", [], []
    if set(doc) != {"n", "ones", "stones"}:
        return 'the object must have exactly the keys "n", "ones" and "stones"', [], []
    if not _is_strict_int(doc["n"]) or doc["n"] != N_ONES:
        return f"n must be the exact integer {N_ONES}", [], []
    raw_ones, raw_stones = doc["ones"], doc["stones"]
    if not isinstance(raw_ones, list) or len(raw_ones) != N_ONES:
        return f"ones must be a list of exactly {N_ONES} cells", [], []
    if not isinstance(raw_stones, list) or not raw_stones:
        return "stones must be a non-empty list of cells (the cells of stones 2, 3, ...)", [], []
    if len(raw_stones) > MAX_STONES:
        return f"stones may hold at most {MAX_STONES} cells (resource cap)", [], []
    err, ones = _cells(raw_ones, "ones")
    if err:
        return err, [], []
    err, stones = _cells(raw_stones, "stones")
    if err:
        return err, [], []
    return "", ones, stones


def verify_candidate(doc: Any) -> tuple[bool, list[str], int]:
    """Check a play from 31 ones. Returns (ok, errors, m) with m the largest stone placed."""
    err, ones, stones = _parse(doc)
    if err:
        return False, [err], 0
    err, value = replay(N_ONES, ones, stones)
    if err:
        return False, [err], 0
    return True, [], value


def canonical_sha256(ones: list[Cell], stones: list[Cell]) -> str:
    """SHA-256 of a play, unchanged by translating, rotating or reflecting the board and by
    reordering the ones.

    For each of the eight symmetries of the grid, map every cell, then translate so that the
    smallest row and the smallest column are 0. Write the ones in increasing (row, column)
    order followed by the stones in order of play, and keep the symmetry whose sequence of
    cells is smallest (compared cell by cell as integer pairs). The hash is taken over the
    ASCII text made of the line 'n m' and then one line 'row column' per cell of that
    sequence, joined by newlines, with no trailing newline.
    """
    best: tuple[list[Cell], list[Cell]] | None = None
    for a, b, c, d in SYMMETRIES:
        t_ones = [(a * r + b * col, c * r + d * col) for r, col in ones]
        t_stones = [(a * r + b * col, c * r + d * col) for r, col in stones]
        r0 = min(r for r, _ in t_ones + t_stones)
        c0 = min(col for _, col in t_ones + t_stones)
        key = (sorted((r - r0, col - c0) for r, col in t_ones), [(r - r0, col - c0) for r, col in t_stones])
        if best is None or key < best:
            best = key
    if best is None:
        return ""
    lines = [f"{len(ones)} {len(stones) + 1}"] + [f"{r} {col}" for r, col in best[0] + best[1]]
    return hashlib.sha256("\n".join(lines).encode("ascii")).hexdigest()


def beats_baseline(value: int) -> bool:
    return value > BASELINE


def _no_dup_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"duplicate JSON key {key!r}")
        out[key] = value
    return out


def _no_constant(token: str) -> Any:
    raise ValueError(f"non-finite JSON constant {token!r} is not allowed")


def _no_float(token: str) -> Any:
    raise ValueError(f"non-integer number {token[:20]!r} is not allowed")


def _small_int(token: str) -> int:
    if len(token) > MAX_INT_CHARS:
        raise ValueError("integer literal is too long")
    return int(token)


def strict_loads(raw: bytes) -> Any:
    """Parse JSON bytes; duplicate keys, NaN/Infinity, floats, long integers and bad UTF-8 raise ValueError."""
    return json.loads(
        raw.decode("utf-8"),
        object_pairs_hook=_no_dup_pairs,
        parse_constant=_no_constant,
        parse_float=_no_float,
        parse_int=_small_int,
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


def _check_record() -> str:
    """The pinned baseline record must agree with the constants in this file."""
    record, err = _load(BASELINE_RECORD)
    if err:
        return err
    if not isinstance(record, dict):
        return "data/baseline.json must be a JSON object"
    if record.get("value") != BASELINE or record.get("witness_sha256") != BASELINE_SHA256:
        return "data/baseline.json disagrees with BASELINE or BASELINE_SHA256"
    return ""


# Plays found by a search written for stepping-stones-n10. They reach the proved optima a(2) = 16 and
# a(3) = 28 (OEIS A337663) and exercise the replay routine at other numbers of ones.
_TWO_ONES: tuple[list[Cell], list[Cell]] = (
    [(1, 1), (3, 3)],
    [(2, 2), (3, 2), (4, 3), (4, 4), (2, 1), (2, 0), (4, 2), (5, 4), (3, 4), (2, 4), (5, 2), (3, 0), (1, 0),
     (0, 1), (0, 2)],
)
_THREE_ONES: tuple[list[Cell], list[Cell]] = (
    [(1, 7), (3, 3), (5, 2)],
    [(4, 2), (4, 1), (4, 3), (3, 4), (2, 4), (5, 3), (6, 2), (6, 1), (3, 2), (3, 5), (2, 6), (2, 7), (2, 8),
     (3, 1), (6, 3), (7, 1), (1, 5), (0, 6), (0, 7), (0, 8), (2, 3), (5, 1), (7, 3), (2, 1), (7, 0), (5, 4),
     (1, 3)],
)


def self_test() -> int:
    def fail(msg: str) -> int:
        print(f"SELF-TEST FAILED: {msg}", file=sys.stderr)
        return 1

    err = _check_record()
    if err:
        return fail(err)

    # 1. The replay routine at other numbers of ones.
    if replay(1, [(5, 5)], []) != ("", 1):
        return fail("a single one with no further stone must score 1")
    for cell in [(5 + dr, 5 + dc) for dr, dc in NEIGHBOURS] + [(5, 7), (0, 0)]:
        if not replay(1, [(5, 5)], [cell])[0]:
            return fail("with a single one, stone 2 can never be placed")
    for name, (ones, stones), n, value in (("two ones", _TWO_ONES, 2, 16), ("three ones", _THREE_ONES, 3, 28)):
        if replay(n, ones, stones) != ("", value):
            return fail(f"the {name} play must be accepted with value {value}")
        for cut in range(len(stones)):
            if replay(n, ones, stones[:cut]) != ("", cut + 1):
                return fail(f"every prefix of the {name} play must be accepted")
        if not replay(n + 1, ones, stones)[0] or not replay(n - 1, ones, stones)[0]:
            return fail(f"the {name} play must be rejected for another number of ones")
        if not replay(n, ones, stones[:3] + [stones[4], stones[3]] + stones[5:])[0]:
            return fail(f"the {name} play must be rejected when stones 5 and 6 swap cells")
        if not replay(n, ones, stones[1:])[0]:
            return fail(f"the {name} play must be rejected when stone 2 is left out")
        if not replay(n, ones, stones + [ones[0]])[0] or not replay(n, ones, stones + [stones[0]])[0]:
            return fail(f"the {name} play must be rejected when a stone lands on an occupied cell")
    # Legal if only the four orthogonal neighbours counted; with all eight, stone 3 sees 5.
    if not replay(3, [(0, 1), (2, 1), (1, 3)], [(1, 1), (1, 2)])[0]:
        return fail("a play that is legal only under the four-neighbour rule was accepted")
    # Cells two steps away are not neighbours: stone 3 on (0, 3) sees only the one on (0, 2), not the 2 on (0, 1).
    if not replay(2, [(0, 0), (0, 2)], [(0, 1), (0, 3)])[0]:
        return fail("a play that is legal only if cells two steps away were neighbours was accepted")
    # A stone with no neighbours at all sees 0.
    if not replay(2, [(0, 0), (0, 2)], [(0, 1), (2, 1)])[0]:
        return fail("a stone with no neighbours was accepted")

    # 2. The pinned example for 31 ones.
    try:
        example_bytes = EXAMPLE_PATH.read_bytes()
    except OSError as exc:
        return fail(f"cannot read the example witness: {exc}")
    if hashlib.sha256(example_bytes).hexdigest() != EXAMPLE_FILE_SHA256:
        return fail("data/example_m188.json does not match its pinned SHA-256")
    example, err = _load(EXAMPLE_PATH)
    if err:
        return fail(err)
    ok, errs, val = verify_candidate(example)
    if not ok or val != EXAMPLE_VALUE:
        return fail(f"example witness: ok={ok}, val={val}, errs={errs}")
    _, ex_ones, ex_stones = _parse(example)
    ex_hash = canonical_sha256(ex_ones, ex_stones)
    if beats_baseline(val) or ex_hash == BASELINE_SHA256:
        return fail("the example witness must score below the baseline and must not be the baseline")

    # 3. The canonical hash ignores symmetries, translations and the order of the ones only.
    for a, b, c, d in SYMMETRIES:
        moved_ones = [(a * r + b * col + 40, c * r + d * col + 70) for r, col in reversed(ex_ones)]
        moved_stones = [(a * r + b * col + 40, c * r + d * col + 70) for r, col in ex_stones]
        if replay(N_ONES, moved_ones, moved_stones) != ("", EXAMPLE_VALUE):
            return fail("a rotated, reflected or translated copy of the example must stay legal")
        if canonical_sha256(moved_ones, moved_stones) != ex_hash:
            return fail("the canonical hash must not change under a symmetry of the grid")
    if canonical_sha256(ex_ones, ex_stones[:-1]) == ex_hash:
        return fail("the canonical hash must change when a stone is removed")

    # 4. Rejection controls built from the example.
    def clone() -> Any:
        return json.loads(json.dumps(example))

    negatives: dict[str, Any] = {}

    doc = clone()
    doc["stones"][0], doc["stones"][1] = doc["stones"][1], doc["stones"][0]
    negatives["stones 2 and 3 swap cells (order of play matters)"] = doc

    doc = clone()
    doc["stones"] = doc["stones"][::-1]
    negatives["stones listed in reverse order"] = doc

    doc = clone()
    del doc["stones"][10]
    negatives["one stone left out, later stones renumbered"] = doc

    doc = clone()
    doc["stones"].append([doc["stones"][-1][0], doc["stones"][-1][1] + 1])
    negatives["one more stone on a cell whose neighbours do not sum to it"] = doc

    doc = clone()
    doc["stones"].append(list(doc["stones"][0]))
    negatives["one more stone on a cell that holds stone 2"] = doc

    doc = clone()
    doc["stones"][-1] = list(doc["ones"][0])
    negatives["last stone placed on a one"] = doc

    doc = clone()
    doc["stones"][-1] = [doc["stones"][-1][0] + 300, doc["stones"][-1][1] + 300]
    negatives["last stone on a far-away cell with no neighbours"] = doc

    doc = clone()
    doc["ones"][1] = list(doc["ones"][0])
    negatives["a one listed twice"] = doc

    doc = clone()
    doc["ones"].append([500, 500])
    negatives["32 ones"] = doc

    doc = clone()
    doc["ones"].append([500, 500])
    doc["n"] = 32
    negatives["32 ones declared as n = 32"] = doc

    doc = clone()
    doc["ones"].pop()
    negatives["30 ones"] = doc

    doc = clone()
    doc["ones"][0] = [doc["ones"][0][0], doc["ones"][0][1] + 1]
    negatives["a one moved by one cell"] = doc

    doc = clone()
    doc["stones"] = []
    negatives["no stones"] = doc

    # True equals 1 in Python, so put it where a 1 is correct: nothing else is wrong with the play.
    doc = clone()
    cell = next((cell for cell in doc["stones"] if cell[0] == 1), None)
    if cell is None:
        return fail("the example has no stone in row 1 for the boolean control")
    cell[0] = True
    negatives["bool as coordinate"] = doc

    doc = clone()
    doc["stones"][0][0] = float(doc["stones"][0][0])
    negatives["float as coordinate"] = doc

    doc = clone()
    doc["stones"][0][0] = str(doc["stones"][0][0])
    negatives["string as coordinate"] = doc

    doc = clone()
    doc["stones"][0] = [doc["stones"][0]]
    negatives["nested cell"] = doc

    doc = clone()
    doc["stones"][0] = doc["stones"][0] + [0]
    negatives["cell with three coordinates"] = doc

    doc = clone()
    doc["ones"] = [[r - 1, c] for r, c in doc["ones"]]
    doc["stones"] = [[r - 1, c] for r, c in doc["stones"]]
    negatives["negative coordinate"] = doc

    doc = clone()
    doc["ones"] = [[r, c + MAX_COORD] for r, c in doc["ones"]]
    doc["stones"] = [[r, c + MAX_COORD] for r, c in doc["stones"]]
    negatives["coordinate above the cap"] = doc

    doc = clone()
    doc["stones"] = doc["stones"] + [[9000, 9000]] * (MAX_STONES + 1 - len(doc["stones"]))
    negatives["more stones than the cap"] = doc

    doc = clone()
    doc["n"] = True
    negatives["bool as n"] = doc

    doc = clone()
    doc["n"] = 31.0
    negatives["float as n"] = doc

    doc = clone()
    doc["value"] = 278
    negatives["extra key"] = doc

    doc = clone()
    del doc["ones"]
    negatives["missing ones"] = doc

    doc = clone()
    doc["stones"] = {"0": doc["stones"]}
    negatives["stones not a list"] = doc

    negatives["wrong root type"] = [example]

    for name, bad in negatives.items():
        if verify_candidate(bad)[0]:
            return fail(f"negative control '{name}' was accepted")

    # 5. The JSON reader rejects what the value checks could not see.
    text = example_bytes.decode("utf-8")
    hostile = {
        "duplicate key": text.replace('"n": 31,', '"n": 32, "n": 31,', 1),
        "float literal": text.replace('"n": 31,', '"n": 31.0,', 1),
        "exponent literal": text.replace('"n": 31,', '"n": 31e0,', 1),
        "NaN": text.replace('"n": 31,', '"n": NaN,', 1),
        "long integer": text.replace('"n": 31,', '"n": ' + "1" * 5000 + ",", 1),
        "deep nesting": "[" * 100000,
        "trailing text": text + "{}",
    }
    for name, body in hostile.items():
        if body == text:
            return fail(f"hostile input '{name}' was not built")
        try:
            strict_loads(body.encode("utf-8"))
        except (ValueError, RecursionError):
            continue
        return fail(f"hostile input '{name}' was parsed")
    try:
        strict_loads(b'{"n": 31, "ones": "\xff"}')
    except ValueError:
        pass
    else:
        return fail("invalid UTF-8 was parsed")

    print(
        f"OK: example play to {val} verified (baseline {BASELINE} is pinned by SHA-256 only), "
        f"optimal plays for 2 and 3 ones replayed, {len(negatives)} rejection controls and "
        f"{len(hostile) + 1} hostile inputs rejected."
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", nargs="?", type=Path)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument(
        "--require-improvement",
        action="store_true",
        help=f"Fail unless the witness beats the pinned paper baseline {BASELINE}. "
        "scripts/check_witness.py compares with the live record.",
    )
    parser.add_argument(
        "--check-baseline",
        action="store_true",
        help="Also require the witness to be the published baseline itself (matched by SHA-256; see README.md).",
    )
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.candidate is None:
        parser.error("provide a candidate JSON or use --self-test")

    doc, err = _load(args.candidate)
    if err:
        print(f"ERROR: {err}", file=sys.stderr)
        return 1
    ok, errs, val = verify_candidate(doc)
    if not ok:
        for e in errs:
            print(f"ERROR: {e}", file=sys.stderr)
        return 1
    if args.check_baseline:
        _, ones, stones = _parse(doc)
        if val != BASELINE or canonical_sha256(ones, stones) != BASELINE_SHA256:
            print("ERROR: valid witness, but it is not the published baseline pinned by SHA-256", file=sys.stderr)
            return 1
    if args.require_improvement and not beats_baseline(val):
        print(f"ERROR: valid witness (value {val}) does not beat the paper baseline {BASELINE}", file=sys.stderr)
        return 1
    print(json.dumps({"verified": True, "metric_value": val}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
