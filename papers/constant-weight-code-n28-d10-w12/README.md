# Binary Constant-Weight Code Lower Bound $A(28, 10, 12)$

## Problem Statement

Let $A(n, d, w)$ denote the maximum cardinality of a binary code of length $n$, constant Hamming weight $w$, and minimum pairwise Hamming distance at least $d$.

In October 2026, Christopher Dzoba ([`arXiv:2610.24025`](https://arxiv.org/abs/2610.24025)) raised eight cells of Brouwer's $A(n, 6, w)$ table via maximum-weight independent set search on prescribed-automorphism orbit conflict graphs. Meanwhile, several nearby $d = 10$ cells in Brouwer's table exhibit striking cliffs—most notably:

- **$A(28, 10, 12)$:** currently bounded by $390 \le A(28, 10, 12) \le 1977$ (sitting next to $A(28, 10, 13) \ge 756$ and $A(28, 10, 14) \ge 828$).
- **Open target:** Exhibit an explicit set of $M \ge 391$ distinct 28-bit vectors of exact Hamming weight 12 with pairwise Hamming distance at least 10 accepted by `verify.py` and beating the current record (`python3 scripts/check_witness.py constant-weight-code-n28-d10-w12 <witness.json>`).

## Verification Contract (`executable-verifier`, `tier1-machine`)

- **Pinned baseline:** [`data/brouwer_i28_12_390.json`](data/brouwer_i28_12_390.json) (exact 390-word $A(28, 10, 12)$ code expanded from A. E. Brouwer's orbit construction [`cwc/d10/i28.12`](https://aeb.win.tue.nl/codes/cwc/d10/i28.12), SHA-256 pinned in [`data/pins.json`](data/pins.json)).
- **Verifier:** [`verify.py`](verify.py) checks exact length $n = 28$, exact Hamming weight $w = 12$, uniqueness, and exhaustive all-pairs Hamming distance $\ge 10$.
- **Metric:** `A(28, 10, 12) code size`, direction `maximize`, baseline `390`, target `391`.

## Quickstart

```bash
python3 -I -O papers/constant-weight-code-n28-d10-w12/verify.py --self-test
python3 -I -O papers/constant-weight-code-n28-d10-w12/verify.py papers/constant-weight-code-n28-d10-w12/data/brouwer_i28_12_390.json
```

## References

- C. Dzoba (2026), *New lower bounds for binary constant-weight codes from prescribed-automorphism search, and two quantum codes meeting their upper bounds*, [`arXiv:2610.24025`](https://arxiv.org/abs/2610.24025).
- A. E. Brouwer, *Bounds for binary constant weight codes* (`Andw.html`), [aeb.win.tue.nl/codes/Andw.html](https://aeb.win.tue.nl/codes/Andw.html) (baseline witness from [`cwc/d10/i28.12`](https://aeb.win.tue.nl/codes/cwc/d10/i28.12)).
