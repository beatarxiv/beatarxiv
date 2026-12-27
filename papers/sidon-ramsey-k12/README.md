# Sidon–Ramsey number SR(12)

**168 ≤ SR(12) ≤ 182.** [Zachary Frazier’s partition](submissions/frazier_168.json)
covers 1 through 167 with one class of size 15, nine of size 14
and two of size 13. The [upper-bound benchmark](../sidon-ramsey-upper-k12/README.md)
uses published Golomb ruler counts. To improve the lower bound,
partition **1 through 168** into at most 12 Sidon sets.

## What counts

A Sidon set has distinct sums of unordered pairs, allowing a number
to be used twice in a pair. For example, 1, 2 and 3 cannot share a
colour since 1 + 3 = 2 + 2. Two different colours may have the same
sum. SR(12) is the smallest positive length for which such a partition
is impossible. Restricting a partition to any shorter prefix gives a
partition after dropping empty parts. Thus partitioning an interval
of length N starting at 1 scores N+1.

The ruler formulation asks for distinct positive differences within
each row. A repeated difference a − b = c − d gives a + d = b + c.
Conversely, two distinct unordered pairs with equal sums can be
written a + d = b + c with a > b and c > d. This includes the case
b = c. Hence the disjoint rows of rulers certify the same condition.

## Sources

* [Roldán-Pensado, Raggi and Garibay, Theorem 1.1 and Table 1](https://arxiv.org/abs/2611.41715v2)
  give 155 ≤ SR(12) ≤ 185. The [pinned example](data/baseline.json)
  takes only the groups at `12.parts` from the
  [authors' data](https://github.com/mraggi/sidon-ramsey-verification/blob/7149da04e11fa32d560aa5ab83647e19097e22d1/lower_partitions.json). Its MIT notice is below.
* [Zehui Shao, H. Abdollahzadeh Ahangar and Yongsheng Rao](https://doi.org/10.5281/zenodo.25508474)
  published the accompanying data for *The regularity threshold for
  disjoint Golomb rulers* on 22 December 2026. In `DGR_Zenodo.zip`,
  the block headed `12 13` in `rulers.txt` gives 12 disjoint rows
  of 13 integers. These cover exactly [1, 156]. The record preserves
  the rows and their order, converted to JSON under
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
* [Zachary Frazier, 27 December 2026](https://doi.org/10.5281/zenodo.25693809), release v4.
  In `code_release.tar.zst`, read `projects/sidon-ramsey/scripts/witness/`
  under `code_release/`, file `found_n167_k12.txt`. The JSON preserves
  every integer and the order of the rows. The conversion omits comments
  and changes the delimiters. Data under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
  The checker tests 1,247 unordered pair sums, including doubles.

## Run the check

From the repository root, use

```sh
python3 -I -O papers/sidon-ramsey-k12/verify.py --self-test
python3 scripts/check_witness.py --valid-only sidon-ramsey-k12 papers/sidon-ramsey-k12/submissions/shao_ahangar_rao_157.json
python3 scripts/check_witness.py --valid-only sidon-ramsey-k12 papers/sidon-ramsey-k12/submissions/frazier_168.json
python3 scripts/check_witness.py sidon-ramsey-k12 candidate.json
```

The JSON object has one key, `parts`, a list of one to 12 nonempty
lists of integers. Every number 1 through N must occur exactly once.
The verifier checks every within-part sum including doubles. The
16 KiB input limit leaves room for a compact witness. Even 512
points would force a part with at least 43 members, needing
903 distinct positive differences among 511 possibilities.
The 512-point cap therefore loses no valid partition.

## MIT notice for the pinned example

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
