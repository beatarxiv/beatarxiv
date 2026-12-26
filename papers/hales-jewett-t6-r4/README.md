# Hales-Jewett Lower Bound: HJ(6, 4)

## Problem Statement

By Theorem 2 and Proposition 3 of Younes Mouhib ([`arXiv:2611.22205v1`](https://arxiv.org/abs/2611.22205v1), 17 November 2026), generalizing Rabung's (1979) power-residue colouring from arithmetic progressions to arbitrary subsets $S \subset \mathbb{F}_p$:

Let $p$ be prime with $4 \mid (p - 1)$, $g$ a primitive root modulo $p$, and $\chi(x) = \mathrm{ind}_g(x) \bmod 4$ for $x \in \mathbb{F}_p^*$. If a $6$-element subset $S = \{s_1, \dots, s_6\} \subset \mathbb{F}_p$ contains integer representatives of both parities and satisfies **Condition (R)**:
$$\forall\, y \in \mathbb{F}_p, \quad \bigl|\{\chi(y + s \bmod p) : s \in S,\; y + s \not\equiv 0 \pmod p\}\bigr| \ge 2,$$
then the period-$2p$ one-weight colouring of $[6]^p$ has no monochromatic combinatorial line, proving:
$$\mathrm{HJ}(6, 4) \ge p + 1 \qquad\text{and}\qquad \kappa_{\mathrm{ow}}(6, 4) \ge p - 1.$$

## Baseline and Frontier

- **Pinned paper baseline (`arXiv:2611.22205v1` Table 1):** `p = 31469`, `g = 2` -> `HJ(6, 4) >= 31,470`.
- **Step size:** Primes $p > 4$ with $4 \mid (p - 1)$ satisfy $p \equiv 1 \pmod{4}$, so `target_step = 4`.
- [Svyatoslav Shmidt's certificate](submissions/shmidts_2026_hj_6_4_38834.json) in [issue #137](https://github.com/beatarxiv/beatarxiv/issues/137) scored 38,834 on 19 December 2026.
- The [20 December 2026 certificate](submissions/queelius_2026_hj_6_4_46890.json) by @queelius uses three opposite pairs modulo 46,889 for a score of 46,890.

Use [the live benchmark](https://beatarxiv.org/problems/hales-jewett-t6-r4/) or the `bound` object in [paper.json](paper.json) for the current target. A single-prime certificate needs a prime `p` with `p + 1 >= next_target`. The step size enforces the congruence only. The first eligible integer may be composite.

The verifier scores single-prime generalized Rabung certificates only. [Mouhib, v2, Corollary 9](https://arxiv.org/pdf/2611.22205v2#page=7) gives 51,122 via a van der Waerden colouring. The separate [block construction](https://github.com/ysmouhib/hj-vdw-reproducibility/blob/e1d6ce3c/certificates/algebraic/polychromatic_blocks_and_blowups.json) (`R6_503`) gives 253,512. Both apply to unrestricted HJ(6, 4).

## Verification Contract (`executable-verifier`, `tier1-machine`)

- **Pinned baseline:** [`data/mouhib_2026_table1.json`](data/mouhib_2026_table1.json) (SHA-256 pinned in [`data/pins.json`](data/pins.json)).
- **Verifier:** [`verify.py`](verify.py) checks exact primality of $p$, $r \mid (p - 1)$, primitivity of $g$, distinctness and mixed parity of $S$, and Condition (R) across every translate $y \in \mathbb{F}_p$.

## Quickstart

```bash
python3 -I -O papers/hales-jewett-t6-r4/verify.py --self-test
python3 scripts/check_witness.py hales-jewett-t6-r4 <candidate.json>
```
