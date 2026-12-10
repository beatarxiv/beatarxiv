# Bilinear Rank of 5×5 Upper-Triangular × Lower-Triangular Matrix Multiplication (`ul`) over $\mathbb{Z}$

## Problem Statement

Let $A \in \mathbb{Z}^{5 \times 5}$ be upper-triangular ($A_{ij} = 0$ for $i > j$, 15 free entries) and $B \in \mathbb{Z}^{5 \times 5}$ be lower-triangular ($B_{ij} = 0$ for $i < j$, 15 free entries). Their noncommutative product $C = AB \in \mathbb{Z}^{5 \times 5}$ has 25 general entries and 55 naive scalar multiplications.

In November 2025, Khoruzhii, Gelß & Pokutta ([`arXiv:2511.10786`](https://arxiv.org/abs/2511.10786), Table 3) applied flip-graph search to structured matrix multiplication and achieved:
- **Rank 47** over $\mathbb{Z}$ and $\mathbb{F}_2$ (and rank 50 over $\mathbb{F}_3$), down from 55 naive multiplications.
- **Open target:** Exhibit an exact bilinear decomposition of the $5 \times 5$ `ul` tensor over $\mathbb{Z}$ with rank $r \le 46$ accepted by `verify.py --ring Z` and beating the current record (`python3 scripts/check_witness.py upper-lower-matmul-rank-n5-z <witness.json>`). Over $\mathbb{F}_2$ this is tracked separately in `upper-lower-matmul-rank-n5-f2`.

## Verification Contract (`executable-verifier`, `tier1-machine`)

- **Pinned baseline:** [`data/khoruzhii_2025_ul5_rank47_z.json`](data/khoruzhii_2025_ul5_rank47_z.json) (exact rank-47 decomposition over $\mathbb{Z}$ converted from [`khoruzhii/flip-cpd`](https://github.com/khoruzhii/flip-cpd) `data/schemes_paper/ul-555-rank47-rec-0-10-9-z.txt`, MIT license, SHA-256 pinned in [`data/pins.json`](data/pins.json)).
- **Verifier:** [`verify.py`](verify.py) with `--ring Z` checks exact tensor equality over all $15 \times 15 \times 25 = 5{,}625$ basis entries in $\mathbb{Z}$.
- **Metric:** `5x5 ul bilinear rank over Z`, direction `minimize`, baseline `47`, target `46`.

## Quickstart

```bash
python3 -I -O papers/upper-lower-matmul-rank-n5-z/verify.py --self-test
python3 -I -O papers/upper-lower-matmul-rank-n5-z/verify.py --ring Z papers/upper-lower-matmul-rank-n5-z/data/khoruzhii_2025_ul5_rank47_z.json
```

## References

- K. Khoruzhii, P. Gelß, and S. Pokutta (2025), *Faster Algorithms for Structured Matrix Multiplication via Flip Graph Search*, [`arXiv:2511.10786`](https://arxiv.org/abs/2511.10786), [`github.com/khoruzhii/flip-cpd`](https://github.com/khoruzhii/flip-cpd) (MIT).
