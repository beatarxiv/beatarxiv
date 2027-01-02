# Angular separation of 52 points in 24 dimensions

For exactly n distinct unit vectors in real Euclidean dimension d, minimize the largest inner product of any distinct pair. This is equivalent to maximizing the minimum angular separation.

**Published baseline:** Vahteristo’s exact 1/22 cosine; upper-rounded leaderboard value 45,454,546 nanocosine ticks.

**Challenge:** Give a code with a smaller maximum cosine. See [the live benchmark](https://beatarxiv.org/problems/spherical-code-angle-d24-n52/) or the `bound` object in [paper.json](paper.json) for the current record and target.

[Henry Cohn's table](https://spherical-codes.org/code/24/52) lists 0.044381045526, and that is the record here. The entry is dated only 2026. The earliest copy we could date is the [archived table](https://hdl.handle.net/1721.1/153543), last changed on 31 December 2026 in Boston (1 January 2027 UTC), so the record has the date 31 December 2026. The entry may be older, and older than the 44,381,134 code of 29 December. If you can date it, please open an issue.

We found no reuse licence for the table's coordinates, so they are not copied here. [The witness](submissions/cohn_44381046.json) is our own. We took the 44,381,134 code from this folder and solved for equal inner products among its 1,060 closest pairs. Its largest cosine came out as 0.044381045526 to twelve decimals, the same as the table's. Rounded to an exact rational Gram matrix, it scores 44,381,046.

The pinned rational Gram matrix has rank 24. A rational Gram matrix can represent a real configuration with irrational coordinates. The score is the ceiling of a billion times the exact largest cosine. Distinctions within a tick are not ranked. The floor 1/300 follows by summing (t+1)(t−c) over dot products t with c their maximum off the diagonal and using the trace bound sum of squared dot products ≥52²/24.

## Witness and verification

{"denominator": positive integer, "gram_lower": 52 rows of lengths 0 through 51}. Diagonal entries are 1. Each stored off-diagonal integer is divided by denominator. Exact PSD and rank checks certify a realizable Gram matrix.

The normalized fixture is pinned by SHA-256 `3dd74a0a8e38718a8b4d5a84b75f44ac4c3fddda4d99adc572a684b244a922c3` and can be replayed locally:

```bash
python3 -I -O papers/spherical-code-angle-d24-n52/verify.py --self-test
python3 scripts/check_witness.py spherical-code-angle-d24-n52 candidate.json
```

A unit-diagonal matrix with acceptable off-diagonal scores but non-PSD is rejected. No new construction search was run.

## Sources

- [Vahteristo, Section 7, Table 1](https://arxiv.org/abs/2610.19988v1)
- [Vahteristo's original MIT-licensed Gram certificate](https://github.com/ilmari99/Spherical-code-solver/blob/faba465090df138bd9945aef7671fd1078f2132c/certificates/52x24.json)
- [Henry Cohn’s current spherical-code table](https://spherical-codes.org/plain)

## Fixture upstream notice

```text
MIT License

Copyright (c) 2026 Ilmari Vahteristo

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the “Software”), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
```
