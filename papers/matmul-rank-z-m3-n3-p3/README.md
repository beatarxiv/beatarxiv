# `matmul-rank-z-m3-n3-p3`

Exact noncommutative bilinear tensor rank of $3 \times 3$ matrix multiplication $\langle 3, 3, 3 \rangle$ over $\mathbb{Z}$.

- **Status:** `closed` (exact rank = `23`)
- **Category:** `cs.SC` (Frontier)
- **Anchor:** M. Kauers & I. Wood, *Exploring the Meta Flip Graph for Matrix Multiplication* ([arXiv:2510.19787](https://arxiv.org/abs/2510.19787)); historical upper bound J. D. Laderman (1976).
- **Verified upper bound:** `23` bilinear multiplications over $\mathbb{Z}$ (pinned in `data/baseline_rank23.json`).
- **Matching lower bound:** `23` — Tejasvi Singh Tomar, *The rank of $3 \times 3$ matrix multiplication over $\mathbb{F}_2$ is 23* ([arXiv:2610.11823](https://arxiv.org/abs/2610.11823), Oct 2026, Lean-4 formalized). Because reducing an exact integer bilinear decomposition modulo 2 yields an $\mathbb{F}_2$ decomposition of rank at most $r$, $R_{\mathbb{Z}}(\langle 3, 3, 3 \rangle) \ge R_{\mathbb{F}_2}(\langle 3, 3, 3 \rangle) = 23$, closing the integer rank at **exactly 23** (no rank-22 integer scheme exists).
- **Scope note:** BeatArXiv independently replays the pinned rank-23 integer witness via `verify.py`; Tomar's Lean-4 lower-bound proof is cited from `arXiv:2610.11823` and not re-executed by `verify.py`.

## Verification

```bash
python3 -I -O papers/matmul-rank-z-m3-n3-p3/verify.py --self-test
python3 scripts/check_witness.py matmul-rank-z-m3-n3-p3 papers/matmul-rank-z-m3-n3-p3/data/baseline_rank23.json
```

`verify.py` checks exact integer equality across all $9 \times 9 \times 9 = 729$ entries of the $\langle 3, 3, 3 \rangle$ matrix multiplication tensor with zero floating-point arithmetic.
