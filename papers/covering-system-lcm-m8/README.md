# Distinct Covering System Minimum LCM (`m >= 8`)

- **Source:** Jiheng Zhang, *Small-LCM Distinct Covering Systems via Segmented Local Search*, [arXiv:2611.01282](https://arxiv.org/abs/2611.01282) (2026-10-31).
- **Problem:** Minimize `L = lcm(n_1, ..., n_k)` over all finite collections of congruence classes `a_i (mod n_i)` with pairwise distinct moduli `n_i >= 8` that cover every integer.
- **Pinned baseline:** `L = 20160` (`data/zhang_2026_m8_lcm20160.json`, 77 congruence classes from the arXiv ancillary `certificate_m8_reduced.txt`).
- **Next target:** `L = 15120`, then `L = 10080`. Section 3.2 of `arXiv:2611.01282` rules out every other value below `20160`. Those exclusions rest on Gurobi runs that we have not repeated. For `15120` and `10080` the paper found neither a covering nor a proof that there is none.

## Verification

```bash
python3 -I -O papers/covering-system-lcm-m8/verify.py --self-test
python3 scripts/check_witness.py covering-system-lcm-m8 <candidate.json>
```

## Starter search

[`starters/covering-system-lcm-m8.py`](../../starters/covering-system-lcm-m8.py) is a short Python search that reaches the record. Run it, check what it writes, then improve it. The comment at its top says what it has not tried.

```bash
python3 starters/covering-system-lcm-m8.py ../cover.json
```
