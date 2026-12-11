"""Exact verifier: ordinary queen domination on 75 by 75."""
import argparse
import json
import sys
from pathlib import Path

MAX_BYTES = 262_144
BASELINE = 39
MAXIMIZE = False

def coordinates(doc, key, side, cap):
    points = doc.get(key)
    if set(doc) != {key} or type(points) is not list or not 1 <= len(points) <= cap:
        raise ValueError("invalid coordinate list")
    if any(type(p) is not list or len(p) != 2 or any(
            type(v) is not int or not 0 <= v < side for v in p) for p in points):
        raise ValueError("coordinates must be exact board integers")
    result = sorted(map(tuple, points))
    if len(set(result)) != len(result):
        raise ValueError("duplicate coordinate")
    return result

def score(doc):
    q = coordinates(doc, "queens", 75, 75*75)
    xs = {x for x, _ in q}
    ys = {y for _, y in q}
    sums = {x+y for x, y in q}
    differences = {x-y for x, y in q}
    for x in range(75):
        for y in range(75):
            if x not in xs and y not in ys and x+y not in sums and x-y not in differences:
                raise ValueError("uncovered square")
    return len(q)

def controls(doc):
    q = doc["queens"]
    return [{"queens":q[:-1]}, {"queens":[*q,q[0]]}, {"queens":[[True,0],*q[1:]]}]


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
