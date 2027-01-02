# Binary linear covering codes: l_2(10, 2), fewer than 50 columns

## Problem

Pick n distinct nonzero vectors in F_2^10 (the 1023 nonzero bit strings of length 10) so that **every** vector of F_2^10 is either zero, one of the chosen vectors, or the sum (bitwise XOR) of two of them. How small can n be?

In coding terms the chosen vectors are the columns of a parity-check matrix with 10 rows, and the condition says that the binary linear [n, n - 10] code it defines has **covering radius 2**: every syndrome is reached by at most two columns. The smallest such n is written l_2(10, 2).

Counting gives a floor: n columns reach at most 1 + n + n(n-1)/2 vectors, and that must be at least 1024, so n >= 45.

The best lower bound we know is **47**. Table B of the 1994 survey [*Covering Radius 1985-1994*](https://surface.syr.edu/nanna/record/5826/files/SU_CIS_94_09.pdf) rules out 46 columns and credits Hou (1990). It rules out 45 as well, from Brualdi, Pless and Wilson (1989). [Andrea Berdondini](https://github.com/beatarxiv/beatarxiv/issues/271) sent us a short proof for 45, which led us to the table.

The same idea also rules out 46. Suppose 46 columns are enough, or fewer with others added to make 46. Let B be those columns and zero. Then every nonzero vector s is the sum of 1 + e(s) pairs from B. All e(s) together add up to 1081 - 1023 = 58. Take x outside B, and let E(x) be the sum of e(x + b) over b in B. Every triple from B that adds up to x is counted three times, so 47 + E(x) is divisible by 3, and E(x) is 1, 4, 7 and so on.

If E(x) = 1, then 16 triples cover B, and only one element b is used twice. Adding up the 16 triples gives zero, so b is the sum of all of B, whatever x is. Since e(x + b) is then 1, at most 58 vectors x have E(x) = 1. The other 919 or more have E(x) >= 4, so the E(x) add up to at least 58 + 4 * 919 = 3734. But each e(s) is counted at most 47 times, which gives at most 47 * 58 = 2726.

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
