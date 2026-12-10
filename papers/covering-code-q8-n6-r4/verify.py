#!/usr/bin/env python3
"""Exact verifier for small 8-ary covering codes of length 6 and covering radius 4 (K_8(6, 4)).

K_q(n, R) is the smallest size of a code C in {0, ..., q-1}^n such that every word of the
space is within Hamming distance R of some codeword. A witness lists the codewords; it is
accepted when all 8^6 = 262144 words are covered within distance 4. metric_value is the
number of codewords, so smaller is better. Published baseline: 19 codewords
(arXiv:2608.19872, Table 1). The upstream file carries no licence, so only its SHA-256 is
pinned here; see README.md.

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

Q = 8
N = 6
RADIUS = 4
BASELINE = 19
MAX_CODEWORDS = 512
MAX_BYTES = 2_000_000
PROBLEM_DIR = Path(__file__).resolve().parent
BASELINE_RECORD = PROBLEM_DIR / "data" / "baseline.json"
BASELINE_SHA256 = "f1e1e425e6b586b983ee67247128f75ee620ff1459c91713ee207110860c7eda"
EXAMPLE_PATH = PROBLEM_DIR / "data" / "example_m64.json"
EXAMPLE_VALUE = 64


def _is_strict_int(x: Any) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def first_uncovered(code: list[tuple[int, ...]], q: int, n: int, radius: int) -> tuple[int, ...] | None:
    """Return a word at distance > radius from every codeword, or None when the code covers q^n.

    A word is within distance `radius` of a codeword exactly when the two agree in at least
    n - radius positions, so for every codeword and every set of n - radius positions all
    words that agree with the codeword there are marked.
    """
    keep = n - radius
    weights = [q ** (n - 1 - i) for i in range(n)]  # word (w_0, ..., w_{n-1}) has index sum w_i * q^(n-1-i)
    covered = bytearray(q ** n)
    for positions in itertools.combinations(range(n), keep):
        free = [i for i in range(n) if i not in positions]
        offsets = [0]
        for i in free:
            offsets = [o + d * weights[i] for o in offsets for d in range(q)]
        for word in code:
            base = sum(word[i] * weights[i] for i in positions)
            for o in offsets:
                covered[base + o] = 1
    idx = covered.find(0)
    if idx < 0:
        return None
    return tuple((idx // weights[i]) % q for i in range(n))


def _parse(doc: Any) -> tuple[str, list[tuple[int, ...]]]:
    if not isinstance(doc, dict):
        return "root must be a JSON object", []
    for key, want in (("q", Q), ("n", N), ("radius", RADIUS)):
        if not _is_strict_int(doc.get(key)) or doc[key] != want:
            return f"{key} must be the exact integer {want}", []
    raw = doc.get("codewords")
    if not isinstance(raw, list) or not raw:
        return "codewords must be a non-empty list", []
    if len(raw) > MAX_CODEWORDS:
        return f"at most {MAX_CODEWORDS} codewords are accepted (resource cap)", []
    code: list[tuple[int, ...]] = []
    for w in raw:
        if not isinstance(w, list) or len(w) != N:
            return f"every codeword must be a list of {N} symbols", []
        if any(not _is_strict_int(s) or not 0 <= s < Q for s in w):
            return f"every symbol must be an exact integer in 0..{Q - 1}", []
        code.append(tuple(w))
    if len(set(code)) != len(code):
        return "codewords must be distinct", []
    return "", code


def verify_candidate(doc: Any) -> tuple[bool, list[str], int]:
    """Check an 8-ary code of length 6 with covering radius at most 4. Returns (ok, errors, size)."""
    err, code = _parse(doc)
    if err:
        return False, [err], 0
    missing = first_uncovered(code, Q, N, RADIUS)
    if missing is not None:
        return False, [f"word {list(missing)} is at distance more than {RADIUS} from every codeword"], 0
    return True, [], len(code)


def canonical_sha256(doc: Any) -> str:
    """SHA-256 of a valid witness: the codewords as digit strings, sorted, one per line."""
    _, code = _parse(doc)
    text = "\n".join(sorted("".join(str(s) for s in w) for w in code))
    return hashlib.sha256(text.encode("ascii")).hexdigest()


def beats_baseline(value: int) -> bool:
    return value < BASELINE


def self_test() -> int:
    def fail(msg: str) -> int:
        print(f"SELF-TEST FAILED: {msg}", file=sys.stderr)
        return 1

    err = _check_record()
    if err:
        return fail(err)

    # Small exact cases for the covering routine.
    rep3 = [(0, 0, 0), (1, 1, 1)]  # binary repetition code, covering radius 1
    ham3 = [(a, b, (a + b) % 3, (a + 2 * b) % 3) for a in range(3) for b in range(3)]  # perfect ternary Hamming code
    if first_uncovered(rep3, 2, 3, 1) is not None or first_uncovered(ham3, 3, 4, 1) is not None:
        return fail("a perfect code must cover the whole space")
    if first_uncovered(rep3[:1], 2, 3, 1) is None or first_uncovered(ham3[:-1], 3, 4, 1) is None:
        return fail("a perfect code with one codeword removed must leave a word uncovered")
    if first_uncovered(ham3, 3, 4, 0) is None or first_uncovered([(0, 0, 0)], 2, 3, 3) is not None:
        return fail("covering radius 0 and full radius are handled wrongly")
    missing = first_uncovered(rep3[:1], 2, 3, 1)
    if missing is None or sum(x != y for x, y in zip(missing, rep3[0])) <= 1:
        return fail("the reported uncovered word must be far from every codeword")

    example, err = _load(EXAMPLE_PATH)
    if err:
        return fail(err)
    ok, errs, val = verify_candidate(example)
    if not ok or val != EXAMPLE_VALUE:
        return fail(f"example witness: ok={ok}, val={val}, errs={errs}")
    if beats_baseline(val) or canonical_sha256(example) == BASELINE_SHA256:
        return fail("the example witness must be larger than the baseline and must not be the baseline")

    def clone() -> Any:
        return json.loads(json.dumps(example))

    negatives: dict[str, Any] = {}
    doc = clone()
    doc["codewords"].pop()
    negatives["one codeword removed"] = doc

    doc = clone()
    doc["codewords"][0] = list(doc["codewords"][1])
    negatives["duplicate codeword"] = doc

    doc = clone()
    doc["codewords"][0][0] = Q
    negatives["symbol out of range"] = doc

    doc = clone()
    doc["codewords"][0] = doc["codewords"][0][:-1]
    negatives["short codeword"] = doc

    doc = clone()
    doc["codewords"][0][0] = True
    negatives["bool as symbol"] = doc

    doc = clone()
    doc["codewords"][0] = "000000"
    negatives["string as codeword"] = doc

    doc = clone()
    doc["radius"] = 5
    negatives["wrong radius parameter"] = doc

    doc = clone()
    doc["q"] = 9
    negatives["wrong alphabet parameter"] = doc

    negatives["single codeword"] = {"q": Q, "n": N, "radius": RADIUS, "codewords": [[0] * N]}
    negatives["eight constant words"] = {"q": Q, "n": N, "radius": RADIUS, "codewords": [[a] * N for a in range(Q)]}
    negatives["empty code"] = {"q": Q, "n": N, "radius": RADIUS, "codewords": []}
    negatives["wrong root type"] = [example]

    for name, bad in negatives.items():
        if verify_candidate(bad)[0]:
            return fail(f"negative control '{name}' was accepted")

    print(
        f"OK: example code with {val} codewords verified (baseline {BASELINE} is pinned by SHA-256 only), "
        f"small perfect codes checked, {len(negatives)} rejection controls rejected."
    )
    return 0


def _load(path: Path) -> tuple[Any, str]:
    try:
        if not path.is_file():
            return None, f"{path} is not a regular file"
        if path.stat().st_size > MAX_BYTES:
            return None, f"{path} exceeds {MAX_BYTES} bytes"
        return json.loads(path.read_text(encoding="utf-8")), ""
    except (OSError, ValueError, RecursionError) as exc:
        return None, f"cannot read {path}: {exc}"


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
    if args.check_baseline and (val != BASELINE or canonical_sha256(doc) != BASELINE_SHA256):
        print("ERROR: valid witness, but it is not the published baseline pinned by SHA-256", file=sys.stderr)
        return 1
    if args.require_improvement and not beats_baseline(val):
        print(f"ERROR: valid witness (value {val}) does not beat the paper baseline {BASELINE}", file=sys.stderr)
        return 1
    print(json.dumps({"verified": True, "metric_value": val}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
