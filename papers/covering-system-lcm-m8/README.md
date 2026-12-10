# Distinct Covering System Minimum LCM (`m >= 8`)

- **Source:** Jiheng Zhang, *Small-LCM Distinct Covering Systems via Segmented Local Search*, [arXiv:2611.01282](https://arxiv.org/abs/2611.01282) (2026-10-31).
- **Problem:** Minimize `L = lcm(n_1, ..., n_k)` over all finite collections of congruence classes `a_i (mod n_i)` with pairwise distinct moduli `n_i >= 8` that cover every integer.
- **Pinned baseline:** `L = 20160` (`data/zhang_2026_m8_lcm20160.json`, 77 congruence classes from the arXiv ancillary `certificate_m8_reduced.txt`).
- **Next target:** `L < 20160` (according to `arXiv:2611.01282`, exclusion computations leave only `10080` and `15120` unresolved below `20160`).

## Verification

```bash
python3 -I -O papers/covering-system-lcm-m8/verify.py --self-test
python3 scripts/check_witness.py covering-system-lcm-m8 <candidate.json>
```
