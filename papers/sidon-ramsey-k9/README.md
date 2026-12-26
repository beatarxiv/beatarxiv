# Sidon–Ramsey number SR(9)

`SR(k)` is the least positive integer `n` such that `[1, n]` cannot be partitioned into at most `k` Sidon sets (sets with all unordered pair sums `a + b`, `a <= b`, distinct). An explicit partition of `[1, N]` into at most nine Sidon sets certifies `SR(9) >= N + 1`.

- **Paper baseline:** **103**, from a 9-Sidon partition of `[1, 102]` ([arXiv:2611.41715v2](https://arxiv.org/abs/2611.41715v2), Table 1).
- **Next target:** **104** (partition `[1, 103]` or longer into at most 9 Sidon sets).
- **Published upper bound:** **108**, proved by Yitzchak Shmalo ([10.5281/zenodo.25183403](https://doi.org/10.5281/zenodo.25183403), 14 December 2026), tightening the `SR(9) <= 109` bound of Roldán-Pensado, Raggi and Garibay.

## Witness and verification

JSON object `{"parts": [[...], ...]}` with one to nine nonempty integer lists partitioning `[1, N]`. Score is `N + 1`.

The normalized baseline SHA-256 is `1bdf887fb7f5261143cede844ab2056665903186e062179dddd8875a920aa96f`.

```sh
python3 -I -O papers/sidon-ramsey-k9/verify.py --self-test
python3 scripts/check_witness.py sidon-ramsey-k9 candidate.json
```

## Sources

- [Roldán-Pensado, Raggi and Garibay (2026), arXiv:2611.41715v2](https://arxiv.org/abs/2611.41715v2)
- [Yitzchak Shmalo (2026), Nine Sidon sets do not partition {1,...,108}](https://doi.org/10.5281/zenodo.25183403)
- [Authors' certificate `lower_partitions.json` (key `9`) at commit `6f26072`](https://github.com/mraggi/sidon-ramsey-verification/blob/6f2607208a3315d1db6bd29762575250f7f7c230/lower_partitions.json)

## Upstream witness license

The upstream witness data retains the following license and copyright notice.

```text
MIT License

Copyright (c) 2026 Edgardo Roldán, Miguel Raggi and Tania Garibay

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
