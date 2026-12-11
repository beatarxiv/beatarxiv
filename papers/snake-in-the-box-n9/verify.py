#!/usr/bin/env python3
"""Exact verifier for snake-in-the-box in dimension 9 (longest induced path in the 9-cube).

The corners of the 9-dimensional cube are the integers 0..511 read as 9-bit strings; two
corners are adjacent when they differ in exactly one bit. A snake is a path along cube edges
that is induced (chordless): its corners are distinct, and two corners of the path are
adjacent in the cube only when they are consecutive on the path. A witness lists the bit
flipped at each step, starting from corner 0. metric_value is the number of steps (edges),
so larger is better. Published baseline: 191 (arXiv:2607.15270, Table 1). The pinned baseline
witness is the length-191 snake printed in Appendix E of arXiv:2607.15270v3 (CC BY 4.0); the
first row of the authors' unlicensed record_snakes.csv stays pinned by SHA-256 only, as
provenance. See README.md.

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

DIMENSION = 9
BASELINE = 191
MAX_STEPS = (1 << DIMENSION) - 1  # a path through distinct corners has at most 2^9 - 1 edges
MAX_BYTES = 100_000
PROBLEM_DIR = Path(__file__).resolve().parent
BASELINE_RECORD = PROBLEM_DIR / "data" / "baseline.json"
BASELINE_PATH = PROBLEM_DIR / "data" / "orland_appendix_e_length191.json"
BASELINE_SHA256 = "30ea4fd67369202e920b6b2c9f531ffcc189b145e86560e073668e08f7ba050a"
# First data row of record_snakes.csv at upstream commit 46c7653 (no licence, not copied here).
CSV_ROW1_SHA256 = "f95ba0e2840b1d815a2569ee496e21682f07b9dd51f7db504e3d0adf35d6666f"
PUBLISHED_SHA256 = {
    BASELINE_SHA256: "arXiv:2607.15270v3 Appendix E",
    CSV_ROW1_SHA256: "record_snakes.csv first data row",
}
EXAMPLE_PATH = PROBLEM_DIR / "data" / "example_length114.json"
EXAMPLE_VALUE = 114
# Longest snakes in dimensions 1..4 (OEIS A099155), re-derived by exhaustive search in the self-test.
SMALL_MAXIMA = {1: 1, 2: 2, 3: 4, 4: 7}


def _is_strict_int(x: Any) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def _no_dup_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k, v in pairs:
        if k in out:
            raise ValueError(f"duplicate JSON key {k!r}")
        out[k] = v
    return out


def _no_nonfinite(token: str) -> Any:
    raise ValueError(f"non-finite JSON constant {token!r} is not allowed")


def check_snake(n: int, steps: list[int]) -> str:
    """Return "" when `steps` (bit positions in 0..n-1, flipped in turn from corner 0) trace a
    snake in the n-cube, else the reason. The caller has already checked the entry types."""
    corner = 0
    position = {0: 0}
    corners = [0]
    for i, bit in enumerate(steps):
        if not 0 <= bit < n:
            return f"step {i} flips bit {bit}, outside 0..{n - 1}"
        corner ^= 1 << bit
        if corner in position:
            return f"corner {corner} is visited twice (after steps {position[corner]} and {i + 1})"
        position[corner] = i + 1
        corners.append(corner)
    for i, c in enumerate(corners):
        for bit in range(n):
            j = position.get(c ^ (1 << bit))
            if j is not None and j != i - 1 and j != i + 1:
                return f"corners {i} and {j} of the path are adjacent in the cube but not consecutive (a chord)"
    return ""


def _parse(doc: Any) -> tuple[str, list[int]]:
    if not isinstance(doc, dict):
        return "root must be a JSON object", []
    if not _is_strict_int(doc.get("n")) or doc["n"] != DIMENSION:
        return f"n must be the exact integer {DIMENSION}", []
    steps = doc.get("transitions")
    if not isinstance(steps, list) or not steps:
        return "transitions must be a non-empty list of bit positions", []
    if len(steps) > MAX_STEPS:
        return f"at most {MAX_STEPS} transitions: a path cannot visit more than {MAX_STEPS + 1} corners", []
    for t in steps:
        if not _is_strict_int(t) or not 0 <= t < DIMENSION:
            return f"every transition must be an exact integer in 0..{DIMENSION - 1}", []
    return "", steps


def verify_candidate(doc: Any) -> tuple[bool, list[str], int]:
    """Check a snake in the 9-cube. Returns (ok, errors, number of edges)."""
    err, steps = _parse(doc)
    if err:
        return False, [err], 0
    err = check_snake(DIMENSION, steps)
    if err:
        return False, [err], 0
    return True, [], len(steps)


def canonical_sha256(doc: Any) -> str:
    """SHA-256 of a valid witness: the transitions in decimal, joined by single spaces, then a newline."""
    _, steps = _parse(doc)
    return hashlib.sha256((" ".join(str(t) for t in steps) + "\n").encode("ascii")).hexdigest()


def beats_baseline(value: int) -> bool:
    return value > BASELINE


def _longest_snake(n: int) -> int:
    """Exhaustive search for the longest snake in the n-cube, using check_snake as the only test."""
    best = 0
    stack: list[list[int]] = [[0]]  # by symmetry the first step may flip bit 0
    while stack:
        steps = stack.pop()
        if len(steps) > best:
            best = len(steps)
        for bit in range(n):
            longer = steps + [bit]
            if not check_snake(n, longer):
                stack.append(longer)
    return best


def self_test() -> int:
    def fail(msg: str) -> int:
        print(f"SELF-TEST FAILED: {msg}", file=sys.stderr)
        return 1

    err = _check_record()
    if err:
        return fail(err)

    baseline, err = _load(BASELINE_PATH)
    if err:
        return fail(err)
    ok, errs, val = verify_candidate(baseline)
    if not ok or val != BASELINE:
        return fail(f"baseline witness: ok={ok}, val={val}, errs={errs}")
    if canonical_sha256(baseline) != BASELINE_SHA256:
        return fail("baseline witness does not match BASELINE_SHA256")
    if beats_baseline(val):
        return fail("the baseline must not beat itself")
    # The published snake cannot be extended at its end: every one of the nine next steps
    # either revisits the previous corner or touches an earlier corner.
    last = baseline["transitions"][-1]
    for bit in range(DIMENSION):
        why = check_snake(DIMENSION, baseline["transitions"] + [bit])
        if not why or ("visited twice" if bit == last else "chord") not in why:
            return fail(f"extending the baseline by bit {bit}: expected a rejection, got {why!r}")

    # The checker alone must reproduce the known optima in small cubes: a checker that is too
    # lax finds a longer "snake", one that is too strict finds a shorter one.
    for n, want in SMALL_MAXIMA.items():
        got = _longest_snake(n)
        if got != want:
            return fail(f"longest snake in dimension {n}: search with check_snake gives {got}, known value {want}")

    example, err = _load(EXAMPLE_PATH)
    if err:
        return fail(err)
    ok, errs, val = verify_candidate(example)
    if not ok or val != EXAMPLE_VALUE:
        return fail(f"example witness: ok={ok}, val={val}, errs={errs}")
    if beats_baseline(val) or canonical_sha256(example) in PUBLISHED_SHA256:
        return fail("the example witness must be shorter than the baseline and must not be the baseline")

    def clone() -> Any:
        return json.loads(json.dumps(example))

    steps = example["transitions"]
    negatives: dict[str, Any] = {}

    doc = clone()
    doc["transitions"].append(steps[-1])
    negatives["last step undone (corner visited twice)"] = doc

    # One more step that lands next to an earlier corner without revisiting any corner.
    chord_step = -1
    for bit in range(DIMENSION):
        if "chord" in check_snake(DIMENSION, steps + [bit]):
            chord_step = bit
            break
    if chord_step < 0:
        return fail("could not build the chord control from the example")
    doc = clone()
    doc["transitions"].append(chord_step)
    negatives["one more step that touches an earlier corner (chord)"] = doc

    negatives["three sides of a square (chord)"] = {"n": 9, "transitions": [0, 1, 0]}
    negatives["closed square (returns to the start)"] = {"n": 9, "transitions": [0, 1, 0, 1]}
    negatives["same bit twice"] = {"n": 9, "transitions": [3, 3]}

    doc = clone()
    doc["transitions"] = steps[:10] + steps[11:]
    negatives["one step deleted from the middle"] = doc

    doc = clone()
    doc["n"] = 8
    negatives["dimension understated"] = doc

    doc = clone()
    doc["n"] = 10
    negatives["dimension overstated"] = doc

    doc = clone()
    doc["transitions"][5] = 9
    negatives["bit position out of range"] = doc

    doc = clone()
    doc["transitions"][5] = -1
    negatives["negative bit position"] = doc

    doc = clone()
    doc["transitions"][0] = bool(doc["transitions"][0])
    negatives["bool as bit position"] = doc

    doc = clone()
    doc["transitions"][5] = float(doc["transitions"][5])
    negatives["float as bit position"] = doc

    doc = clone()
    doc["transitions"][5] = str(doc["transitions"][5])
    negatives["string as bit position"] = doc

    doc = clone()
    doc["transitions"] = " ".join(str(t) for t in steps)
    negatives["transitions as one string"] = doc

    negatives["no transitions"] = {"n": 9, "transitions": []}
    negatives["more transitions than the cube has corners"] = {"n": 9, "transitions": [0, 1] * 256}
    negatives["wrong root type"] = [example]

    for name, bad in negatives.items():
        if verify_candidate(bad)[0]:
            return fail(f"negative control '{name}' was accepted")

    print(
        f"OK: baseline snake of length {BASELINE} (Appendix E) and example snake of length {val} verified, "
        f"all {DIMENSION} extensions of the baseline rejected, optima in dimensions 1..4 reproduced, "
        f"{len(negatives)} rejection controls rejected."
    )
    return 0


def _load(path: Path) -> tuple[Any, str]:
    try:
        if not path.is_file():
            return None, f"{path} is not a regular file"
        if path.stat().st_size > MAX_BYTES:
            return None, f"{path} exceeds {MAX_BYTES} bytes"
        doc = json.loads(
            path.read_text(encoding="utf-8"),
            object_pairs_hook=_no_dup_pairs,
            parse_constant=_no_nonfinite,
        )
        return doc, ""
    except (OSError, ValueError, UnicodeDecodeError, RecursionError) as exc:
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
    if record.get("witness") != "data/" + BASELINE_PATH.name:
        return "data/baseline.json does not name the baseline witness file"
    provenance = record.get("provenance")
    if not isinstance(provenance, dict) or provenance.get("csv_row1_sha256") != CSV_ROW1_SHA256:
        return "data/baseline.json disagrees with CSV_ROW1_SHA256"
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
        help="Also require the witness to be a published length-191 snake pinned by SHA-256: the Appendix E "
        "snake in data/, or the first data row of the authors' record_snakes.csv (see README.md).",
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
    if args.check_baseline and (val != BASELINE or canonical_sha256(doc) not in PUBLISHED_SHA256):
        print("ERROR: valid witness, but it is not a published baseline pinned by SHA-256", file=sys.stderr)
        return 1
    if args.require_improvement and not beats_baseline(val):
        print(f"ERROR: valid witness (length {val}) does not beat the paper baseline {BASELINE}", file=sys.stderr)
        return 1
    print(json.dumps({"verified": True, "metric_value": val}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
