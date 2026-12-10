# Linear [85, 6] codes over GF(8): minimum distance above 67

## Problem

A linear **[n, k] code over GF(8)** is a k-dimensional subspace of GF(8)^n, given by a generator matrix of k independent rows. Its 8^k codewords are all GF(8)-combinations of the rows, and its **minimum distance** d is the smallest number of nonzero coordinates in a nonzero codeword. This benchmark fixes n = 85 and k = 6 and asks for the largest d.

Small example: the [7, 3] Reed-Solomon code over GF(8) has d = 5.

## Baseline

- **Source:** S. Cochinescu, *New linear codes over GF(7), GF(8) and GF(9) from quasi-cyclic codes and Construction X*, [arXiv:2611.14433](https://arxiv.org/abs/2611.14433) (v2 of 2026-11-13), Theorem 1 and Table 1, row [85, 6, 67] over GF(8); the construction is in Section 3.7.
- **Value:** minimum distance **67**, with 4998 codewords of that weight. The table gives 66 as the previous lower bound and 71 as the upper bound.
- **Tables:** on 2026-12-10 [codetables.de](https://www.codetables.de/) showed lower bound 66 and upper bound 71 for this cell, so the table had not yet taken up the paper's 67.

## Target

Any linear [85, 6] code over GF(8) with minimum distance **68 or more**.

## What is pinned

[`data/cochinescu_2026_q8_n85_k6_d67.json`](data/cochinescu_2026_q8_n85_k6_d67.json) holds the author's generator matrix, converted from `q8-n85-k6-d67/code.txt` in [cochinescu/linear-code-records](https://github.com/cochinescu/linear-code-records) at commit `d93f1d5ad76f` (file SHA-256 `9a3a89f27aa5a9526fb66e9e767675bf5c3914c23e75b87bddfbcec7ab2e372d`). The folder's licence file puts the generator matrices and texts under **CC BY 4.0**, Copyright (c) 2026 Sebastian Cochinescu. The conversion only rewrites each entry `w^i` as an integer, as described below.

As a cross-check, the matrix was also rebuilt from the four generator polynomials printed in Section 3.7 of the paper (rows x^i (g1 | g2 | g3 | g4) for i = 0, ..., 5 with circulants of size 21, each followed by one extra coordinate equal to 1). The rebuild and the author's file agree entry by entry.

## Witness format

```json
{"q": 8, "n": 85, "k": 6, "generator": [[2, 2, 1, 5, 3, 6, ...], ...]}
```

GF(8) is F_2[w] / (w^3 + w + 1). The element b0 + b1 w + b2 w^2 is written as the integer b0 + 2 b1 + 4 b2, so addition is XOR, and the powers w^0, ..., w^6 are 1, 2, 4, 3, 6, 7, 5. A witness has exactly 6 rows of exactly 85 integers in 0..7.

The verifier enumerates all 8^6 - 1 nonzero messages and takes the smallest codeword weight; a message that gives the zero word means the rows are dependent and the witness is rejected. Integers only; well under a second. `metric_value` is that minimum distance. The self-test checks the field arithmetic against its axioms, the [7, 3, 5] Reed-Solomon code, and the count of 4998 minimum-weight words.

The family `linear-code-min-distance` also holds binary codes, whose witnesses give rows as bit strings; see each benchmark's own README.

## Verification

```bash
python3 -I -O papers/linear-code-min-distance-q8-n85-k6/verify.py --self-test
python3 scripts/check_witness.py linear-code-min-distance-q8-n85-k6 <candidate.json>
```
