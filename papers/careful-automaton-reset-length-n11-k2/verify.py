"""Exact verifier: careful reset length of an 11-state binary partial automaton."""
import argparse
import json
import sys
from pathlib import Path

MAX_BYTES = 262_144
BASELINE = 119
MAXIMIZE = True

from collections import deque

N = 11
FULL = (1 << N) - 1

def score(doc):
    if set(doc) != {"a","b"}:
        raise ValueError("expected exactly two letters a and b")
    transitions = []
    for key in ("a","b"):
        t = doc[key]
        if type(t) is not list or len(t) != N or any(
                v is not None and (type(v) is not int or not 0 <= v < N) for v in t):
            raise ValueError("letter entries must be null or state numbers 0 through 10")
        targets = [0 if v is None else 1 << v for v in t]
        allowed = sum(1 << i for i,v in enumerate(t) if v is not None)
        transitions.append((targets,allowed))
    depth = [-1]*(FULL+1)
    depth[FULL] = 0
    pending = deque([FULL])
    while pending:
        active = pending.popleft()
        if active.bit_count() == 1:
            return depth[active]
        for targets,allowed in transitions:
            if active & ~allowed:
                continue
            image = 0
            left = active
            while left:
                bit = left & -left
                image |= targets[bit.bit_length()-1]
                left ^= bit
            if depth[image] == -1:
                depth[image] = depth[active]+1
                pending.append(image)
    raise ValueError("no carefully synchronizing word")

def controls(doc):
    identity = list(range(N))
    return [{"a":identity,"b":identity},
            {"a":[0]+[None]*(N-1),"b":identity},
            {"a":[False,*doc["a"][1:]],"b":doc["b"]}]


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate JSON key")
        obj[key] = value
    return obj


def reject_constant(_):
    raise ValueError("non-finite JSON constant")


def read_witness(path):
    if not path.is_file() or path.stat().st_size > MAX_BYTES:
        raise ValueError("expected a regular JSON file within the byte cap")
    with path.open("rb") as source:
        data = source.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("file exceeds byte cap")
    obj = json.loads(data.decode("utf-8"), object_pairs_hook=unique_object,
                     parse_constant=reject_constant)
    if not isinstance(obj, dict):
        raise ValueError("expected a JSON object")
    return obj


def beats_baseline(value):
    return value > BASELINE if MAXIMIZE else value < BASELINE


def self_test():
    fixture = Path(__file__).resolve().parent / "data" / "baseline.json"
    witness = read_witness(fixture)
    value = score(witness)
    if value != BASELINE or beats_baseline(value):
        raise ValueError("baseline scored incorrectly")
    for candidate in controls(witness):
        try:
            score(candidate)
        except ValueError:
            continue
        raise ValueError("negative control accepted")
    print(f"OK: baseline {value}; negative controls rejected.")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", nargs="?", type=Path)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--require-improvement", action="store_true")
    args = parser.parse_args()
    try:
        if args.self_test:
            return self_test()
        if args.candidate is None:
            parser.error("supply a candidate JSON file or --self-test")
        value = score(read_witness(args.candidate))
        if args.require_improvement and not beats_baseline(value):
            raise ValueError(f"valid witness ({value}) does not improve the pinned baseline")
        print(json.dumps({"verified": True, "metric_value": value}))
        return 0
    except (OSError, ValueError, RecursionError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
