# Classical Ramsey Number `R(5, 5)`

- **Upper-bound anchor:** Vigleik Angeltveit and Brendan D. McKay, *$R(5,5) \le 46$*, [arXiv:2409.15709](https://arxiv.org/abs/2409.15709) (2024-09-24).
- **Lower-bound origin:** Geoffrey Exoo (1989) and Brendan D. McKay & Stanisław P. Radziszowski (1997), establishing `R(5, 5) >= 43` via 42-vertex `(5, 5)`-Ramsey graphs.
- **Problem:** Maximize `n + 1` (the certified lower bound on `R(5, 5)`) via an explicit simple graph on `n` vertices containing no 5-clique `K_5` and no independent set of size 5.
- **Pinned baseline:** `R(5, 5) >= 43` (`data/exoo_mckay_r55_n42.json`, 42-vertex witness from McKay's `r55_42some.g6`).
- **Known upper bound:** `R(5, 5) <= 46` ([arXiv:2409.15709](https://arxiv.org/abs/2409.15709)).
- **Next target:** `R(5, 5) >= 44` (a 43-vertex witness).

## Verification

```bash
python3 -I -O papers/ramsey-s5-t5/verify.py --self-test
python3 scripts/check_witness.py ramsey-s5-t5 <candidate.json>
```
