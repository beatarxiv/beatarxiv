# Kissing number in 11 dimensions

Maximize the number of real Euclidean unit vectors such that every distinct pair has inner product at most one half. These vectors are equivalent to tangency directions of congruent nonoverlapping balls around a central ball.

**Published baseline:** EinsteinArena's 604-point construction, Appendix B; exact reconstruction by Karl Baker.

**Challenge:** Exhibit at least 605 unit directions with pairwise inner product at most 1/2.

The EinsteinArena group receives discovery credit. This is Baker’s exact reconstruction, converted to coefficient pairs with no changes to directions. The opposite bound 867 is reported by U. Nyam-Osor (Zenodo 10.5281/zenodo.24218556) and not independently replayed here. The verifier normalizes directions implicitly and supports the coordinate formats below, not general algebraic fields.

## Witness and verification

Use integer direction arrays under "vectors" (optional positive per-axis integer "weights"), or arrays of [a,b] coefficient pairs for a+b√2 under "coordinates". Directions are normalized implicitly. Do not combine formats.

The normalized fixture is pinned by SHA-256 `626d5e14d35fab30a858f09dc49f949de06ca2e619f904e25ba3a95003f1f8ad` and can be replayed locally:

```bash
python3 -I -O papers/kissing-number-d11/verify.py --self-test
python3 scripts/check_witness.py kissing-number-d11 candidate.json
```

Duplicate-direction controls fail in both encodings. No new construction search was run.

## Sources

- [Bianchi, Kwon, Pappu and Zou, Appendix B](https://arxiv.org/abs/2606.10402v2)
- [Karl Baker's MIT-licensed exact reconstruction](https://github.com/karlbaker75/kissing-number-k11-604-exact-certificate/blob/f5f0f3d525b43bd3e74d2905abafea2116c7dae7/einstein604-d11-N604.json)

## Fixture upstream notice

```text
MIT License

Copyright (c) 2026 karlbaker75

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
