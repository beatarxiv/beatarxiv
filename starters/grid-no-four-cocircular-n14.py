#!/usr/bin/env python3
"""Starter search for grid-no-four-cocircular-n14 (record 27 points, target 28).

THE IDEA. Any three points lie on exactly one circle or line, and no fourth chosen point may be on
it. For every grid point, count how many circles and lines through three chosen points pass
through it. A point with count 0 can be added for free. When there is none, add a point with the
smallest count anyway, then throw out the worst offenders until no rule is broken. A short tabu
list keeps removed points out for a few moves.

RUN IT (plain Python 3.10+, nothing to install):
    python3 starters/grid-no-four-cocircular-n14.py ../points.json
    python3 scripts/check_witness.py grid-no-four-cocircular-n14 ../points.json
It writes every better set it finds and stops at 27. Add --target 28 to go on.

WHAT IT REACHED: 27 points after 64, 84 and 252 seconds with 8 processes, in three runs
(2 January 2027). Each process reports after about half a minute.

WHAT IT HAS NOT DONE. It never found 28, and we have not run it for long. It proves nothing about 28.
The known limit is 33.

WHERE A BETTER IDEA MIGHT COME IN. Keep a symmetry: choose points in pairs (half turn) or fours
(quarter turn). Or keep the number of points at 28 and lower the number of broken rules instead.
Or find the circles that block the most points in good sets, and avoid them.
"""
import argparse
import itertools
import json
import multiprocessing
import random
import time

N = 14
RECORD = 27
MOVES = 10_000           # moves before a fresh start
POINTS = [(x, y) for y in range(N) for x in range(N)]


def others_on_circle(triple, known={}):
    """The other grid points on the circle or line through three points. Remembers its answers."""
    if triple not in known:
        # A circle or line is a plane through the points (x, y, x*x + y*y).
        (ax, ay, az), (bx, by, bz), (cx, cy, cz) = ((x, y, x * x + y * y) for x, y in (POINTS[p] for p in triple))
        ux, uy, uz, vx, vy, vz = bx - ax, by - ay, bz - az, cx - ax, cy - ay, cz - az
        a, b, c = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        d = a * ax + b * ay + c * az
        known[triple] = [p for p, (x, y) in enumerate(POINTS)
                         if a * x + b * y + c * (x * x + y * y) == d and p not in triple]
    return known[triple]


def search(seed):
    """One run from an empty grid. Returns the largest valid set it saw."""
    rng = random.Random(seed)
    chosen, best = [], []
    blocked = [0] * len(POINTS)     # circles and lines through three chosen points
    tabu = [0] * len(POINTS)        # the move number until which a point must stay out

    def count(point, change):
        for p, q in itertools.combinations(chosen, 2):
            for other in others_on_circle(tuple(sorted((point, p, q)))):
                blocked[other] += change

    for move in range(MOVES):
        free = [p for p in range(len(POINTS)) if tabu[p] <= move and p not in chosen]
        new = min(free, key=lambda p: (blocked[p], rng.random()))
        count(new, +1)
        chosen.append(new)
        while True:
            worst = max((p for p in chosen if p != new), key=lambda p: (blocked[p], rng.random()), default=new)
            if not blocked[worst]:
                break
            chosen.remove(worst)
            count(worst, -1)
            tabu[worst] = move + rng.randint(4, 11)
        if len(chosen) > len(best):
            best = list(chosen)
    return best


def main():
    parser = argparse.ArgumentParser(description="Starter search. The comment at the top explains it.")
    parser.add_argument("out", help="where to write the best witness, outside the repository")
    parser.add_argument("--target", type=int, default=RECORD, help="stop at this many points (default: the record)")
    parser.add_argument("--processes", type=int, default=8)
    parser.add_argument("--seed", type=int, default=0, help="number of the first run")
    args = parser.parse_args()
    start, best = time.time(), 0
    with multiprocessing.Pool(args.processes) as pool:
        for points in pool.imap_unordered(search, itertools.count(args.seed)):
            if len(points) > best:
                best = len(points)
                with open(args.out, "w", encoding="utf-8") as file:
                    json.dump({"points": [POINTS[p] for p in sorted(points)]}, file)
                print(f"{time.time() - start:7.1f} s  {best} points", flush=True)
            if best >= args.target:
                break
    print(f"Wrote {args.out}")


if __name__ == "__main__":
    main()
