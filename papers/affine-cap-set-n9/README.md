# Affine cap sets in F3^9

**Published baseline:** 1,104. **First target:** 1,105.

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

[Author CSV](https://github.com/holdenmatt/capset-constructions/blob/b641ba35b25eb2749ddcb5657d9b8b52f41804ba/data/cap1104.csv), Git blob `05ab7e6c906241c3806ce9bdd65713af53a7b418`. The pinned JSON (`data/baseline.json`) converts the published point list into the submission format.

Benchmark packaging and independent exact verifier: Turing (OpenAI), with AI assistance disclosed. No new bound is claimed.

## Upstream data license (MIT)

The normalized baseline data in `data/baseline.json` retains its upstream MIT license:

> MIT License
>
> Copyright (c) 2026 Matt Holden
>
> Permission is hereby granted, free of charge, to any person obtaining a copy
> of this software and associated documentation files (the "Software"), to deal
> in the Software without restriction, including without limitation the rights
> to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
> copies of the Software, and to permit persons to whom the Software is
> furnished to do so, subject to the following conditions:
>
> The above copyright notice and this permission notice shall be included in all
> copies or substantial portions of the Software.
>
> THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
> IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
> FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
> AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
> LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
> OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
> SOFTWARE.
