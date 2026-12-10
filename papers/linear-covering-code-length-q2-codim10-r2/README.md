# Binary linear covering codes: l_2(10, 2), fewer than 50 columns

## Problem

Pick n distinct nonzero vectors in F_2^10 (the 1023 nonzero bit strings of length 10) so that **every** vector of F_2^10 is either zero, one of the chosen vectors, or the sum (bitwise XOR) of two of them. How small can n be?

In coding terms the chosen vectors are the columns of a parity-check matrix with 10 rows, and the condition says that the binary linear [n, n - 10] code it defines has **covering radius 2**: every syndrome is reached by at most two columns. The smallest such n is written l_2(10, 2).

Counting gives a floor: n columns reach at most 1 + n + n(n-1)/2 vectors, and that must be at least 1024, so n >= 45.

## Baseline

- **Source:** S. Wu, *Covering 1024 syndromes with 50 columns*, [arXiv:2608.27494](https://arxiv.org/abs/2608.27494) (v1, 2026-08-26), Theorem 1, with the 50 columns printed in Table 1.
- **Value:** **50** columns. The paper gives 51 as the previous bound (Kaikkonen and Rosendahl, 2003; also listed in Table 5.1 of [arXiv:2511.02542](https://arxiv.org/abs/2511.02542)) and 45 as the sphere-covering lower bound.
- **Still current:** A. A. Davydov, S. Marcugini, F. Pambianco and S. Wu, [arXiv:2609.16078](https://arxiv.org/abs/2609.16078), Table 5.1, lists 50 as the best known bound.

## Target

Any valid set of **49 or fewer** columns.

## What is pinned

[`data/wu_2026_l2_10_2_n50.json`](data/wu_2026_l2_10_2_n50.json) holds the 50 columns as integers. They were converted from `problems/covering/compute/H_r10_n50.txt` in the author's repository [wustep/maths](https://github.com/wustep/maths) at commit `b98424fa6dfb` (file SHA-256 `f6e2b83c4f2b9a2d64273b567a443167890e686be007d8e7021bb1717d48cac2`), **MIT License, Copyright (c) 2026 Stephen Wu**. Row 1 of that file is the least significant bit. The 50 integers equal the list printed in Table 1 of the paper.

The self-test also confirms that deleting any single column of the pinned matrix leaves some vector uncovered.

## Witness format

```json
{"q": 2, "codim": 10, "radius": 2, "columns": [1, 2, 4, 15, 16, 32, ...]}
```

Columns are distinct integers in 1..1023; bit i of the integer is the entry in row i + 1. The verifier builds the set of all columns and all XORs of two columns and checks that, with zero, it is all of F_2^10. Integers only. `metric_value` is the number of columns.

## Verification

```bash
python3 -I -O papers/linear-covering-code-length-q2-codim10-r2/verify.py --self-test
python3 scripts/check_witness.py linear-covering-code-length-q2-codim10-r2 <candidate.json>
```
