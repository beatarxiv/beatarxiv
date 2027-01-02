#!/usr/bin/env python3
"""Starter search for toroidal-peaceable-queens-n43 (record 162, target 163).

THE IDEA. Do not move queens. Colour lines instead. The board has 43 rows, 43 columns and 43
diagonals in each direction, 172 lines in all. Call every line white or black. A square gets a
white queen if its four lines are all white, and a black queen if they are all black. Then no
queen can attack the other colour, so every colouring is a legal board. Simulated annealing
changes the colour of one line at a time.

The score matters. One line holds about a dozen queens, so min(white, black) jumps too much and
the search gets stuck. The harmonic mean 2wb/(w+b) is smoother and still wants equal armies.

RUN IT (plain Python 3.10+, nothing to install):
    python3 starters/toroidal-peaceable-queens-n43.py ../queens.json
    python3 scripts/check_witness.py toroidal-peaceable-queens-n43 ../queens.json
It stops at 162. Add --target 163 to go on.

WHAT IT REACHED: 162 in about 1 second with 8 processes, in each of five runs (2 January 2027).

WHAT IT HAS NOT DONE. It never found 163. A C++ search with the same moves ran for 40 CPU-minutes
on 2 January 2027, reached 162 in all eight runs and never 163. Nothing here proves that 163 is
impossible. More time alone is probably not enough.

WHERE A BETTER IDEA MIGHT COME IN. Force a symmetry, so that fewer lines are free. Change two or
three lines at once. Given three of the four directions, choose the best colours for the fourth
exactly. Or ask why the good boards stop at 162.
"""
import argparse
import itertools
import json
import math
import multiprocessing
import random
import time

N = 43
RECORD = 162
STEPS = 400_000          # moves in one annealing run, a second or two
HOT, COLD = 4.0, 0.3     # start and end temperature, in queens

# A set of squares is one big integer: bit x*N+y stands for row x, column y.
BOARD = (1 << N * N) - 1
LINES = [[0] * N for _ in range(4)]   # rows, columns, the two kinds of diagonal
for x in range(N):
    for y in range(N):
        for direction, index in enumerate((x, y, (x + y) % N, (x - y) % N)):
            LINES[direction][index] |= 1 << (x * N + y)


def anneal(seed):
    """One annealing run. Returns the size of the smaller army and the board."""
    rng = random.Random(seed)
    white = [[rng.random() < 0.5 for _ in range(N)] for _ in range(4)]
    area = [sum(line for line, w in zip(LINES[d], white[d]) if w) for d in range(4)]
    whites = (area[0] & area[1] & area[2] & area[3]).bit_count()
    blacks = (BOARD & ~(area[0] | area[1] | area[2] | area[3])).bit_count()
    score = 2 * whites * blacks / (whites + blacks + 1)
    best, best_area = 0, None
    for step in range(STEPS):
        if step % 1000 == 0:
            temperature = HOT * (COLD / HOT) ** (step / STEPS)
        d, i = int(rng.random() * 4), int(rng.random() * N)
        line, a, b, c = LINES[d][i], area[d - 1], area[d - 2], area[d - 3]
        # Squares on this line whose other three lines are all white, or all black.
        if_white, if_black = (line & a & b & c).bit_count(), (line & ~(a | b | c)).bit_count()
        sign = -1 if white[d][i] else 1
        new_whites, new_blacks = whites + sign * if_white, blacks - sign * if_black
        new_score = 2 * new_whites * new_blacks / (new_whites + new_blacks + 1)
        if new_score >= score or rng.random() < math.exp((new_score - score) / temperature):
            white[d][i] = not white[d][i]
            area[d] ^= line
            whites, blacks, score = new_whites, new_blacks, new_score
            if min(whites, blacks) > best:
                best, best_area = min(whites, blacks), list(area)
    return best, board(best_area)


def board(area):
    white = area[0] & area[1] & area[2] & area[3]
    black = BOARD & ~(area[0] | area[1] | area[2] | area[3])
    square = lambda k: "W" if white >> k & 1 else "B" if black >> k & 1 else "."
    return ["".join(square(x * N + y) for y in range(N)) for x in range(N)]


def main():
    parser = argparse.ArgumentParser(description="Starter search. The comment at the top explains it.")
    parser.add_argument("out", help="where to write the best witness, outside the repository")
    parser.add_argument("--target", type=int, default=RECORD, help="stop at this many queens (default: the record)")
    parser.add_argument("--processes", type=int, default=8)
    parser.add_argument("--seed", type=int, default=0, help="number of the first run")
    args = parser.parse_args()
    start, best = time.time(), 0
    with multiprocessing.Pool(args.processes) as pool:
        for queens, rows in pool.imap_unordered(anneal, itertools.count(args.seed)):
            if queens > best:
                best = queens
                with open(args.out, "w", encoding="utf-8") as file:
                    json.dump({"board": rows}, file)
                print(f"{time.time() - start:7.1f} s  {best} queens of each colour", flush=True)
            if best >= args.target:
                break
    print(f"Wrote {args.out}")


if __name__ == "__main__":
    main()
