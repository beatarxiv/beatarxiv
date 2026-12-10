# Equiangular lines in real dimension 42

Maximize the number of distinct unoriented real lines through the origin in dimension at most d with the same strictly acute pairwise angle. The angle is not fixed.

**Baseline:** Taylor's 276-line construction, embeddable into 42 dimensions.

**Next target:** Give a valid Gram certificate for at least 277 equiangular lines in real dimension at most 42.

**Opposite bound:** 288 by Barg and Yu, Table 3.

The fixture regenerates the Witt/Golay coordinates as mathematical data (formula with Daniel Munro and Claude Opus 5.5 acknowledged); no graph6 data or software is copied. Each of the 37,950 pairs has absolute dot product 16 between vectors of squared norm 80. The checker does not impose the seed's cosine 1/5 or rank 23. For a competitive n≥277 solution, its integral Seidel matrix has eigenvalue −1/α with multiplicity n−42 or more, exceeding n/2. Any irrational eigenvalue would have an algebraic conjugate with the same multiplicity, a contradiction. Thus 1/α is integral. The trace-rank inequality gives α²≥(n−42)/(42(n−1)), bounding this inverse by seven. The exact rational format therefore covers all competitive solutions under the published size ceiling, although it is not intended for every small irrational-angle set.

## Witness and verification

JSON object with n, cosine (two positive integers [p,q] with 0<p<q≤1024), and signs. For each j=1 through n−1, append the signs + or - for all pairs (i,j) in increasing i from 0 to j−1. The scaled Gram has diagonal q and off-diagonal ±p. The verifier checks exact PSD and rank at most 42.

The normalized baseline SHA-256 is `d3191bdf313ba6bfc2999378d2f157ed06a76432a258f91f367edaaaec21ceb0`.

```sh
python3 -I -O papers/equiangular-lines-d42/verify.py --self-test
python3 scripts/check_witness.py equiangular-lines-d42 candidate.json
```

No new record or optimality proof is claimed. The checked fixture verifies the baseline only.

## Sources

- [Barg and Yu, Table 3 (276–288 in dimension 42)](https://arxiv.org/abs/1311.3219v3)
- [Donald E. Taylor, 1971 Oxford thesis](https://doi.org/10.5287/ora-2z5qzpo0w)
- [Lin and Yu, Example 2 (Witt design ingredient)](https://arxiv.org/abs/1801.04502v2)
- [Daniel Munro, baseline check and reconstruction formula; assistant credit in source](https://github.com/daniel-munro/leaps-in-bounds/blob/main/certificates/equiangular-lines/equiangular-lines-42-lower-276.yml)
