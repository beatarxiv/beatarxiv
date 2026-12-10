# Ramsey Number `R(6, 8)`

- **Source:** Fritz Cremer, *Lower bounds for Ramsey numbers: R(6,8) >= 135 and R(8,10) >= 345*, [arXiv:2610.12122](https://arxiv.org/abs/2610.12122), Theorem 1 (Section 1). Previous bound 134 (Exoo and Tatarevic 2015); upper bound 423 (Radziszowski's survey DS1, revision 18), both as quoted in the paper.
- **Problem:** Maximize `n + 1` via an explicit simple graph on `n` vertices with no `K_6` and no independent set of size 8.
- **Pinned baseline:** `R(6, 8) >= 135` (`data/cremer_r68_n134.json`, converted from `R6_8/n134-gpt-6.1-sol.txt` in the author's [repository](https://github.com/fritzcremer/ramsey-lower-bounds) at commit `9382a5e`, CC BY 4.0; the file's SHA-256 matches the value in that repository's README). The graph has 3,913 edges.
- **Next target:** `R(6, 8) >= 136` (a graph on `>= 135` vertices).

The verifier is the `ramsey-s5-t5` verifier with the clique and independent-set sizes, the baseline and the vertex cap (160) changed. It runs an exhaustive bitset clique search on the graph and on its complement, and takes well under a second on the baseline.

## Verification

```bash
python3 -I -O papers/ramsey-s6-t8/verify.py --self-test
python3 scripts/check_witness.py ramsey-s6-t8 <candidate.json>
```
