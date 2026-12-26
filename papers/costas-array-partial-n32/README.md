# 32×32 Costas array

On an n by n square grid place as many dots as possible, with at most one per row and column and no repeated displacement between pairs oriented by increasing column.

**Baseline:** Order-31 array in Beard's catalog, placed inside the 32×32 board.

**Next target:** Place 32 dots with distinct non-wrapping displacement vectors.

**Opposite bound:** 32 by the distinct row constraint.

The 31-dot Welch-extension entry (the extended-Welch class discussed by Drakakis) is credited to its published construction, with James K. Beard credited as the data compiler. Data were normalized to zero-based pairs and embedded in a larger board. The original CC BY 4.0 archive SHA-256 is fea1074ffdda7e55183df49273fba26c61a644dca027b1eb548aa5f8d8345c10, and the order-31 Generated entry SHA-256 is 62cac8951bd3fae5736d8d608ec0e91590d7b3c88f372f97e9c2dcd736270ebe. Exact replay found all 465 displacement vectors distinct. Archival gaps are not a proof of nonexistence.

## Witness and verification

JSON object with a points array of zero-based [column,row] pairs, each coordinate from 0 through 31.

The normalized baseline SHA-256 is `cd944bfadc87f205cd788b6655bc3fe08b1835739670008090afccde4828698a`.

```sh
python3 -I -O papers/costas-array-partial-n32/verify.py --self-test
python3 scripts/check_witness.py costas-array-partial-n32 candidate.json
```

No new record or optimality proof is claimed. The checked fixture verifies the baseline only.

## Sources

- [Drakakis, Open problems in Costas arrays, §3.2 and §4](https://arxiv.org/abs/1102.5727v1)
- [James K. Beard, Costas array database](https://doi.org/10.21227/H21P42)
- [Beard's license statement for the database archive](https://jameskbeard.com/Files.html)
- [Güleç and Abolghasemi, Table I; enumeration boundary](https://arxiv.org/abs/2602.03407v1)
- [Güleç and Abolghasemi, IEEE ICC proceedings](https://doi.org/10.1109/icc59461.2026.11588169)
