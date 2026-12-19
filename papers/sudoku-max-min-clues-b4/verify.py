"""Exact verifier: worst-case minimum clues for 16 by 16 Sudoku."""
import argparse
import json
import sys
from pathlib import Path

MAX_BYTES = 262_144
BASELINE = 80
MAXIMIZE = True

from functools import lru_cache

SIDE = 16
CELLS = SIDE*SIDE
SYMBOLS = set(range(SIDE))
ROWS = [tuple(range(y*SIDE,(y+1)*SIDE)) for y in range(SIDE)]
COLS = [tuple(range(x,CELLS,SIDE)) for x in range(SIDE)]
BOXES = [tuple((y+dy)*SIDE+x+dx for dy in range(4) for dx in range(4))
         for y in range(0,SIDE,4) for x in range(0,SIDE,4)]
UNITS = ROWS+COLS+BOXES
MAX_TRADES = 1024
MAX_STEPS = 200_000


def complete_grid(grid):
    return (type(grid) is list and len(grid) == CELLS
            and all(type(x) is int and 0 <= x < SIDE for x in grid)
            and all({grid[i] for i in unit} == SYMBOLS for unit in UNITS))


def validate_trade(grid, changes):
    if type(changes) is not list or not 1 <= len(changes) <= CELLS:
        raise ValueError("a trade is a list of one or more cell changes")
    alt = grid[:]
    touched = set()
    for move in changes:
        if type(move) is not list or len(move) != 2:
            raise ValueError("change shape is [cell, new symbol]")
        i,v = move
        if (type(i) is not int or type(v) is not int or not 0 <= i < CELLS
                or not 0 <= v < SIDE or i in touched or grid[i] == v):
            raise ValueError("duplicate or invalid cell change")
        alt[i] = v
        touched.add(i)
    if not complete_grid(alt):
        raise ValueError("trade does not produce a distinct completed Sudoku")
    return frozenset(touched)


def is_hittable(supports, budget, allowance):
    ordered = sorted(set(supports), key=lambda s:(len(s),tuple(sorted(s))))
    incident = [0]*CELLS
    for j, support in enumerate(ordered):
        for c in support:
            incident[c] |= 1 << j

    @lru_cache(maxsize=16_384)
    def hits(remaining,k):
        allowance[0] -= 1
        if allowance[0] < 0:
            raise ValueError("hitting-set verification budget exhausted")
        if not remaining:
            return True
        if k == 0:
            return False
        # A hitting set must choose some cell in this currently unhit trade.
        j = (remaining & -remaining).bit_length()-1
        return any(hits(remaining & ~incident[c], k-1) for c in sorted(ordered[j]))

    return hits((1 << len(ordered))-1,budget)


def score(doc):
    grid,components = doc.get("grid"),doc.get("components")
    if set(doc) != {"grid","components"} or not complete_grid(grid):
        raise ValueError("expected a completed 16 by 16 Sudoku grid")
    if type(components) is not list or not 1 <= len(components) <= 64:
        raise ValueError("expected one or more disjoint trade components")
    groups = []
    seen = set()
    total = count = 0
    for group in components:
        if type(group) is not dict or set(group) != {"trades","lower"}:
            raise ValueError("component must contain trades and a claimed lower bound")
        trades, lower = group["trades"], group["lower"]
        if (type(trades) is not list or not trades or type(lower) is not int
                or not 1 <= lower <= min(225,len(trades))):
            raise ValueError("component has invalid trades or lower bound")
        count += len(trades)
        total += lower
        if count > MAX_TRADES or total > 225:
            raise ValueError("aggregate trade or score budget exceeded")
        supports = [validate_trade(grid, trade) for trade in trades]
        used = set().union(*supports)
        if seen & used or lower > len(used):
            raise ValueError("overlapping components or impossible component claim")
        seen.update(used)
        groups.append((supports,lower))
    allowance = [MAX_STEPS]
    for trials, lower in groups:
        if is_hittable(trials,lower-1,allowance):
            raise ValueError("some smaller clue set hits all trades of a component")
    return total


def controls(doc):
    g = doc["grid"]
    c = doc["components"][0]
    t = c["trades"][0]
    return [{"grid":g,"components":[c,c]},
            {"grid":g,"components":[{"lower":1,"trades":[t[:1]]}]},
            {"grid":g,"components":[{**c,"lower":c["lower"]+1}]},
            {"grid":[False,*g[1:]],"components":[c]}]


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
