# Ramsey Number `R(6, 8)`

- **Source:** Fritz Cremer, *Lower bounds for Ramsey numbers: R(6,8) >= 135 and R(8,10) >= 345*, [arXiv:2610.12122](https://arxiv.org/abs/2610.12122), Theorem 1 (Section 1). Previous bound 134 (Exoo and Tatarevic 2015); upper bound 423 (Radziszowski's survey DS1, revision 18), both as quoted in the paper.
- **Problem:** Maximize `n + 1` via an explicit simple graph on `n` vertices with no `K_6` and no independent set of size 8.
- **Pinned baseline:** `R(6, 8) >= 135` (`data/cremer_r68_n134.json`, converted from `R6_8/n134-gpt-6.1-sol.txt` in the author's [repository](https://github.com/fritzcremer/ramsey-lower-bounds) at commit `9382a5e`, CC BY 4.0; the file's SHA-256 matches the value in that repository's README). The graph has 3,913 edges.
- **Next target:** `R(6, 8) >= 139` (a graph on `>= 138` vertices).

The verifier is the `ramsey-s5-t5` verifier with the clique and independent-set sizes, the baseline and the vertex cap (160) changed. It runs an exhaustive bitset clique search on the graph and on its complement, and takes well under a second on the baseline.

## Verification

```bash
python3 -I -O papers/ramsey-s6-t8/verify.py --self-test
python3 scripts/check_witness.py ramsey-s6-t8 <candidate.json>
```

## Published results

- **R(6, 8) ≥ 138**, Christopher Hamilton, 19 December 2026: [preprint and archive](https://doi.org/10.5281/zenodo.25435254), Theorem 3. `submissions/hamilton_138.json` is the 137-vertex graph `anc/witness_r68_n137.g6` (SHA-256 `e4524f73152a74856c2ff429d36c5e28be2cc6ea506e5c214ca32d4d9a3b0993`), converted from graph6 to an edge list and otherwise unchanged. License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Hamilton's [earlier preprint](https://doi.org/10.5281/zenodo.25392679) of 18 December gave 137.
- **R(6, 8) ≥ 136**, sharpbound, 17 December 2026: [#119](https://github.com/beatarxiv/beatarxiv/pull/119), then [sharpbound/math](https://github.com/sharpbound/math/blob/55e1d70b59980bb9ebcd8f6eda4f9cad16c4f79c/witnesses/ramsey_R_6_8_136.json). `submissions/sharpbound_136.json` keeps the 101-vertex core of Cremer's graph ([arXiv:2610.12122](https://arxiv.org/abs/2610.12122), CC BY 4.0). The file is an unmodified copy, licensed by sharpbound under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) ([notice](https://github.com/sharpbound/math/blob/55e1d70b59980bb9ebcd8f6eda4f9cad16c4f79c/LICENSE)). W. Mitchell found a different 135-vertex graph independently and [submitted it to Leaps in Bounds](https://github.com/daniel-munro/leaps-in-bounds/pull/577) on 18 December.
