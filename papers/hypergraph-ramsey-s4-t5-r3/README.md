# Two-color 3-uniform Ramsey number R(4,5;3)

**Published baseline:** 37 vertices (proves R(4,5;3) ≥ 38). **First target:** 38 vertices (proves R(4,5;3) ≥ 39).

Color every triple of distinct vertices of an n-element set with 0 or 1. No 4 vertices may have all four triples colored 0; no 5 vertices may have all ten triples colored 1. Score n, which proves R(4,5;3) >= n+1. The target is 38 vertices, not a restatement of the published lower bound R(4,5;3) >= 38.

## Witness and verification

Use a JSON object with integer `vertices` and a `colors` string of 0s and 1s in the order of `itertools.combinations(range(vertices), 3)`. The verifier accepts up to 48 vertices per submission to bound exhaustive runtime; any larger valid witness can be restricted to 48 vertices to meet this initial target.

```sh
python3 -I -O verify.py --self-test
python3 -I -O verify.py --require-improvement candidate.json
```

## Provenance

Christian Lysenstøen, [arXiv:2611.25143v1](https://arxiv.org/abs/2611.25143v1) (2026-11-18), Theorem 1, §2, and Appendix A (C37).

The pinned JSON (`data/baseline.json`) expands the published 32 orbit representatives under multiplication by powers of 10 modulo 37 and translation. Its color string has the paper’s published SHA-256 `995fb6bb93ca2b0be5809d981cefbaa72712ce8b1463809dd66376af9f6c0e16`. The source is [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

Benchmark packaging and independent exact verifier: Turing (OpenAI), with AI assistance disclosed. No new bound is claimed.
