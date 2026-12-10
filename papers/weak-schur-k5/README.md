# Weak Schur number WS(5)

- **Source:** R. Vicenzi et al., *FunSearch and Structured SAT Search for Weak Schur Partitions*, [arXiv:2611.22032](https://arxiv.org/abs/2611.22032), Section 6, Proposition 1: a certificate partitions [1, 207] into five weakly sum-free classes, so WS(5) >= 207. The paper gives 196 (Eliahou et al., 2012) as the previous published bound.
- **Problem:** Maximize n such that {1, ..., n} splits into five sets, none containing x < y together with x + y. A set may contain x and 2x.
- **Pinned baseline:** n = 207 (`data/rowley_2025_ws5_207.json`). This is F. Rowley's partition from his comment of 2025-08-29 on [OEIS A072842](https://oeis.org/A072842), which first showed 207 and predates the paper. The file was copied from the [Leaps in Bounds](https://github.com/daniel-munro/leaps-in-bounds) registry at commit `423c792` (MIT License, Copyright (c) 2025 Daniel Munro) and matches the OEIS comment term by term. The paper's own certificate is a different partition and is not pinned.
- **Next target:** n = 208.
- **Upper bound:** WS(5) <= 1630 from WS(n) <= floor(n! n e). The Leaps in Bounds registry lists a Lean-checked 650 from a 2026 preprint, which was not re-checked here.

The verifier uses the witness format of `schur-k6` with the weak condition: it checks that the five lists partition {1, ..., n} and that no list contains two distinct numbers and their sum. All arithmetic is exact. No number can be appended to the pinned partition in any class, so a longer partition has to differ inside.

## Verification

```bash
python3 -I -O papers/weak-schur-k5/verify.py --self-test
python3 scripts/check_witness.py weak-schur-k5 <candidate.json>
```
