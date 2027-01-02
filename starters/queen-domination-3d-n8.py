#!/usr/bin/env python3
"""Starter search for queen-domination-3d-n8 (record 16 queens, target 15).

THE IDEA. Fix the number of queens and try to leave no cell uncovered. Start with queens in
random cells. Pick a random uncovered cell, so some queen has to move to cover it. Try every queen
and every cell it could move to, and take the move that leaves the fewest cells uncovered, even
if that is worse than now. A short tabu list stops the search from undoing its last moves. After
3,000 moves, start again.

RUN IT (plain Python 3.10+, nothing to install):
    python3 starters/queen-domination-3d-n8.py ../cube.json
    python3 scripts/check_witness.py queen-domination-3d-n8 ../cube.json
It looks for 16 queens. Add --target 15 to try for a new record. It then runs until you stop it,
and prints the fewest uncovered cells so far.

WHAT IT REACHED: 16 queens in under 1 second with 8 processes, in each of five runs (2 January
2027).

WHAT IT HAS NOT DONE. We have not run it for 15, so we don't know how close it gets. It proves
nothing about 15 either way. At least 10 queens are needed, so there may be room.

WHERE A BETTER IDEA MIGHT COME IN. Use a symmetry of the cube: place queens in pairs or fours
that map to each other, which makes the search much smaller. 15 is odd, so some queens must then
stay fixed or come in threes. Or give cells that stay uncovered for long a higher weight.
"""
import argparse
import itertools
import json
import multiprocessing
import random
import time

N = 8
RECORD = 16
MOVES = 3_000            # moves before a fresh start

# A set of cells is one big integer: bit x + N*y + N*N*z stands for cell (x, y, z).
CELLS = [(x, y, z) for z in range(N) for y in range(N) for x in range(N)]
CUBE = (1 << N**3) - 1
DIRECTIONS = [d for d in itertools.product((-1, 0, 1), repeat=3) if any(d)]


def covered_by(cell):
    """The cells a queen covers, her own included."""
    cells = 0
    for step in DIRECTIONS:
        x, y, z = cell
        while 0 <= x < N and 0 <= y < N and 0 <= z < N:
            cells |= 1 << (x + N * y + N * N * z)
            x, y, z = x + step[0], y + step[1], z + step[2]
    return cells


COVERS = [covered_by(cell) for cell in CELLS]
COVERED_FROM = [[c for c in range(N**3) if COVERS[c] >> cell & 1] for cell in range(N**3)]


def search(task):
    """One run with a fixed number of queens. Returns the fewest uncovered cells and the queens."""
    seed, size = task
    rng = random.Random(seed)
    queens = rng.sample(range(N**3), size)
    tabu = {}            # cell -> the move number until which no queen may go back there
    best, best_queens = N**3, None
    for move in range(MOVES):
        # before[i] and after[i]: everything covered by the queens before and after queen i
        before = list(itertools.accumulate((COVERS[q] for q in queens), int.__or__, initial=0))
        after = list(itertools.accumulate((COVERS[q] for q in reversed(queens)), int.__or__, initial=0))[::-1]
        uncovered = CUBE & ~before[-1]
        if uncovered.bit_count() < best:
            best, best_queens = uncovered.bit_count(), list(queens)
        if not uncovered:
            break
        hole = rng.choice([c for c in range(N**3) if uncovered >> c & 1])
        places = [c for c in COVERED_FROM[hole] if tabu.get(c, 0) <= move]
        options = []
        for i in range(size):
            missing = CUBE & ~(before[i] | after[i + 1])
            options += [((missing & ~COVERS[c]).bit_count(), rng.random(), i, c) for c in places]
        if options:
            _, _, i, c = min(options)
            tabu[queens[i]] = move + rng.randint(5, 15)
            queens[i] = c
    return best, best_queens


def main():
    parser = argparse.ArgumentParser(description="Starter search. The comment at the top explains it.")
    parser.add_argument("out", help="where to write the witness, outside the repository")
    parser.add_argument("--target", type=int, default=RECORD, help="number of queens (default: the record)")
    parser.add_argument("--processes", type=int, default=8)
    parser.add_argument("--seed", type=int, default=0, help="number of the first run")
    args = parser.parse_args()
    start, best = time.time(), N**3
    with multiprocessing.Pool(args.processes) as pool:
        for uncovered, queens in pool.imap_unordered(search, ((s, args.target) for s in itertools.count(args.seed))):
            if uncovered < best:
                best = uncovered
                print(f"{time.time() - start:7.1f} s  {args.target} queens leave {best} cells uncovered", flush=True)
            if not uncovered:
                break
    with open(args.out, "w", encoding="utf-8") as file:
        json.dump({"queens": [CELLS[q] for q in sorted(set(queens))]}, file)
    print(f"Wrote {args.out}")


if __name__ == "__main__":
    main()
