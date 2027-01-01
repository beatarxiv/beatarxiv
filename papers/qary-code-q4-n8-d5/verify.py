#!/usr/bin/env python3
"""Exact verifier for codes over four symbols with length 8 and distance 5, A_4(8, 5).

A witness lists words of length 8 over the symbols 0, 1, 2, 3. It is accepted when no word
is listed twice and every two words differ in at least 5 positions. metric_value is the
number of words, so larger is better. The code need not be linear.

BASELINE = 76 is the lower bound of A. Laaksonen and P. R. J. Ostergard (2017), as listed in
A. E. Brouwer's table of quaternary codes. data/baseline_m76.json is a code of that size
built for this folder; README.md has the script.

Python standard library only, integer arithmetic only. Never relies on `assert`, so the
rejection controls stay active under `python -O`.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

Q = 4
N = 8
D = 5
BASELINE = 76
MAX_CODEWORDS = 1_000  # resource cap; at most 128 words are possible
MAX_BYTES = 200_000
MAX_INT_CHARS = 12     # longer integer literals are rejected while parsing
PROBLEM_DIR = Path(__file__).resolve().parent
PINS_PATH = PROBLEM_DIR / "data" / "pins.json"
BASELINE_REL = "data/baseline_m76.json"
BASELINE_PATH = PROBLEM_DIR / BASELINE_REL


def _is_strict_int(x: Any) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def verify_code(doc: Any, q: int = Q, n: int = N, d: int = D) -> tuple[bool, list[str], int]:
    """Check a code of length n over 0..q-1 over all pairs of words. Returns (ok, errors, size)."""
    if not isinstance(doc, dict):
        return False, ["root must be a JSON object"], 0
    if set(doc) != {"q", "n", "d", "codewords"}:
        return False, ['the object must have exactly the keys "q", "n", "d" and "codewords"'], 0
    for key, want in (("q", q), ("n", n), ("d", d)):
        if not _is_strict_int(doc[key]) or doc[key] != want:
            return False, [f"{key} must be the exact integer {want}"], 0
    raw = doc["codewords"]
    if not isinstance(raw, list) or not raw:
        return False, ["codewords must be a non-empty list"], 0
    if len(raw) > MAX_CODEWORDS:
        return False, [f"at most {MAX_CODEWORDS} codewords are accepted (resource cap)"], 0

    words: list[tuple[int, ...]] = []
    for i, item in enumerate(raw):
        if not isinstance(item, list) or len(item) != n:
            return False, [f"codeword {i} must be a list of {n} symbols"], 0
        if any(not _is_strict_int(s) or not 0 <= s < q for s in item):
            return False, [f"codeword {i} must hold exact integers in 0..{q - 1}"], 0
        words.append(tuple(item))
    if len(set(words)) != len(words):
        return False, ["codewords must be distinct"], 0

    for i, a in enumerate(words):
        for j in range(i + 1, len(words)):
            dist = sum(x != y for x, y in zip(a, words[j]))
            if dist < d:
                return False, [f"codewords {i} and {j} are at distance {dist}, less than {d}"], 0
    return True, [], len(words)


def beats_baseline(value: int) -> bool:
    return value > BASELINE


def _no_dup_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate JSON key")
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
    """Parse JSON bytes. Duplicate keys, NaN, floats, long integers and bad UTF-8 raise ValueError."""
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


def self_test() -> int:
    def fail(msg: str) -> int:
        print(f"SELF-TEST FAILED: {msg}", file=sys.stderr)
        return 1

    # 1. The pinned 76-word baseline.
    pins, err = _load(PINS_PATH)
    if err:
        return fail(err)
    try:
        baseline_bytes = BASELINE_PATH.read_bytes()
    except OSError as exc:
        return fail(f"cannot read the baseline: {exc}")
    if hashlib.sha256(baseline_bytes).hexdigest() != pins["files"][BASELINE_REL]:
        return fail(f"{BASELINE_REL} does not match its pinned SHA-256")
    baseline, err = _load(BASELINE_PATH)
    if err:
        return fail(err)
    ok, errs, value = verify_code(baseline)
    if not ok or value != BASELINE:
        return fail(f"baseline: ok={ok}, value={value}, errors={errs}")
    if beats_baseline(value) or not beats_baseline(value + 1):
        return fail("only a code with more words than the baseline may count as an improvement")

    # 2. Small exact cases: the ternary Hamming code (9 words, distance 3, best possible) and
    #    the 16 words (a, b, a+b, a+2b) over the field with four elements (distance 3, best possible).
    hamming = [[a, b, (a + b) % 3, (a + 2 * b) % 3] for a in range(3) for b in range(3)]
    if verify_code({"q": 3, "n": 4, "d": 3, "codewords": hamming}, 3, 4, 3) != (True, [], 9):
        return fail("the ternary Hamming code must be accepted with 9 words")
    if verify_code({"q": 3, "n": 4, "d": 4, "codewords": hamming}, 3, 4, 4)[0]:
        return fail("the ternary Hamming code was accepted at distance 4")
    double = [0, 2, 3, 1]  # multiplication by a generator of the field with four elements; addition is xor
    mds = [[a, b, a ^ b, a ^ double[b]] for a in range(4) for b in range(4)]
    if verify_code({"q": 4, "n": 4, "d": 3, "codewords": mds}, 4, 4, 3) != (True, [], 16):
        return fail("the 16-word code of length 4 must be accepted")
    if verify_code({"q": 4, "n": 4, "d": 3, "codewords": mds + [[0, 0, 0, 1]]}, 4, 4, 3)[0]:
        return fail("the 16-word code of length 4 with a 17th word was accepted")

    # 3. Distance exactly 5 is allowed, distance 4 is not.
    words = baseline["codewords"]

    def changed(new_words: Any, **keys: Any) -> dict[str, Any]:
        doc = {"q": Q, "n": N, "d": D, "codewords": new_words}
        doc.update(keys)
        return doc

    if verify_code(changed([[0] * 8, [0, 0, 0, 1, 1, 2, 2, 3]])) != (True, [], 2):
        return fail("two words at distance exactly 5 must be accepted")

    # 4. Rejection controls.
    first = words[0]
    near = [(first[0] + 1) % Q] + first[1:]
    negatives: dict[str, Any] = {
        "two words at distance 4": changed([[0] * 8, [0, 0, 0, 0, 1, 2, 3, 1]]),
        "77th word next to the first": changed(words + [near]),
        "duplicate word": changed(words + [list(first)]),
        "symbol 4": changed([[4] + first[1:]]),
        "symbol -1": changed([[-1] + first[1:]]),
        "true as a symbol": changed([[True] + first[1:]]),
        "symbol as a string": changed([[str(first[0])] + first[1:]]),
        "float symbol": changed([[float(first[0])] + first[1:]]),
        "word of length 7": changed([w[:-1] for w in words]),
        "word of length 9": changed([w + [0] for w in words]),
        "word as a string": changed(["".join(str(s) for s in first)]),
        "nested word": changed([[first] * 8]),
        "no words": changed([]),
        "codewords not a list": changed({"0": first}),
        "more words than the cap": changed([first] * (MAX_CODEWORDS + 1)),
        "wrong d": changed(words, d=4),
        "wrong q": changed(words, q=5),
        "float n": changed(words, n=8.0),
        "missing d": {"q": Q, "n": N, "codewords": words},
        "extra key": changed(words, size=77),
        "wrong root type": [baseline],
    }
    for name, bad in negatives.items():
        if verify_code(bad)[0]:
            return fail(f"negative control '{name}' was accepted")
    if verify_code({"q": 4, "n": True, "d": True, "codewords": [[0], [1]]}, 4, 1, 1)[0]:
        return fail("true was accepted as n = d = 1")

    # 5. Input that the JSON reader must refuse.
    hostile = {
        "duplicate key": b'{"n": 9, "n": 8}',
        "float": b'{"n": 8.0}',
        "exponent": b'{"n": 8e0}',
        "NaN": b'{"n": NaN}',
        "long integer": b'{"n": ' + b"1" * 5000 + b"}",
        "deep nesting": b"[" * 100_000,
        "bad UTF-8": b'{"n": "\xff"}',
        "trailing text": b"{}{}",
    }
    for name, body in hostile.items():
        try:
            strict_loads(body)
        except (ValueError, RecursionError):
            continue
        return fail(f"hostile input '{name}' was parsed")

    print(
        f"OK: baseline code with {value} words verified, two small best-possible codes checked, "
        f"{len(negatives) + 3} rejection controls and {len(hostile)} hostile inputs rejected."
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify a code over four symbols for A_4(8, 5).")
    parser.add_argument("candidate", nargs="?", type=Path, help="path to the candidate JSON file")
    parser.add_argument("--self-test", action="store_true", help="run the built-in positive and negative controls")
    parser.add_argument(
        "--require-improvement",
        action="store_true",
        help=f"fail unless the code has more than the pinned baseline of {BASELINE} words; "
        "scripts/check_witness.py compares with the live record",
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
    ok, errs, value = verify_code(doc)
    if not ok:
        for e in errs:
            print(f"ERROR: {e}", file=sys.stderr)
        return 1
    if args.require_improvement and not beats_baseline(value):
        print(f"ERROR: valid code ({value} words) does not beat the baseline {BASELINE}", file=sys.stderr)
        return 1
    print(json.dumps({"verified": True, "metric_value": value}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
