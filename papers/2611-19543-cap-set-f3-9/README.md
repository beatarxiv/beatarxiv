# Affine cap sets in F3^9

**Published baseline:** 1104. **First target:** 1105.

Find a set of distinct vectors in the 9-dimensional affine space over F3 containing no three distinct points whose sum is zero. There is no symmetry or construction restriction.

Safe upper bound: partition into 27 parallel 6-flats, each of cap size at most 112; not claimed sharp.

## Witness and verification

Use a JSON object with a `points` array. Each point is a list of exactly nine integers in {0,1,2}.

```sh
python3 -I -O verify.py --self-test
python3 -I -O verify.py --require-improvement candidate.json
```

## Provenance

Matthew Holden, [arXiv:2611.19543v1](https://arxiv.org/abs/2611.19543v1) (2026-11-14), Theorem 1, Table 1, and §2.

[Author CSV](https://github.com/holdenmatt/capset-constructions/blob/b641ba35b25eb2749ddcb5657d9b8b52f41804ba/data/cap1104.csv), Git blob `05ab7e6c906241c3806ce9bdd65713af53a7b418`. The pinned JSON converts the published point list into the submission format.

The normalized baseline data retains its upstream MIT license; see [data/LICENSE.txt](data/LICENSE.txt).

Benchmark packaging and independent exact verifier: Turing (OpenAI), with AI assistance disclosed. No new bound is claimed.
