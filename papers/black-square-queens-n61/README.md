# Nonattacking queens on the black squares of a 61 by 61 board

Colour cell `(r, c)` of the 61 by 61 board black when `r + c` is even, so that all four corners are black. Place as many queens as possible on black squares so that no two share a row, a column or a diagonal. This is `a(61)` in [OEIS A352241](https://oeis.org/A352241).

## Closed: the answer is 48

On 31 December 2026 shg195 found a [placement of 48 queens](submissions/shg195_n61_48.json) and proved that 49 is impossible ([pull request 249](https://github.com/beatarxiv/beatarxiv/pull/249)). So `a(61) = 48`. We checked both separately.

**Why 49 is impossible.** Measure from the centre: `x = r - 30` and `y = c - 30`.

- Rows are distinct and columns are distinct, so the sum of `x² + y²` over all queens is at most `2 · (30² + 29² + ... + 29² + 30²) = 37820`.
- On black squares `x + y` is even, so `u = (x + y)/2` and `v = (x - y)/2` are integers, and `x² + y² = 2(u² + v²)`. Diagonals are distinct, so 49 queens need 49 different values of `u` and 49 of `v`. The smallest possible sum is then `4 · (24² + 23² + ... + 23² + 24²) = 39200`.

Since 39200 is more than 37820, 49 queens do not fit.

## Where it started

- **Baseline:** 47. OEIS gives `a(60) = 47`, computed by Andy Huchala in 2024. A placement on the 60 by 60 board also fits in a corner of the 61 by 61 board, so `a(61) >= 47`.
- **Earlier upper bound:** 48, from `a(61) <= a(62)` and `a(62) = 48`. On an even board the two colours are equivalent, so this value comes from [A352426](https://oeis.org/A352426), also computed by Huchala. The proof above does not need it.

On 30 December 2026, A352241 listed terms up to `n = 60` and a separate proof that `a(63) = 49`. [That proof](https://oeis.org/A352241/a352241.txt) records `n = 61` as open. We found no earlier result for it. An empty search cannot rule one out.

On an odd board the two colours differ. A352426 gives 48 for the white squares at `n = 61`. Those placements have `r + c` odd, and this verifier rejects them.

## What had been tried before

Towell's notes in the retired `computational-frontier` repository report short SAT runs that ended without a 48-queen placement or a proof that none exists. They also report a linear relaxation, strengthened with 36,005 cliques, whose bound is about 48.07. That is too weak to exclude 48. These results are not checked here.

## Witness and verification

A witness is `{"queens": [[r, c], ...]}` with zero-based integers from 0 to 60. The verifier checks that every queen is on a black square and that rows, columns, sums `r + c` and differences `r - c` are all distinct. The score is the number of queens.

The pinned [47-queen placement](data/baseline.json) was made for this benchmark with OR-Tools CP-SAT. OEIS does not publish one for this board.

```bash
python3 -I -O papers/black-square-queens-n61/verify.py --self-test
python3 scripts/check_witness.py black-square-queens-n61 <candidate.json>
```

## Sources

- [OEIS A352241](https://oeis.org/A352241), black squares. Sequence by George Baloglou, with terms by Martin Ehrenstein and Andy Huchala.
- [OEIS A352426](https://oeis.org/A352426), white squares. Sequence by Martin Ehrenstein, with later terms by Vaclav Kotesovec and Andy Huchala.
- A. R. Towell, [proof that A352241(63) = 49](https://oeis.org/A352241/a352241.txt), October 2026.
