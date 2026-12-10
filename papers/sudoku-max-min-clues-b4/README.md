# A 16×16 Sudoku requiring more than 80 clues

For solved Sudoku grids with b by b boxes and b squared symbols, maximize over grids the least number of entries that uniquely determine their full grid.

**Baseline:** Eppstein and Zhang, §4: a completed grid requiring at least 80 clues.

**Next target:** Certify a completed 16×16 Sudoku that needs at least 81 clues to identify it uniquely.

**Opposite bound:** 225 by revealing the upper-left 15 by 15 subgrid.

Every submitted trade must produce a different completed Sudoku. Any uniquely determining clue set hits each trade's changed cells. Supports of the components must be disjoint; bounded exact branching checks that each needs at least its claimed lower bound. The baseline regenerates the authors' construction and uses 16 disjoint components with 20 trades each. The implementation accepts non-template supports within its caps: 1024 trades and 200,000 hitting-set cache misses. Budget exhaustion does not establish impossibility. For the opposite bound, fill the last column in each of the first fifteen rows from its missing symbol, then fill the last row from the columns.

## Witness and verification

JSON object with grid (256 row-major integers in 0 through 15) and components. Each component has trades (lists of [zero-based cell index,new symbol] changes) and lower (certified hitting-set lower bound). The metric is the sum of certified lower values.

The normalized baseline SHA-256 is `849b13886a47fc8315b7bb0ee8279490283f5140aeefeede8c291f1a4e9e12ac`.

```sh
python3 -I -O papers/sudoku-max-min-clues-b4/verify.py --self-test
python3 scripts/check_witness.py sudoku-max-min-clues-b4 candidate.json
```

No new record or optimality proof is claimed. The checked fixture verifies the baseline only.

## Sources

- [Eppstein and Zhang, §4, explicit 16×16 lower-bound construction](https://arxiv.org/abs/2607.05728v1)
