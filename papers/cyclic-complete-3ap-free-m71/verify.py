#!/usr/bin/env python3
BASELINE = 10
import argparse
import json
import sys
from pathlib import Path

MAX_BYTES = 200_000
BASELINE_PATH = Path(__file__).resolve().parent / "data" / "baseline.json"

def load(path):
    with path.open("rb") as f:
        data = f.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("file too large")
    return json.loads(data)

def check(doc):
    if not isinstance(doc, dict) or not isinstance(doc.get("points"), list):
        raise ValueError("expected an object with points")
    points = doc["points"]
    if not 1 <= len(points) <= 71 or any(type(x) is not int or not 0 <= x < 71 for x in points):
        raise ValueError("points must be between 0 and 70")
    s = set(points)
    if len(s) != len(points):
        raise ValueError("duplicate point")
    blocked = set()
    for a in range(71):
        for d in range(1, 36):
            terms = (a, (a + d) % 71, (a + 2*d) % 71)
            missing = [x for x in terms if x not in s]
            if not missing:
                raise ValueError("a three-term progression lies inside the set")
            if len(missing) == 1:
                blocked.add(missing[0])
    if len(blocked) != 71 - len(s):
        raise ValueError("the set is not inclusion-maximal")
    return len(s)

def negative_controls(doc):
    p = doc["points"]
    return [{"points": p + [p[0]]}, {"points": [False] + p[1:]}, {"points": [0, 1, 2]}, {"points": [0]}]

def main():
    p = argparse.ArgumentParser()
    p.add_argument("candidate", type=Path, nargs="?")
    p.add_argument("--self-test", action="store_true")
    p.add_argument("--require-improvement", action="store_true")
    args = p.parse_args()
    try:
        if args.self_test:
            doc = load(BASELINE_PATH)
            if check(doc) != BASELINE:
                raise ValueError("baseline score mismatch")
            for mutant in negative_controls(doc):
                try:
                    check(mutant)
                except ValueError:
                    continue
                raise ValueError("negative control passed")
            print("Self-test passed")
        else:
            if args.candidate is None:
                p.error("provide candidate or --self-test")
            score = check(load(args.candidate))
            if args.require_improvement and score >= BASELINE:
                raise ValueError("does not beat the pinned baseline")
            print(json.dumps({"verified": True, "metric_value": score}))
    except (OSError, ValueError, RecursionError) as ex:
        print(str(ex), file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
