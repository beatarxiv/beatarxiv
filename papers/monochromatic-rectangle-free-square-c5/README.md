# Five colors without a monochromatic rectangle

Maximize the side of a complete square grid colored with at most c colors, where no two distinct rows and two distinct columns form a rectangle of a single color.

**Baseline:** Fenner, Gasarch, Glover and Purewal, crop of the 25×30 construction.

**Target:** Color a larger square than the current record with at most five colors and no monochromatic rectangle. See [the live benchmark](https://beatarxiv.org/problems/monochromatic-rectangle-free-square-c5/) or the `bound` object in [paper.json](paper.json) for the current record and target.

**Opposite bound:** 29 by the row-pair capacity argument.

The finite-field formula generates a 25×30 complete grid, then the fixture keeps the first 25 columns. No figure was copied. For the upper bound, a 30-cell row uses at least 5×15 = 75 monochromatic pairs of columns, so 30 rows would require 2250 pairs labeled by color. There are only 5×435 = 2175 distinct labels, and none can repeat. The later restricted UNSAT cases do not exclude all 26×26 grids.

## Witness and verification

JSON object with a grid array of n rows of n integer colors in 0 through 4. The metric is n.

The normalized baseline SHA-256 is `7342a43bc9b5a5261a3efaece837690f674078e1e1a634a5253d411733057d1b`.

```sh
python3 -I -O papers/monochromatic-rectangle-free-square-c5/verify.py --self-test
python3 scripts/check_witness.py monochromatic-rectangle-free-square-c5 candidate.json
```

No new record or optimality proof is claimed. The checked fixture verifies the baseline only.

## Sources

- [Fenner et al., Theorems 3.15 and 4.1](https://arxiv.org/abs/1005.3750v2)
- [Liu, Chew and Heule, §5.1 (restricted searches for 26)](https://arxiv.org/abs/2012.12582v1)
