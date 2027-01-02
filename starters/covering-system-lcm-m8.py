#!/usr/bin/env python3
"""Starter search for covering-system-lcm-m8 (record LCM 20160, next targets 15120 and 10080).

THE IDEA. Use every divisor of the LCM that is 8 or more once, as a modulus. Leaving one out never
helps, so this loses nothing. All that is left is to choose one remainder for each modulus so that
every number from 0 to LCM-1 is covered. Simulated annealing does it: pick a number that is not
covered, pick a modulus, and move that modulus to the remainder that covers the number. Keep the
move if fewer numbers are left, and sometimes even if not.

Python is fast enough here because one modulus covers every m-th number, and a bytearray can
count and change every m-th entry in one step.

RUN IT (plain Python 3.10+, nothing to install):
    python3 starters/covering-system-lcm-m8.py ../cover.json
    python3 scripts/check_witness.py covering-system-lcm-m8 ../cover.json
It looks for a cover with LCM 20160. Add --lcm 15120 to try for a new record. It then runs until
you stop it, and prints the fewest uncovered numbers so far.

WHAT IT REACHED: a full cover for 20160 after 49, 51 and 94 seconds with 8 processes, in three runs
(2 January 2027). Nothing is printed for the first minute or so.

WHAT IT HAS NOT DONE. We have not run it on 15120 or 10080, and a cover may not exist there. The
source paper (arXiv:2611.01282, Table 5) tried 15120 too. Its best attempt left 68 numbers uncovered.

WHERE A BETTER IDEA MIGHT COME IN. 15120 = 16 * 27 * 5 * 7. Fix good remainders for the small moduli
first, because they do most of the work, and search only the rest. Move two moduli at once. Or
solve the last few dozen numbers exactly with a SAT or integer solver.
"""
import argparse
import itertools
import json
import math
import multiprocessing
import random
import time

SMALLEST = 8
RECORD = 20160
MOVES = 30_000_000       # moves in one annealing run, about a minute
HOT, COLD = 12.0, 3.0    # start and end temperature. Covers turn up around 4 to 6.
ONE_MORE = bytes(min(i + 1, 255) for i in range(256))
ONE_LESS = bytes(max(i - 1, 0) for i in range(256))


def anneal(task):
    """One annealing run. Returns the fewest uncovered numbers and the congruences."""
    seed, lcm = task
    rng = random.Random(seed)
    rand = rng.random
    moduli = [d for d in range(SMALLEST, lcm + 1) if lcm % d == 0]
    times = bytearray(lcm)          # how many congruences cover each number
    remainders = []
    for m in moduli:                # greedy start: cover as many new numbers as possible
        r = max(range(m), key=lambda r: (times[r::m].count(0), rand()))
        remainders.append(r)
        times[r::m] = times[r::m].translate(ONE_MORE)
    uncovered = best = times.count(0)
    for move in range(MOVES):
        if move % 1000 == 0:
            temperature = HOT * (COLD / HOT) ** (move / MOVES)
        number = times.find(0, int(rand() * lcm))
        if number < 0:
            number = times.find(0)
        i = int(rand() * len(moduli))
        m, old = moduli[i], remainders[i]
        new = number % m
        leaving, entering = times[old::m], times[new::m]
        change = leaving.count(1) - entering.count(0)
        if change <= 0 or rand() < math.exp(-change / temperature):
            times[old::m] = leaving.translate(ONE_LESS)
            times[new::m] = entering.translate(ONE_MORE)
            remainders[i] = new
            uncovered += change
            best = min(best, uncovered)
            if not uncovered:
                break
    return best, list(zip(remainders, moduli))


def main():
    parser = argparse.ArgumentParser(description="Starter search. The comment at the top explains it.")
    parser.add_argument("out", help="where to write the witness, outside the repository")
    parser.add_argument("--lcm", type=int, default=RECORD, help="least common multiple (default: the record)")
    parser.add_argument("--processes", type=int, default=8)
    parser.add_argument("--seed", type=int, default=0, help="number of the first run")
    args = parser.parse_args()
    start, best = time.time(), args.lcm
    with multiprocessing.Pool(args.processes) as pool:
        for uncovered, system in pool.imap_unordered(anneal, ((s, args.lcm) for s in itertools.count(args.seed))):
            if uncovered < best:
                best = uncovered
                print(f"{time.time() - start:7.1f} s  LCM {args.lcm}: {best} numbers left uncovered", flush=True)
            if not uncovered:
                break
    with open(args.out, "w", encoding="utf-8") as file:
        json.dump({"min_modulus": SMALLEST, "congruences": system}, file)
    print(f"Wrote {args.out}")


if __name__ == "__main__":
    main()
