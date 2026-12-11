"""Exact verifier: deep holes in an 100-cell polyomino."""
import argparse
import json
import sys
from pathlib import Path

MAX_BYTES = 262_144
BASELINE = 25
MAXIMIZE = True

AREA = 100

EDGE = ((1,0),(-1,0),(0,1),(0,-1))
DIAG = ((1,1),(1,-1),(-1,1),(-1,-1))

def flood(seed, available):
    component = {seed}
    agenda = [seed]
    while agenda:
        x,y = agenda.pop()
        for dx,dy in EDGE:
            p = (x+dx,y+dy)
            if p in available and p not in component:
                component.add(p)
                agenda.append(p)
    return component

def score(doc):
    cells = doc.get("cells")
    if set(doc) != {"cells"} or type(cells) is not list or len(cells) != AREA:
        raise ValueError(f"expected exactly {AREA} cells")
    if any(type(c) is not list or len(c) != 2 or any(
            type(v) is not int or not 0 <= v < AREA for v in c) for c in cells):
        raise ValueError("invalid cell; expected coordinates 0 through area minus one")
    solid = set(map(tuple, cells))
    if len(solid) != AREA or len(flood(min(solid),solid)) != AREA:
        raise ValueError("cells must be distinct and edge connected")
    xs,ys = zip(*solid)
    outside = (min(xs)-1,min(ys)-1)
    void = {(x,y) for x in range(outside[0],max(xs)+2)
                  for y in range(outside[1],max(ys)+2) if (x,y) not in solid}
    complement = set(void)
    complement.difference_update(flood(outside, complement))
    deep = 0
    while complement:
        hole = flood(next(iter(complement)), complement)
        complement.difference_update(hole)
        if not any((x+dx,y+dy) in void and (x+dx,y+dy) not in hole
                   for x,y in hole for dx,dy in DIAG):
            deep += 1
    return deep

def controls(doc):
    c=doc["cells"]
    return [{"cells":[c[1],*c[1:]]},
            {"cells":[[i,i] for i in range(AREA)]},
            {"cells":[[False,0],*c[1:]]}]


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
