# Hales–Jewett Lower Bounds via Generalized Rabung Colourings

## Problem Statement

By Theorem 2 and Proposition 3 of Younes Mouhib ([`arXiv:2611.22205`](https://arxiv.org/abs/2611.22205), 17 November 2026), generalizing Rabung's (1979) power-residue colouring from arithmetic progressions to arbitrary subsets $S \subset \mathbb{F}_p$:

Let $p$ be prime with $r \mid (p - 1)$, $g$ a primitive root modulo $p$, and $\chi(x) = \mathrm{ind}_g(x) \bmod r$ for $x \in \mathbb{F}_p^*$. If a $t$-element subset $S = \{s_1, \dots, s_t\} \subset \mathbb{F}_p$ ($t \ge 3$) contains integer weights of both parities (for example $0, 1 \in S$) and satisfies **Condition (R)**:
$$\forall\, y \in \mathbb{F}_p, \quad \bigl|\{\chi(y + s \bmod p) : s \in S,\; y + s \not\equiv 0 \pmod p\}\bigr| \ge 2,$$
then the explicit period-$2p$ one-weight colouring of $[t]^p$ has **no monochromatic combinatorial line**, proving:
$$\mathrm{HJ}(t, r) \ge p + 1 \qquad\text{and}\qquad \kappa_{\mathrm{ow}}(t, r) \ge p - 1.$$

## Verified Improvements Over `arXiv:2611.22205` Table 1

Using doubled-bitset prefix elimination (A)–(C) coupled with coordinate-descent prefix minimization (`submissions/queelius_2026_rabung_improvements.json`), we independently verified **9 strict improvements** over Table 1 of `arXiv:2611.22205` (all checked exhaustively over every translate $y \in \mathbb{F}_p$, 207,627 translates total):

| $(t, r)$ | `arXiv:2611.22205` ($\mathrm{HJ} \ge$) | **Verified New Bound ($\mathrm{HJ} \ge$)** | **Gain** | New Prime $p$ | Primitive Root $g$ |
|---|---:|---:|---:|---:|---:|
| $(6, 3)$ | $6{,}200$ | **$6{,}692$** | $+492$ | `6691` | `2` |
| $(6, 4)$ | $31{,}470$ | **$31{,}478$** | $+8$ | `31477` | `6` |
| $(7, 2)$ | $1{,}362$ | **$1{,}368$** | $+6$ | `1367` | `5` |
| $(7, 3)$ | $19{,}844$ | **$22{,}370$** | $+2{,}526$ | `22369` | `11` |
| $(8, 2)$ | $3{,}360$ | **$3{,}362$** | $+2$ | `3361` | `22` |
| $(8, 3)$ | $62{,}402$ | **$73{,}328$** | $+10{,}926$ | `73327` | `3` |
| $(9, 2)$ | $7{,}284$ | **$9{,}222$** | $+1{,}938$ | `9221` | `2` |
| $(10, 2)$ | $15{,}662$ | **$19{,}584$** | $+3{,}922$ | `19583` | `5` |
| $(11, 2)$ | $32{,}174$ | **$40{,}232$** | $+8{,}058$ | `40231` | `3` |

*(Each row also improves the one-weight bracket ceiling to $\kappa_{\mathrm{ow}}(t, r) \ge p - 1$.)*

### 2026-12-10: Multiplicative Subgroup Improvements (`submissions/queelius_2026_rabung_sym_improvements.json`)

Using an exhaustive 2-coset multiplicative subgroup search $S = Z \cup H \cup bH$ over $\mathbb{F}_p^*$ (where $H \le \mathbb{F}_p^*$ is a subgroup of order $m$ and $Z \subseteq \{0\}$), we independently verified **7 further strict improvements** across 335,621 translates, including the first beat on $(5, 6)$ and pushing the scored $(8, 3)$ row to $\mathrm{HJ}(8, 3) \ge 118{,}298$:

| $(t, r)$ | Previous Best ($\mathrm{HJ} \ge$) | **Verified New Bound ($\mathrm{HJ} \ge$)** | **Gain** | New Prime $p$ | Primitive Root $g$ |
|---|---:|---:|---:|---:|---:|
| $(5, 6)$ | $34{,}034$ | **$44{,}972$** | $+10{,}938$ | `44971` | `3` |
| $(6, 4)$ | $31{,}478$ | **$36{,}278$** | $+4{,}800$ | `36277` | `2` |
| $(7, 3)$ | $22{,}370$ | **$31{,}334$** | $+8{,}964$ | `31333` | `5` |
| $(8, 3)$ | $73{,}328$ | **$118{,}298$** | $+44{,}970$ | `118297` | `10` |
| $(9, 2)$ | $9{,}222$ | **$11{,}822$** | $+2{,}600$ | `11821` | `2` |
| $(10, 2)$ | $19{,}584$ | **$29{,}312$** | $+9{,}728$ | `29311` | `3` |
| $(11, 2)$ | $40{,}232$ | **$63{,}612$** | $+23{,}380$ | `63611` | `2` |

## Open Frontier

This benchmark specifically scores row `(8, 3)` (`--row 8,3`), where every prime $p > 3$ with $3 \mid (p - 1)$ satisfies $p \equiv 1 \pmod 6$. The current verified record is $\mathrm{HJ}(8, 3) \ge 118{,}298$ ($p = 118{,}297$), so the next candidate threshold is $\mathrm{HJ}(8, 3) \ge 118{,}304$ ($p \ge 118{,}303$). Other $t \ge 5$ rows from Table 1 remain open as separate problem instances.

## Verification Contract (`executable-verifier`, `tier1-machine`)

- **Pinned baseline:** [`data/mouhib_2026_table1.json`](data/mouhib_2026_table1.json) (all 19 certificates from `arXiv:2611.22205` Table 1, SHA-256 pinned in [`data/pins.json`](data/pins.json)).
- **Verified improvements:** [`submissions/queelius_2026_rabung_improvements.json`](submissions/queelius_2026_rabung_improvements.json).
- **Verifier:** [`verify.py`](verify.py) checks exact primality of $p$, $r \mid (p-1)$, primitivity of $g$, distinctness and mixed parity of $S$, and Condition (R) across all $p$ translates.

## Quickstart

```bash
python3 -I -O papers/hales-jewett-t8-r3/verify.py --self-test
python3 scripts/check_witness.py --valid-only hales-jewett-t8-r3 papers/hales-jewett-t8-r3/submissions/queelius_2026_rabung_sym_improvements.json
python3 scripts/check_witness.py hales-jewett-t8-r3 <candidate.json>
```

## References

- Y. Mouhib (2026), *More lower bounds for Hales–Jewett and van der Waerden numbers*, [`arXiv:2611.22205`](https://arxiv.org/abs/2611.22205).
- A. R. Towell (2026), *Nine Verified Lower-Bound Improvements for Hales–Jewett Numbers via Generalized Rabung Colourings* (v1.0.0), Zenodo DOI [`10.5281/zenodo.24981035`](https://doi.org/10.5281/zenodo.24981035) (concept DOI [`10.5281/zenodo.24981034`](https://doi.org/10.5281/zenodo.24981034); indexed in [`queelius/research-records`](https://queelius.github.io/research-records/)).
- J. R. Rabung (1979), *Some uses of the Euclidean algorithm in computing van der Waerden numbers*, Math. Comp. 33(145):289–299.
