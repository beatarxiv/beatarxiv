# No axis-parallel square in a 14 by 14 grid

Mark as many cells of a 14 by 14 grid as possible so that no four marked cells are the corners of a square with sides parallel to the grid. The square can have any side from 1 to 13. Tilted squares are allowed. The maximum is `a(14)` in [OEIS A227133](https://oeis.org/A227133), and its exact value is not known.

## Baseline and target

- **Baseline:** 112 cells. Peter Karpov found this set by tabu search and simulated annealing. It is drawn in [his illustration](https://oeis.org/A227133/a227133_3.png) on OEIS.
- **Target:** 113 cells.
- **Upper bound:** 116, given `a(13) = 98`, by computer search. A proof of 122 without a computer, under the same assumption, is also below.

No empty cell can be added to the pinned set. A set of 113 cells must therefore leave out some of its cells.

On 31 December 2026 we looked for a larger set in OEIS and its linked files, on Karpov's page, in arXiv and on GitHub. We found none. [Usmanov, Semenov, Salakhov and Fedorov](https://arxiv.org/abs/2612.31516) improve the OEIS bounds at `n = 25, 29, 31, 32`. For the other sizes from 14 to 32, they report matching the OEIS values.

## Upper bound, given a(13) = 98

OEIS credits `a(13) = 98` to Simon Felix, who solved an integer program with Gurobi in 141 days on 32 cores in 2019. We found no independent check of that value.

Suppose 123 or more cells are marked. Let `e` be the number of empty corners and `t` the number of other empty boundary cells. The four corners form a square, so `e >= 1`.

1. The grid contains four 13 by 13 subgrids. Each holds at most 98 marked cells. Together they count a corner once, any other boundary cell twice and an interior cell four times. With 123 or more marked cells, this gives `3e + 2t <= 8`.
2. Turn the grid so that the top and bottom rows have no more empty non-corner cells than the left and right columns. Let `s` be the number of empty cells in those two rows. Then `s <= e + floor(t/2) <= 2`.
3. At least `14 - s` columns are marked in both rows. Call them full columns. Their numbers are distinct modulo 13, because columns 0 and 13 cannot both be full.
4. Take the row at distance `d` from the top, with `1 <= d <= 12`. Two marked cells in full columns cannot be `d` or `13 - d` apart, or they form a square with the top or bottom row. Modulo 13, these forbidden pairs form a single cycle of length 13, because 13 is prime. So the row has at most 6 marked cells in full columns and at most `s` in the others.
5. The total is at most `(28 - s) + 12(6 + s) = 100 + 11s <= 122`, a contradiction.

This argument is from [issue #237](https://github.com/beatarxiv/beatarxiv/issues/237). The verifier does not use it.

### From 122 to 117 by computer

[opason0221-png](https://github.com/opason0221-png) lowered the bound to 117 with a [computer search](https://github.com/opason0221-png/relaymath/tree/bba966683a863f27e3066a15783eb78c1f71ba1b/experiments/grid-113-edge-check), described in [this Field Note](https://beatarxiv.org/notes/grid-14-four-corners/). If 118 cells were marked and every 13 by 13 corner subgrid held at most 98, the top and bottom rows would have to be one of 161,864 pairs, up to symmetry. The search excludes every pair.

We repeated the whole search with a separately written program and got the same result. It is in [pull request #256](https://github.com/beatarxiv/beatarxiv/pull/256). Both programs use the same reduction to pairs of rows, which we also checked by hand. This is not a formal proof.

### From 117 to 116

The same author then [excluded 117 cells](https://github.com/opason0221-png/relaymath/tree/d1cb5e1f46eda1adf2ebaef26e733bfb158de01a/experiments/grid-113-bound-116) under the same assumption, described in [a second Field Note](https://beatarxiv.org/notes/grid-14-check-117/). This time there are 488,996 pairs of rows, and the search excludes every one. The author also wrote a Lean proof of the reduction to pairs of rows. The search itself is not formally proved.

We repeated this search too with a separately written program, in [pull request #263](https://github.com/beatarxiv/beatarxiv/pull/263), and got the same result. We read the Lean file but did not run it.

## Submission

A submission is a JSON file with one key:

```json
{"points": [[1, 0], [3, 0], [5, 0], ...]}
```

Each point is `[x, y]` with integers from 0 to 13. Points must be distinct. The verifier checks all 819 possible squares, and the score is the number of points.

```bash
python3 -I -O papers/grid-no-axis-parallel-square-n14/verify.py --self-test
python3 scripts/check_witness.py grid-no-axis-parallel-square-n14 <candidate.json>
```

## Credit and licence

The 112-cell set is by Peter Karpov and was published in [The On-Line Encyclopedia of Integer Sequences](https://oeis.org/A227133). [Solved One](https://github.com/rpinho/solved-one/blob/1167b57841ce0d00a7d731ed50934cfe0179ecab/problems/oeis-a227133-n14/PROBLEM.md) converted the picture to coordinates. [`data/baseline.json`](data/baseline.json) is an unchanged copy of that file, and we checked it against the picture.

`data/baseline.json` is licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), like the OEIS content it comes from. It is not covered by this repository's CC BY 4.0 default. If you share an adapted version of the set, keep the credit and use the same licence.

[opason0221-png](https://github.com/opason0221-png) proposed this problem, wrote the proof of 122 in [issue #237](https://github.com/beatarxiv/beatarxiv/issues/237), and lowered the bound to 117 and then to 116.
