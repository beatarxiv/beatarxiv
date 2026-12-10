#!/usr/bin/env python3
"""Exact verifier for permutation codes of length 7 under the Kendall tau metric with minimum distance 11.

P(n, d) is the largest number of permutations of n symbols such that any two are at Kendall
tau distance at least d. The Kendall tau distance of two permutations is the number of pairs
of symbols that appear in opposite order in the two (equivalently, the least number of
adjacent transpositions turning one into the other). A witness lists permutations of
0, ..., 6; it is accepted when they are distinct and every pair is at distance at least 11.
metric_value is the number of permutations, so larger is better. Pinned baseline: 8
permutations (the lower bound 8 <= P(7, 11) quoted in Theorem IV.6 of arXiv:2406.06029).

Zero third-party dependencies, integer arithmetic only. Never relies on `assert`, so the
rejection controls stay active under `python -O`.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

N = 7
D = 11
BASELINE = 8
MAX_PERMS = 64  # far above the published upper bound 10, so the cap never binds on a valid code
MAX_BYTES = 1_000_000
BASELINE_PATH = Path(__file__).resolve().parent / "data" / "kendall_n7_d11_m8.json"


def _is_strict_int(x: Any) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def kendall_tau(p: tuple[int, ...], q: tuple[int, ...]) -> int:
    """Number of pairs of symbols whose relative order differs between p and q."""
    n = len(p)
    pos_p = [0] * n
    pos_q = [0] * n
    for i in range(n):
        pos_p[p[i]] = i
        pos_q[q[i]] = i
    count = 0
    for a in range(n):
        for b in range(a + 1, n):
            if (pos_p[a] < pos_p[b]) != (pos_q[a] < pos_q[b]):
                count += 1
    return count


def verify_candidate(doc: Any) -> tuple[bool, list[str], int]:
    """Check a permutation code with minimum Kendall tau distance 11. Returns (ok, errors, size)."""
    if not isinstance(doc, dict):
        return False, ["root must be a JSON object"], 0
    for key, want in (("n", N), ("d", D)):
        if not _is_strict_int(doc.get(key)) or doc[key] != want:
            return False, [f"{key} must be the exact integer {want}"], 0
    raw = doc.get("permutations")
    if not isinstance(raw, list) or not raw:
        return False, ["permutations must be a non-empty list"], 0
    if len(raw) > MAX_PERMS:
        return False, [f"at most {MAX_PERMS} permutations are accepted (above the known upper bound)"], 0
    perms: list[tuple[int, ...]] = []
    for p in raw:
        if not isinstance(p, list) or len(p) != N:
            return False, [f"every permutation must be a list of {N} symbols"], 0
        if any(not _is_strict_int(s) for s in p) or sorted(p) != list(range(N)):
            return False, [f"every permutation must use each of 0..{N - 1} exactly once"], 0
        perms.append(tuple(p))
    if len(set(perms)) != len(perms):
        return False, ["permutations must be distinct"], 0
    for i in range(len(perms)):
        for j in range(i):
            dist = kendall_tau(perms[i], perms[j])
            if dist < D:
                return False, [f"permutations {j} and {i} are at Kendall tau distance {dist} < {D}"], 0
    return True, [], len(perms)


def beats_baseline(value: int) -> bool:
    return value > BASELINE


def self_test() -> int:
    def fail(msg: str) -> int:
        print(f"SELF-TEST FAILED: {msg}", file=sys.stderr)
        return 1

    baseline, err = _load(BASELINE_PATH)
    if err:
        return fail(err)
    ok, errs, val = verify_candidate(baseline)
    if not ok or val != BASELINE:
        return fail(f"baseline: ok={ok}, val={val}, errs={errs}")
    if beats_baseline(val):
        return fail("baseline counted as an improvement")

    # Exact checks of the distance routine.
    ident = tuple(range(N))
    rev = tuple(reversed(range(N)))
    if kendall_tau(ident, ident) != 0 or kendall_tau(ident, rev) != N * (N - 1) // 2:
        return fail("identity and reversal must be at distances 0 and 21")
    if kendall_tau(ident, (1, 0, 2, 3, 4, 5, 6)) != 1 or kendall_tau(ident, (6, 1, 2, 3, 4, 5, 0)) != 11:
        return fail("an adjacent swap is at distance 1 and the end swap at distance 11")
    if kendall_tau((2, 0, 1), (1, 2, 0)) != 2 or kendall_tau((1, 2, 0), (2, 0, 1)) != 2:
        return fail("small case (2,0,1) vs (1,2,0) must be at distance 2 in both orders")

    def clone() -> Any:
        return json.loads(json.dumps(baseline))

    perms = baseline["permutations"]
    negatives: dict[str, Any] = {}

    doc = clone()
    doc["permutations"].append(list(perms[0]))
    negatives["duplicate permutation"] = doc

    doc = clone()
    p = list(perms[0])
    p[0], p[1] = p[1], p[0]
    doc["permutations"].append(p)
    negatives["ninth permutation one swap from the first"] = doc

    doc = clone()
    doc["permutations"].append(list(range(N)))
    negatives["identity appended"] = doc

    doc = clone()
    doc["permutations"].append(list(reversed(range(N))))
    negatives["reversal appended"] = doc

    doc = clone()
    doc["permutations"][0][0] = doc["permutations"][0][1]
    negatives["repeated symbol"] = doc

    doc = clone()
    doc["permutations"][0] = doc["permutations"][0][:-1]
    negatives["short permutation"] = doc

    doc = clone()
    doc["permutations"][0] = [s + 1 for s in doc["permutations"][0]]
    negatives["symbols 1..7"] = doc

    doc = clone()
    doc["permutations"][0] = [float(s) for s in doc["permutations"][0]]
    negatives["floats as symbols"] = doc

    doc = clone()
    doc["permutations"][0] = [bool(s) if s < 2 else s for s in doc["permutations"][0]]
    negatives["bools as symbols"] = doc

    doc = clone()
    doc["d"] = 10
    negatives["wrong distance parameter"] = doc

    doc = clone()
    doc["n"] = 8
    negatives["wrong length parameter"] = doc

    negatives["empty code"] = {"n": N, "d": D, "permutations": []}
    negatives["wrong root type"] = [baseline]

    for name, bad in negatives.items():
        if verify_candidate(bad)[0]:
            return fail(f"negative control '{name}' was accepted")

    print(f"OK: baseline with {val} permutations verified, {len(negatives)} rejection controls rejected.")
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
    if args.require_improvement and not beats_baseline(val):
        print(f"ERROR: valid witness (value {val}) does not beat the paper baseline {BASELINE}", file=sys.stderr)
        return 1
    print(json.dumps({"verified": True, "metric_value": val}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
