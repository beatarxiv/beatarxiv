#!/usr/bin/env python3
"""Exact verifier for low autocorrelation binary sequences (LABS) of length N = 92.

A candidate is a sequence s_1, ..., s_N with every s_i equal to +1 or -1.
Its aperiodic autocorrelations are

    C_k = s_1*s_(1+k) + s_2*s_(2+k) + ... + s_(N-k)*s_N      for k = 1, ..., N-1,

and its energy is E = C_1^2 + C_2^2 + ... + C_(N-1)^2. Lower is better.
(The merit factor N^2 / (2E) is the same score read the other way round.)

Zero third-party dependencies (Python 3.10+ standard library only). Every number
is a Python integer; there is no floating point anywhere. The verifier never
relies on `assert`, so every check stays active under `python -O`.

Usage:
    python3 -I -O verify.py --self-test
    python3 -I -O verify.py candidate.json
    python3 -I -O verify.py --require-improvement candidate.json
    python3 -I -O verify.py --check-baseline transcribed_paper_witness.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any

N = 92
PAPER_BASELINE = 490
# SHA-256 of each baseline sequence printed in the paper (ASCII "0"/"1" string, see README).
BASELINE_SHA256 = (
    "cde07a0c3d142b9e4a7c657e034f0d5f1f3022833e4c79aeb48c5399a9985402",
    "9cd8da2db0da84889fb0b4702a3ebc6c1113df566d233e63396c1d2c8c214275",
)
EXAMPLE_ENERGY = 1142

PROBLEM_DIR = Path(__file__).resolve().parent
BASELINE_RECORD = PROBLEM_DIR / "data" / "baseline.json"
EXAMPLE_PATH = PROBLEM_DIR / "data" / "example_n92.json"
PINS_PATH = PROBLEM_DIR / "data" / "pins.json"

MAX_BYTES = 4096
MAX_META_CHARS = 300
META_KEYS = ("source", "url", "notes")
ALLOWED_KEYS = frozenset(("sequence",) + META_KEYS)

# Proven minimum energies for small lengths (Packebusch and Mertens 2016, and earlier
# exhaustive searches). The self-test recomputes them by brute force to check `energy`.
KNOWN_OPTIMA = {2: 1, 3: 1, 4: 2, 5: 2, 6: 7, 7: 3, 8: 8, 9: 12, 10: 13, 11: 5, 12: 10, 13: 6}
BARKER_13 = "1111100110101"


def energy(bits: str) -> int:
    """Energy of a "0"/"1" string, reading "1" as +1 and "0" as -1."""
    s = [1 if ch == "1" else -1 for ch in bits]
    n = len(s)
    total = 0
    for k in range(1, n):
        c = 0
        for i in range(n - k):
            c += s[i] * s[i + k]
        total += c * c
    return total


def energy_by_bit_counting(bits: str) -> int:
    """Second, independent way to compute the energy (used only by the self-test)."""
    n = len(bits)
    x = int(bits, 2)
    total = 0
    for k in range(1, n):
        mask = (1 << (n - k)) - 1
        disagreements = bin((x ^ (x >> k)) & mask).count("1")
        c = (n - k) - 2 * disagreements
        total += c * c
    return total


def sequence_sha256(bits: str) -> str:
    return hashlib.sha256(bits.encode("ascii")).hexdigest()


def verify_candidate(doc: Any, require_improvement: bool = False) -> tuple[bool, list[str], int]:
    """Return (ok, errors, energy). `ok` is True only for a valid length-N sequence."""
    if type(doc) is not dict:
        return False, ["root must be a JSON object"], 0
    extra = sorted(str(key) for key in doc if key not in ALLOWED_KEYS)
    if extra:
        return False, [f"unexpected keys: {extra}"], 0
    for key in META_KEYS:
        if key in doc and (type(doc[key]) is not str or len(doc[key]) > MAX_META_CHARS):
            return False, [f"{key} must be a string of at most {MAX_META_CHARS} characters"], 0
    seq = doc.get("sequence")
    if type(seq) is not str:
        return False, ['"sequence" must be a string'], 0
    if len(seq) != N:
        return False, [f'"sequence" must have exactly {N} characters, got {len(seq)}'], 0
    for ch in seq:
        if ch != "0" and ch != "1":
            return False, ['"sequence" may only contain the ASCII characters "0" and "1"'], 0
    score = energy(seq)
    errors: list[str] = []
    if require_improvement and not score < PAPER_BASELINE:
        errors.append(f"energy {score} does not strictly beat the paper baseline {PAPER_BASELINE}")
    return not errors, errors, score


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"duplicate key {key!r}")
        out[key] = value
    return out


def _reject_constant(name: str) -> Any:
    raise ValueError(f"non-finite number {name} is not allowed")


def parse_json_bytes(raw: bytes) -> tuple[Any, str]:
    """Parse candidate bytes strictly. Returns (doc, error); error is "" on success."""
    if len(raw) > MAX_BYTES:
        return None, f"file is larger than {MAX_BYTES} bytes"
    try:
        text = raw.decode("utf-8", errors="strict")
        doc = json.loads(text, object_pairs_hook=_reject_duplicate_keys, parse_constant=_reject_constant)
    except (ValueError, RecursionError) as exc:
        return None, f"not valid JSON: {exc}"
    return doc, ""


def load_candidate(path: Path) -> tuple[Any, str]:
    if not path.is_file():
        return None, f"{path} is not a regular file"
    try:
        with open(path, "rb") as fh:
            raw = fh.read(MAX_BYTES + 1)
    except OSError as exc:
        return None, f"cannot read {path}: {exc}"
    return parse_json_bytes(raw)


def merit_factor(score: int) -> str:
    """Merit factor N^2 / (2E) as an exact reduced fraction "p/q"."""
    num, den = N * N, 2 * score
    if den == 0:
        return "undefined"
    g = math.gcd(num, den)
    return f"{num // g}/{den // g}"


def _fail(msg: str) -> int:
    print(f"SELFTEST FAILED: {msg}", file=sys.stderr)
    return 1


def _brute_force_minimum(n: int) -> int:
    best = -1
    for x in range(1 << (n - 1)):  # first symbol fixed: negating a sequence keeps its energy
        e = energy(format(x, f"0{n}b"))
        if best < 0 or e < best:
            best = e
    return best


def self_test() -> int:
    # 1. Pinned files are intact.
    try:
        pins = json.loads(PINS_PATH.read_text(encoding="utf-8"))["files"]
        for rel, expected in sorted(pins.items()):
            actual = hashlib.sha256((PROBLEM_DIR / rel).read_bytes()).hexdigest()
            if actual != expected:
                return _fail(f"SHA-256 mismatch for {rel}")
        record = json.loads(BASELINE_RECORD.read_text(encoding="utf-8"))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return _fail(f"cannot read pinned data: {exc}")
    if "data/baseline.json" not in pins or f"data/example_n{N}.json" not in pins:
        return _fail("pins.json must pin data/baseline.json and the example witness")

    # 2. The pinned baseline record agrees with the constants in this file.
    if record.get("n") != N or record.get("energy") != PAPER_BASELINE:
        return _fail("data/baseline.json disagrees with N or PAPER_BASELINE")
    if tuple(record.get("witness_sha256", ())) != BASELINE_SHA256:
        return _fail("data/baseline.json disagrees with BASELINE_SHA256")
    if PAPER_BASELINE % 4 != (N // 2) % 4:
        return _fail("baseline energy has the wrong residue mod 4 for this length")

    # 3. The energy function reproduces proven optimal energies and the Barker sequence.
    if energy(BARKER_13) != 6 or energy_by_bit_counting(BARKER_13) != 6:
        return _fail("Barker sequence of length 13 must have energy 6")
    for n, optimum in sorted(KNOWN_OPTIMA.items()):
        if _brute_force_minimum(n) != optimum:
            return _fail(f"brute-force minimum energy for length {n} is not {optimum}")

    # 4. The pinned example witness (made for this benchmark, not a record) verifies.
    doc, err = load_candidate(EXAMPLE_PATH)
    if err:
        return _fail(f"example witness: {err}")
    ok, errs, score = verify_candidate(doc)
    if not ok or score != EXAMPLE_ENERGY:
        return _fail(f"example witness must verify with energy {EXAMPLE_ENERGY}: {errs} {score}")
    seq = doc["sequence"]
    if energy_by_bit_counting(seq) != score:
        return _fail("the two energy implementations disagree on the example witness")
    if score % 4 != (N // 2) % 4:
        return _fail("example energy has the wrong residue mod 4")
    complement = "".join("1" if ch == "0" else "0" for ch in seq)
    alternated = "".join(ch if i % 2 == 0 else ("1" if ch == "0" else "0") for i, ch in enumerate(seq))
    for name, variant in (("reversal", seq[::-1]), ("complement", complement), ("alternation", alternated)):
        ok, _, e = verify_candidate({"sequence": variant})
        if not ok or e != score:
            return _fail(f"{name} must keep the energy unchanged")

    # 5. Negative controls: each of these must be rejected.
    if not EXAMPLE_ENERGY > PAPER_BASELINE:
        return _fail("example witness must be worse than the paper baseline")
    if verify_candidate(doc, require_improvement=True)[0]:
        return _fail("a non-improving sequence passed --require-improvement")
    if sequence_sha256(seq) in BASELINE_SHA256:
        return _fail("example witness must not be the paper witness")
    rejected: list[tuple[str, Any]] = [
        ("one symbol too short", {"sequence": seq[:-1]}),
        ("one symbol too long", {"sequence": seq + "1"}),
        ("empty sequence", {"sequence": ""}),
        ("character other than 0/1", {"sequence": "2" + seq[1:]}),
        ("plus/minus characters", {"sequence": "+" + seq[1:]}),
        ("full-width digit", {"sequence": "１" + seq[1:]}),
        ("whitespace padding", {"sequence": " " + seq[1:]}),
        ("list instead of string", {"sequence": [int(ch) for ch in seq]}),
        ("integer instead of string", {"sequence": int(seq, 2)}),
        ("missing sequence", {"source": "x"}),
        ("extra key", {"sequence": seq, "energy": 0}),
        ("claimed score key", {"sequence": seq, "metric_value": 1}),
        ("non-string metadata", {"sequence": seq, "notes": 5}),
        ("root is a list", [seq]),
        ("root is a string", seq),
        ("root is null", None),
    ]
    for name, bad in rejected:
        if verify_candidate(bad)[0]:
            return _fail(f"negative control accepted: {name}")
    raw_controls = [
        ("duplicate key", ('{"sequence": "' + seq + '", "sequence": "' + seq + '"}').encode()),
        ("NaN constant", b'{"sequence": NaN}'),
        ("truncated JSON", b'{"sequence": "0101'),
        ("invalid UTF-8", b'{"sequence": "\xff"}'),
        ("deep nesting", b"[" * 3000),
        ("oversized file", b'{"sequence": "' + b"0" * MAX_BYTES + b'"}'),
    ]
    for name, raw in raw_controls:
        bad_doc, err = parse_json_bytes(raw)
        if not err:
            return _fail(f"negative control parsed: {name}")
    print(
        f"OK: self-test passed (N={N}, paper baseline energy {PAPER_BASELINE} pinned by SHA-256 only, "
        f"example energy {EXAMPLE_ENERGY}, {len(rejected) + len(raw_controls) + 2} negative controls rejected)."
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=f"Exact LABS energy verifier for length {N}.")
    parser.add_argument("candidate", nargs="?", type=Path, help='JSON file {"sequence": "0101..."}')
    parser.add_argument("--self-test", action="store_true", help="run built-in positive and negative checks")
    parser.add_argument("--require-improvement", action="store_true",
                        help=f"also require energy < {PAPER_BASELINE} (the paper baseline)")
    parser.add_argument("--check-baseline", action="store_true",
                        help="require the candidate to be the paper's witness (SHA-256 match) with the baseline energy")
    args = parser.parse_args(argv)
    if args.self_test:
        return self_test()
    if args.candidate is None:
        parser.print_usage(sys.stderr)
        return 2
    doc, err = load_candidate(args.candidate)
    if err:
        print(f"ERROR: {err}", file=sys.stderr)
        return 1
    ok, errors, score = verify_candidate(doc, require_improvement=args.require_improvement)
    if ok and args.check_baseline:
        if sequence_sha256(doc["sequence"]) not in BASELINE_SHA256:
            ok, errors = False, ["sequence is not the pinned paper witness (SHA-256 mismatch)"]
        elif score != PAPER_BASELINE:
            ok, errors = False, [f"paper witness has energy {score}, expected {PAPER_BASELINE}"]
    if not ok:
        for e in errors:
            print(f"ERROR: {e}", file=sys.stderr)
        return 1
    print(json.dumps({
        "verified": True,
        "metric_value": score,
        "metric_name": "labs_energy",
        "n": N,
        "merit_factor": merit_factor(score),
        "paper_baseline": PAPER_BASELINE,
        "beats_paper_baseline": score < PAPER_BASELINE,
        "sequence_sha256": sequence_sha256(doc["sequence"]),
    }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
