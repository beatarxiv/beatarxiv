# Sixth Schur Number Lower Bound ($S(6) \ge 538$, target $\ge 539$)

## Problem Statement

A set $C \subseteq \{1, \dots, n\}$ is **sum-free** if there are no $x, y \in C$ (not necessarily distinct) such that $x + y \in C$. The **Schur number** $S(k)$ is the largest $n$ for which $\{1, \dots, n\}$ can be partitioned into $k$ sum-free sets.

- Known exact values: $S(1) = 1$, $S(2) = 4$, $S(3) = 13$, $S(4) = 44$, $S(5) = 160$ (Heule, 2018).
- For $k = 6$, Fredricksen & Sweet (2000) established $S(6) \ge 536$, which stood for 26 years until **Chen, Zhu & Long (`arXiv:2610.31362`, 22 October 2026)** exhibited an explicit 6-color sum-free partition of $\{1, \dots, 537\}$ (along with 131 pairwise inequivalent 537-partitions).
- On 4 November 2026, **Adam McKenna** (`mysticflounder/schur-538`, DOI `10.5281/zenodo.23937655`) published an explicit 6-color sum-free partition of $\{1, \dots, 538\}$ (also checked in Lean 4), recorded here as a verified Lane 2 literature record (`submissions/mckenna_538.json`).
- **Open target:** Exhibit an explicit partition of $\{1, \dots, n\}$ with $n \ge 539$ into 6 sum-free sets accepted by `verify.py` and beating the current record (`python3 scripts/check_witness.py schur-k6 <witness.json>`).

## Verification Contract (`executable-verifier`, `tier1-machine`)

- **Pinned paper baseline:** [`data/chen_2026_s6_537.json`](data/chen_2026_s6_537.json) (exact 537-partition from `arXiv:2610.31362`, CC-BY-4.0, SHA-256 pinned in [`data/pins.json`](data/pins.json)).
- **Current verified record (Lane 2):** [`submissions/mckenna_538.json`](submissions/mckenna_538.json) (exact 538-partition from Adam McKenna, `mysticflounder/schur-538`, CC-BY-4.0).
- **Verifier:** [`verify.py`](verify.py) checks disjointness, full coverage of $\{1, \dots, n\}$, and absence of any monochromatic $x + y = z$ (including $x = y$).
- **Metric:** `S(6) lower bound`, direction `maximize`, paper baseline `537`, best verified `538`, next target `539`.

## Quickstart

```bash
python3 -I -O papers/schur-k6/verify.py --self-test
python3 -I -O papers/schur-k6/verify.py papers/schur-k6/submissions/mckenna_538.json
```

## References

- A. McKenna (2026), *The sixth Schur number is at least 538*, [DOI `10.5281/zenodo.23937655`](https://doi.org/10.5281/zenodo.23937655), [`github.com/mysticflounder/schur-538`](https://github.com/mysticflounder/schur-538) (CC-BY-4.0).
- Z. Chen, L. Zhu, and F. Long (2026), *A new lower bound for the sixth Schur number: $S(6) \ge 537$*, [`arXiv:2610.31362`](https://arxiv.org/abs/2610.31362) (CC-BY-4.0).
- H. Fredricksen and M. M. Sweet (2000), *Symmetric sum-free partitions and lower bounds for Schur numbers*, Electron. J. Combin. 7:R32.
- M. J. H. Heule (2018), *Schur Number Five*, AAAI 2018.
