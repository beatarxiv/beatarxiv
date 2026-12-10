# Matrix multiplication rank of `<4, 4, 5>` over Z

- **Source:** A. Novikov et al., *AlphaEvolve: A coding agent for scientific and algorithmic discovery*, [arXiv:2506.13131](https://arxiv.org/abs/2506.13131), Table 2, row `<4,4,5>`: best known 62, AlphaEvolve 61.
- **Problem:** Minimize the number of bilinear products in an exact integer scheme that multiplies a 4x4 matrix by a 4x5 matrix.
- **Pinned baseline:** rank 61 (`data/alphaevolve_rank61.json`), the AlphaEvolve scheme as stored in A. Perminov's [FastMatrixMultiplication](https://github.com/dronperminov/FastMatrixMultiplication) catalogue at commit `17eeaf7` (MIT License, Copyright (c) 2025 Andrew Perminov), with the output index re-ordered to this repository's convention. All coefficients are -1, 0 or 1.
- **Next target:** rank 60.

The verifier follows `matmul-rank-z-m3-n3-p3`, generalized to a rectangular format: it checks all 16 x 20 x 20 = 6,400 tensor entries with exact integer arithmetic. `A[i][j]` is at `u[4i+j]`, `B[k][l]` at `v[5k+l]` and `C[i][l]` at `w[5i+l]`. Many catalogues store `w` for the transposed product; such a file is rejected until re-indexed.

## Verification

```bash
python3 -I -O papers/matmul-rank-z-m4-n4-p5/verify.py --self-test
python3 scripts/check_witness.py matmul-rank-z-m4-n4-p5 <candidate.json>
```
