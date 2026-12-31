# Hales-Jewett Lower Bound: HJ(7, 3)

## Problem Statement

By Theorem 2 and Proposition 3 of Younes Mouhib ([`arXiv:2611.22205v1`](https://arxiv.org/abs/2611.22205v1), 17 November 2026), generalizing Rabung's (1979) power-residue colouring from arithmetic progressions to arbitrary subsets $S \subset \mathbb{F}_p$:

Let $p$ be prime with $3 \mid (p - 1)$, $g$ a primitive root modulo $p$, and $\chi(x) = \mathrm{ind}_g(x) \bmod 3$ for $x \in \mathbb{F}_p^*$. If a $7$-element subset $S = \{s_1, \dots, s_{7}\} \subset \mathbb{F}_p$ contains integer representatives of both parities and satisfies **Condition (R)**:
$$\forall\, y \in \mathbb{F}_p, \quad \bigl|\{\chi(y + s \bmod p) : s \in S,\; y + s \not\equiv 0 \pmod p\}\bigr| \ge 2,$$
then the period-$2p$ one-weight colouring of $[7]^p$ has no monochromatic combinatorial line, proving:
$$\mathrm{HJ}(7, 3) \ge p + 1 \qquad\text{and}\qquad \kappa_{\mathrm{ow}}(7, 3) \ge p - 1.$$

## Baseline and Frontier

- **Pinned paper baseline (`arXiv:2611.22205v1` Table 1):** `p = 19843`, `g = 19` -> `HJ(7, 3) >= 19,844`.
- **Younes Mouhib's [certificate](submissions/mouhib_2026_hj_7_3_22622.json):** `p = 22621` -> `HJ(7, 3) >= 22,622`, public in [his reproducibility repository](https://github.com/ysmouhib/hj-vdw-reproducibility/blob/129d5d7/certificates/algebraic.json) on 27 November 2026. It is also in Table 1 of [version 2](https://arxiv.org/abs/2611.22205v2).
- **Younes Mouhib's [certificate](submissions/mouhib_2026_hj_7_3_31334.json):** `p = 31333` -> `HJ(7, 3) >= 31,334`, public in [his reproducibility repository](https://github.com/ysmouhib/hj-vdw-reproducibility/blob/e1d6ce3c/certificates/algebraic/cyclotomic_and_2orbit_rabung.json) on 7 December 2026. [PR #14](https://github.com/beatarxiv/beatarxiv/pull/14) found the same certificate on 10 December 2026.
- **Towell's bound of 22,370** ([Zenodo](https://doi.org/10.5281/zenodo.24981035), 8 December 2026) beat version 1 of the paper, but a larger certificate was already public. It is not listed as a record.
- **Step size:** Primes `p > 3` with `3 | (p - 1)` satisfy `p = 1 (mod 6)`, so `target_step = 6`.

Use [the live benchmark](https://beatarxiv.org/problems/hales-jewett-t7-r3/) or the `bound` object in [paper.json](paper.json) for the current target. A single-prime certificate needs a prime `p` with `p + 1 >= next_target`. The step size enforces the congruence only. The first eligible integer may be composite.

The verifier scores single-prime generalized Rabung certificates only. [Mouhib's block constructions](https://arxiv.org/abs/2612.41486v1) (Table 3) give the larger unrestricted bound HJ(7, 3) >= 50,394, from 37 times HJ(7, 2). Beating the target here does not beat that bound unless the score also passes 50,394.

## Verification Contract (`executable-verifier`, `tier1-machine`)

- **Pinned baseline:** [`data/mouhib_2026_table1.json`](data/mouhib_2026_table1.json) (SHA-256 pinned in [`data/pins.json`](data/pins.json)).
- **Verifier:** [`verify.py`](verify.py) checks exact primality of $p$, $r \mid (p - 1)$, primitivity of $g$, distinctness and mixed parity of $S$, and Condition (R) across every translate $y \in \mathbb{F}_p$.

## Quickstart

```bash
python3 -I -O papers/hales-jewett-t7-r3/verify.py --self-test
python3 scripts/check_witness.py hales-jewett-t7-r3 <candidate.json>
```
