# `permutation-array-n30-d29`

Maximum cardinality $M(30, 29)$ of a permutation array on $n = 30$ symbols with minimum pairwise Hamming distance $d = 29$.

- **Category:** `cs.IT` (Accessible / Warm-up)
- **Anchor:** S. Bereg, M. S. Miah & M. S. Islam, *Efficient Decoding of Permutation Arrays in the Hamming Metric* ([arXiv:2612.06826](https://arxiv.org/abs/2612.06826), Table 1).
- **Baseline:** `176` permutations of $\{0, \dots, 29\}$ (partition-and-extension on $\operatorname{AGL}(1, 29)$, pinned in `data/baseline_size176.json`).
- **Opposite bound:** `870` (elementary pigeonhole bound $n(n - 1)$).
- **Target:** `>= 177` permutations with pairwise Hamming distance at least 29.

## Verification

```bash
python3 -I -O papers/permutation-array-n30-d29/verify.py --self-test
python3 scripts/check_witness.py permutation-array-n30-d29 papers/permutation-array-n30-d29/data/baseline_size176.json
```

`verify.py` checks that every entry is a distinct permutation of `{0..29}` and that every pair of permutations agrees in at most 1 coordinate.
