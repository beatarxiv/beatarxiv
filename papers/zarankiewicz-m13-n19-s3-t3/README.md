# Zarankiewicz Number `z(13, 19; 3, 3)`

- **Source:** Abhishek Saurabh, *Five improved lower bounds for Zarankiewicz numbers $z(m,n;3,3)$*, [arXiv:2608.26603](https://arxiv.org/abs/2608.26603) (2026-08-27).
- **Problem:** Maximize the number of `1`-entries in a `13 × 19` binary matrix containing no `3 × 3` all-ones submatrix (`K_{3,3}`-free bipartite graph on `13 + 19` vertices).
- **Pinned baseline:** `118` (`data/saurabh_2026_z_13_19_118.json`, from the arXiv ancillary `witnesses.json`).
- **Current verified record (Lane 2):** `120` (`submissions/fedorenko_120.json`, from Oleg Fedorenko, [aiXiv:2610.02726](https://aixiv.online/abs/2610.02726) / [DOI `10.5281/zenodo.23637633`](https://doi.org/10.5281/zenodo.23637633), CC-BY-4.0, 2026-10-25). Earlier, deleting 3 size-6 columns from Koyar Afrasyab's `13 × 22` 137-edge matrix ([arXiv:2608.08154](https://arxiv.org/abs/2608.08154) Appendix B) already yielded `119`.
- **Known upper bound:** `125` (compiled in [arXiv:2605.01120](https://arxiv.org/abs/2605.01120)). Fedorenko ([aiXiv:2610.02726](https://aixiv.online/abs/2610.02726)) additionally reports a computer-assisted upper-bound proof of `z(13, 19; 3, 3) = 120` (with 577 GB of sub-cube DRAT/LRAT proofs available on request); BeatArXiv has verified the `120` lower-bound witness locally and leaves the benchmark open pending independent upper-bound replay.
- **Next target:** `>= 121`.

## Verification

```bash
python3 -I -O papers/zarankiewicz-m13-n19-s3-t3/verify.py --self-test
python3 scripts/check_witness.py zarankiewicz-m13-n19-s3-t3 <candidate.json>
```
