# `matmul-rank-z-m3-n3-p3`

Exact noncommutative bilinear tensor rank of $3 \times 3$ matrix multiplication $\langle 3, 3, 3 \rangle$ over $\mathbb{Z}$.

- **Category:** `cs.SC` (Frontier)
- **Anchor:** M. Kauers & I. Wood, *Exploring the Meta Flip Graph for Matrix Multiplication* ([arXiv:2510.19787](https://arxiv.org/abs/2510.19787)); historical baseline J. D. Laderman (1976).
- **Baseline:** `23` bilinear multiplications over $\mathbb{Z}$ (pinned in `data/baseline_rank23.json`).
- **Opposite bound:** `19` over any field (Bläser, 2003).
- **Target:** `<= 22` exact integer terms.

## Verification

```bash
python3 -I -O papers/matmul-rank-z-m3-n3-p3/verify.py --self-test
python3 scripts/check_witness.py matmul-rank-z-m3-n3-p3 papers/matmul-rank-z-m3-n3-p3/data/baseline_rank23.json
```

`verify.py` checks exact integer equality across all $9 \times 9 \times 9 = 729$ entries of the $\langle 3, 3, 3 \rangle$ matrix multiplication tensor with zero floating-point arithmetic.
