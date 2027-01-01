#!/usr/bin/env python3
"""Exact verifier for long games of topswops with 27 cards (OEIS A000375, a(27)).

A deck holds the cards 1, 2, ..., 27 in some order. One move: look at the top card; if it is
k > 1, reverse the order of the top k cards. The game stops when card 1 is on top. The value
of a deck is the number of moves (reversals) made before it stops, so larger is better.

A witness is the starting order, top card first. Published baseline: 481 moves (table
of long games in annkake's Topswops-visualizer on GitHub, since 5 Dec 2026). That table
carries no licence, so the deck is not in this repository: only its SHA-256 is pinned.
See README.md.

Zero third-party dependencies, integer arithmetic only. Never relies on `assert`, so the
rejection controls stay active under `python -O`.
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import sys
from pathlib import Path
from typing import Any

N = 27
BASELINE = 481
MAX_MOVES = 100_000            # no game is this long: a(27) <= 64 * a(21) = 18048; see README.md
MAX_BYTES = 10_000
PROBLEM_DIR = Path(__file__).resolve().parent
BASELINE_RECORD = PROBLEM_DIR / "data" / "baseline.json"
BASELINE_SHA256 = "23175a17a7f76498d4ffa77276b2d3744199c7b288bab55628c8e035c2c2a832"
EXAMPLE_PATH = PROBLEM_DIR / "data" / "example_389.json"
EXAMPLE_VALUE = 389
# Proved values a(1), ..., a(8) of OEIS A000375. The self-test recomputes them by trying every deck.
SMALL_MAXIMA = (0, 1, 2, 4, 7, 10, 16, 22)


def _is_strict_int(x: Any) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def play(deck: list[int], max_moves: int) -> int:
    """Number of moves until card 1 is on top, or -1 if more than max_moves would be needed.

    `deck` must hold each of the cards 1..len(deck) exactly once, top card first.
    """
    cards = list(deck)
    moves = 0
    while cards[0] != 1:
        if moves >= max_moves:
            return -1
        k = cards[0]
        cards[:k] = cards[:k][::-1]
        moves += 1
    return moves


def _parse(doc: Any) -> tuple[str, list[int]]:
    if not isinstance(doc, dict):
        return "root must be a JSON object", []
    if set(doc) != {"n", "deck"}:
        return "the object must have exactly the keys \"n\" and \"deck\"", []
    if not _is_strict_int(doc["n"]) or doc["n"] != N:
        return f"n must be the exact integer {N}", []
    deck = doc["deck"]
    if not isinstance(deck, list):
        return "deck must be a list of card numbers", []
    if len(deck) != N:
        return f"deck must list exactly {N} cards", []
    seen = [False] * (N + 1)
    for position, card in enumerate(deck):
        if not _is_strict_int(card):
            return f"deck[{position}] is not an exact integer", []
        if not 1 <= card <= N:
            return f"deck[{position}] is outside 1..{N}", []
        if seen[card]:
            return f"card {card} appears more than once", []
        seen[card] = True
    return "", list(deck)


def verify_candidate(doc: Any) -> tuple[bool, list[str], int]:
    """Check a starting order of 27 cards and play it. Returns (ok, errors, number of moves)."""
    err, deck = _parse(doc)
    if err:
        return False, [err], 0
    moves = play(deck, MAX_MOVES)
    if moves < 0:
        return False, [f"the game does not stop within {MAX_MOVES} moves (resource cap)"], 0
    return True, [], moves


def canonical_sha256(doc: Any) -> str:
    """SHA-256 of a valid witness: the 27 card numbers, top first, joined by commas (ASCII)."""
    _, deck = _parse(doc)
    return hashlib.sha256(",".join(str(card) for card in deck).encode("ascii")).hexdigest()


def beats_baseline(value: int) -> bool:
    return value > BASELINE


def _no_dup_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"duplicate JSON key {key!a}")
        out[key] = value
    return out


def _no_nonfinite(token: str) -> Any:
    raise ValueError(f"non-finite JSON constant {token!a} is not allowed")


def parse_json(text: str) -> Any:
    """Strict JSON: duplicate keys and NaN / Infinity are errors."""
    return json.loads(text, object_pairs_hook=_no_dup_pairs, parse_constant=_no_nonfinite)


def _load(path: Path) -> tuple[Any, str]:
    try:
        if not path.is_file():
            return None, f"{path.name} is not a regular file"
        if path.stat().st_size > MAX_BYTES:
            return None, f"{path.name} exceeds {MAX_BYTES} bytes"
        with path.open("rb") as handle:
            raw = handle.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            return None, f"{path.name} exceeds {MAX_BYTES} bytes"
        return parse_json(raw.decode("utf-8")), ""
    except (OSError, ValueError, RecursionError) as exc:
        return None, f"cannot read {path.name}: {ascii(str(exc))}"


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


def self_test() -> int:
    def fail(msg: str) -> int:
        print(f"SELF-TEST FAILED: {msg}", file=sys.stderr)
        return 1

    err = _check_record()
    if err:
        return fail(err)

    # 1. The rule of the game, on games small enough to follow by hand.
    traces = {
        (1,): 0,
        (1, 3, 2): 0,
        (2, 1): 1,
        (3, 1, 2): 2,           # 312 -> 213 -> 123
        (3, 1, 4, 2): 4,        # 3142 -> 4132 -> 2314 -> 3214 -> 1234
        (2, 4, 1, 3): 4,        # 2413 -> 4213 -> 3124 -> 2134 -> 1234
        (3, 1, 4, 5, 2): 7,
    }
    for deck, want in traces.items():
        if play(list(deck), MAX_MOVES) != want:
            return fail(f"deck {deck} must take {want} moves")

    # 2. Every deck of 1 to 8 cards: the longest game must have the proved length, which never
    #    exceeds Knuth's bound F(n + 1) - 1 (Fibonacci numbers with F(1) = F(2) = 1) or, from
    #    3 cards on, twice the longest game with one card fewer (proof in README.md).
    fib_prev, fib = 1, 1                      # F(n), F(n + 1) for n = 1
    shorter = 0
    for n, want in enumerate(SMALL_MAXIMA, start=1):
        longest = max(play(list(p), MAX_MOVES) for p in itertools.permutations(range(1, n + 1)))
        if longest != want:
            return fail(f"the longest game with {n} cards must take {want} moves, got {longest}")
        if longest > fib - 1 or (n <= 5 and longest != fib - 1):
            return fail(f"the longest game with {n} cards disagrees with the Fibonacci bound {fib - 1}")
        if n >= 3 and longest > 2 * shorter:
            return fail(f"the longest game with {n} cards is more than twice {shorter}")
        shorter = longest
        fib_prev, fib = fib, fib_prev + fib

    # 3. The pinned example: a legal deck, 389 moves, not the baseline.
    example, err = _load(EXAMPLE_PATH)
    if err:
        return fail(err)
    ok, errs, value = verify_candidate(example)
    if not ok or value != EXAMPLE_VALUE:
        return fail(f"example witness: ok={ok}, value={value}, errs={errs}")
    if beats_baseline(value) or canonical_sha256(example) == BASELINE_SHA256:
        return fail("the example witness must not beat the baseline and must not be the baseline")
    if beats_baseline(BASELINE) or not beats_baseline(BASELINE + 1):
        return fail("only a value above the baseline counts as an improvement")
    deck = list(example["deck"])
    if play(deck, EXAMPLE_VALUE) != EXAMPLE_VALUE or play(deck, EXAMPLE_VALUE - 1) != -1:
        return fail("the move cap must allow exactly max_moves moves")

    # 4. Rejection controls, all made from the example deck.
    def with_deck(cards: Any, n: Any = N) -> dict[str, Any]:
        return {"n": n, "deck": cards}

    top, second = deck[0], deck[1]
    place_of = {card: position for position, card in enumerate(deck)}
    twice = list(deck)
    twice[place_of[2]] = 3                                  # card 3 twice, card 2 missing
    shifted = [card - 1 for card in deck]                   # the cards 0..26
    low = list(deck)
    low[place_of[N]] = 0
    high = list(deck)
    high[place_of[2]] = N + 1
    negative = list(deck)
    negative[place_of[2]] = -2
    as_bool = list(deck)
    as_bool[place_of[1]] = True                             # True == 1 in Python
    as_float = list(deck)
    as_float[1] = float(second)
    as_text = list(deck)
    as_text[1] = str(second)
    nested = list(deck)
    nested[1] = [second]
    as_none = list(deck)
    as_none[1] = None
    big = list(deck)
    big[1] = second + (N + 1) * 10**30
    short = [card for card in deck if card != N]            # a legal deck of 26 cards
    long = deck + [N + 1]                                   # a legal deck of 28 cards
    negatives: dict[str, Any] = {
        "one card twice and one missing": with_deck(twice),
        "cards numbered 0..26": with_deck(shifted),
        "card 0": with_deck(low),
        "card 28": with_deck(high),
        "negative card": with_deck(negative),
        "boolean true in place of card 1": with_deck(as_bool),
        "float card": with_deck(as_float),
        "card as a string": with_deck(as_text),
        "card as a nested list": with_deck(nested),
        "card as null": with_deck(as_none),
        "card far out of range": with_deck(big),
        "26 cards": with_deck(short),
        "26 cards with n = 26": with_deck(short, N - 1),
        "28 cards": with_deck(long),
        "28 cards with n = 28": with_deck(long, N + 1),
        "one card": with_deck([top]),
        "empty deck": with_deck([]),
        "deck inside a list": with_deck([deck]),
        "deck as a string": with_deck(",".join(str(card) for card in deck)),
        "deck as an object": with_deck({str(i): card for i, card in enumerate(deck)}),
        "n as a float": with_deck(deck, float(N)),
        "n as a string": with_deck(deck, str(N)),
        "n as a boolean": with_deck(deck, True),
        "n missing": {"deck": deck},
        "deck missing": {"n": N},
        "extra key": {"n": N, "deck": deck, "moves": BASELINE + 1},
        "wrong root type": [with_deck(deck)],
        "root is the bare deck": deck,
    }
    for name, bad in negatives.items():
        if verify_candidate(bad)[0]:
            return fail(f"negative control '{name}' was accepted")

    # 5. The strict JSON reader.
    if parse_json('{"n": 27, "deck": [1]}') != {"n": 27, "deck": [1]}:
        return fail("the JSON reader must read a plain object")
    bad_texts = {
        "duplicate key": '{"n": 27, "deck": [1], "deck": [2]}',
        "NaN": '{"n": NaN, "deck": []}',
        "Infinity": '{"n": 27, "deck": [Infinity]}',
        "truncated": '{"n": 27, "deck": [1, 2',
        "two documents": '{"n": 27, "deck": [1]} {"n": 27, "deck": [1]}',
    }
    for name, text in bad_texts.items():
        try:
            parse_json(text)
        except ValueError:
            continue
        return fail(f"malformed JSON control '{name}' was accepted")

    print(
        f"OK: example deck of {N} cards verified ({value} moves; baseline {BASELINE} is pinned by SHA-256 only), "
        f"longest games recomputed for 1 to {len(SMALL_MAXIMA)} cards, "
        f"{len(negatives) + len(bad_texts)} rejection controls rejected."
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", nargs="?", type=Path)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument(
        "--require-improvement",
        action="store_true",
        help=f"Fail unless the deck beats the pinned paper baseline {BASELINE}. "
        "scripts/check_witness.py compares with the live record.",
    )
    parser.add_argument(
        "--check-baseline",
        action="store_true",
        help="Also require the deck to be the published baseline itself (matched by SHA-256; see README.md).",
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
    ok, errs, value = verify_candidate(doc)
    if not ok:
        for e in errs:
            print(f"ERROR: {e}", file=sys.stderr)
        return 1
    if args.check_baseline and (value != BASELINE or canonical_sha256(doc) != BASELINE_SHA256):
        print("ERROR: valid deck, but it is not the published baseline pinned by SHA-256", file=sys.stderr)
        return 1
    if args.require_improvement and not beats_baseline(value):
        print(f"ERROR: valid deck ({value} moves) does not beat the paper baseline {BASELINE}", file=sys.stderr)
        return 1
    print(json.dumps({"verified": True, "metric_value": value}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
