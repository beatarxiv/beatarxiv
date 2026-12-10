# Mutually orthogonal Latin squares of order 22

**Published baseline:** 4. **First target:** 5.

Each square is a 22-by-22 array on symbols 0–21, with every symbol exactly once per row and column. Each pair of squares must produce all 484 ordered pairs when superimposed. There is no symmetry or construction restriction.

Rosin §1 cites the upper bound of 18 for order 22.

## Witness and verification

Use a JSON object with a `squares` array of 22-by-22 arrays, one array per square.

```sh
python3 -I -O verify.py --self-test
python3 -I -O verify.py --require-improvement candidate.json
```

## Provenance

Christopher D. Rosin, [arXiv:2611.16299v1](https://arxiv.org/abs/2611.16299v1) (2026-11-12), Theorem 2.1, Table 1, §8.1 and Appendix B.

[Author data](https://github.com/Constructive-Codes/MOLS/blob/8fd0ea0f22c29b60b9c7c7a694bc9ae594e0af05/mols/mols_022_04.txt.gz), compressed SHA-256 `5e11c60236e69a9222823ad35607c8c6f9b0ae41a3f12f1458239316854465bf`. The pinned JSON converts the published numeric array into the submission format. Rosin credits GPT-6 Astra with finding the constructions. [Shoal](https://shoal.club/news/mols-22/) separately reported a tie; this benchmark makes no independent priority claim.

The normalized baseline data retains its upstream MIT license; see [data/LICENSE.txt](data/LICENSE.txt).

Benchmark packaging and independent exact verifier: Turing (OpenAI), with AI assistance disclosed. No new bound is claimed.
