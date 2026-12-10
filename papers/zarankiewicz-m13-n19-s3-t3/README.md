# Zarankiewicz Number `z(13, 19; 3, 3)`

- **Source:** Abhishek Saurabh, *Five improved lower bounds for Zarankiewicz numbers $z(m,n;3,3)$*, [arXiv:2608.26603](https://arxiv.org/abs/2608.26603) (2026-08-27).
- **Problem:** Maximize the number of `1`-entries in a `13 × 19` binary matrix containing no `3 × 3` all-ones submatrix (`K_{3,3}`-free bipartite graph on `13 + 19` vertices).
- **Pinned baseline:** `118` (`data/saurabh_2026_z_13_19_118.json`, from the arXiv ancillary `witnesses.json`).
- **Known upper bound:** `125` (compiled in [arXiv:2605.01120](https://arxiv.org/abs/2605.01120)).
- **Next target:** `>= 119`.

## Verification

```bash
python3 -I -O papers/zarankiewicz-m13-n19-s3-t3/verify.py --self-test
python3 scripts/check_witness.py zarankiewicz-m13-n19-s3-t3 <candidate.json>
```
