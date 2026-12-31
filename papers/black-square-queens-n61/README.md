# Nonattacking queens on the black squares of a 61 by 61 board

Colour cell `(r, c)` of the 61 by 61 board black when `r + c` is even, so that all four corners are black. Place as many queens as possible on black squares so that no two share a row, a column or a diagonal. This is `a(61)` in [OEIS A352241](https://oeis.org/A352241).

## Baseline and target

- **Baseline:** 47. OEIS gives `a(60) = 47`, computed by Andy Huchala in 2024. A placement on the 60 by 60 board also fits in a corner of the 61 by 61 board, so `a(61) >= 47`.
- **Upper bound:** 48. In the same way `a(61) <= a(62)`, and `a(62) = 48`. On an even board the two colours are equivalent, so this value comes from [A352426](https://oeis.org/A352426), also computed by Huchala.
- **Target:** 48 queens. That would settle `a(61)`.

As of 30 December 2026, A352241 lists terms up to `n = 60` and a separate proof that `a(63) = 49`. [That proof](https://oeis.org/A352241/a352241.txt) records `n = 61` as open. We found no later result for it. An empty search cannot rule one out.

On an odd board the two colours differ. A352426 gives 48 for the white squares at `n = 61`. Those placements have `r + c` odd, and this verifier rejects them.

## What has been tried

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
