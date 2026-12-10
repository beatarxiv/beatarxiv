"""Exact verifier: interval difference basis at 360 marks."""
import argparse
import json
import sys
from pathlib import Path

MAX_BYTES = 262_144
BASELINE = 49109
MAXIMIZE = True

K = 360
PAIR_BOUND = K*(K-1)//2
# Gaps larger than PAIR_BOUND+1 can be compressed to that value without
# changing any covered difference <= PAIR_BOUND.
MAX_MARK = (K-1)*(PAIR_BOUND+1)

def score(doc):
    marks = doc.get("marks")
    if set(doc) != {"marks"} or type(marks) is not list or len(marks) != K:
        raise ValueError("expected exactly 360 marks")
    if any(type(v) is not int or not 0 <= v <= MAX_MARK for v in marks):
        raise ValueError("expected exact nonnegative normalized marks within the coordinate cap")
    a = sorted(marks)
    if a[0] != 0 or len(set(a)) != K:
        raise ValueError("marks must be distinct and include zero")
    coverage = bytearray(PAIR_BOUND+1)
    for i,x in enumerate(a):
        for y in a[:i]:
            delta = x-y
            if delta <= PAIR_BOUND:
                coverage[delta] = 1
    pos = coverage.find(b"\x00",1)
    return pos-1 if pos != -1 else PAIR_BOUND

def controls(doc):
    a = doc["marks"]
    return [{"marks":a[1:]},{"marks":[a[1],*a[1:]]},{"marks":[False,*a[1:]]}]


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
