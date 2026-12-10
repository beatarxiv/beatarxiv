# Difference triangle sets: smallest scope for n = 7, k = 5 (below 112)

## Problem

An **$(n, k)$ difference triangle set** (DTS) is a list of $n$ rows. Row $i$ is a strictly increasing list of integers

$$0 = a_{i0} < a_{i1} < \dots < a_{ik}.$$

Inside each row take every difference $a_{ij} - a_{ih}$ with $h < j$. That gives $n \cdot k(k+1)/2$ positive integers, and **all of them must be different**, across the whole array and not only inside one row. A single such row is a Golomb ruler; a DTS is a set of rulers that share no measured distance.

The **scope** is the largest entry of the array, and $m(n, k)$ is the smallest scope any $(n, k)$ DTS can have. Short scopes matter because DTSs give convolutional self-orthogonal codes and related constructions whose memory grows with the scope.

Small example with $n = 2$, $k = 2$: the rows $0, 1, 7$ and $0, 2, 5$ give the differences $1, 7, 6$ and $2, 5, 3$. All six are different, so this is a $(2, 2)$ DTS of scope 7, and in fact $m(2, 2) = 7$ (the verifier's self-test confirms this by exhaustive search).

This benchmark fixes $n = 7$ and $k = 5$: 7 rows, 6 marks per row, 105 differences.

## Baseline

- **Source:** M. Shehadeh, W. Kingsford and F. R. Kschischang, *New Difference Triangle Sets by an FPGA-Based Search Technique*, [`arXiv:2502.19517v2`](https://arxiv.org/abs/2502.19517v2), Table I ("Improved upper bounds for $m(n, k)$") and the $(7, 5)$ array in Appendix A.
- **Value:** $m(7, 5) \le$ **112**. The paper quotes the previous best as 113, from the Handbook of Combinatorial Designs and later searches.
- **Lower bound:** $m(7, 5) \ge 108$ (Shearer 1999, linear programming). The counting bound is $n \cdot k(k+1)/2 = 105$. So the true value lies between 108 and 112.

## Target

Any $(7, 5)$ difference triangle set with scope **111 or less**.

## What is pinned, and why only a hash

The paper's licence could not be read on 2026-12-10, so the paper's array is **not copied into this folder**. Instead:

- [`data/baseline.json`](data/baseline.json) records the baseline scope and the SHA-256 of the paper's array in a canonical text form.
- [`data/example_n7_k5.json`](data/example_n7_k5.json) is a valid $(7, 5)$ set made for this folder by a greedy construction (scope 278, far from a record). It shows the file format and gives the self-test something real to check.
- [`data/pins.json`](data/pins.json) pins both files.

To replay the baseline yourself: copy the $(7, 5)$ array from Appendix A of the paper (it is printed without the leading zero column), save it as `{"rows": [[...], ...]}` and run `--check-baseline`. This was done on 2026-12-10: the transcribed array matched the pinned hash, all 105 differences were distinct and the scope was 112.

## Witness format

A JSON object with one required key, `rows`: a list of exactly 7 rows, each a list of exactly 5 strictly increasing positive integers. The leading zero of each row is **left out**, as in the paper. Optional string keys `source`, `url` and `notes` are allowed; anything else is rejected, as are booleans, floats, entries above 100000 and files larger than 8192 bytes.

```json
{"rows": [[1, 3, 7, 12, 20], [10, 24, 39, 55, 73], ...]}
```

## Commands

```bash
python3 -I -O papers/difference-triangle-set-n7-k5/verify.py --self-test
python3 -I -O papers/difference-triangle-set-n7-k5/verify.py papers/difference-triangle-set-n7-k5/data/example_n7_k5.json
python3 -I -O papers/difference-triangle-set-n7-k5/verify.py --check-baseline transcribed_paper_witness.json
python3 scripts/check_witness.py difference-triangle-set-n7-k5 my_candidate.json
```

The verifier uses integers only, prints `{"verified": true, "metric_value": scope, ...}` on success and exits non-zero on any error. Its `--require-improvement` flag also requires scope $< 112$, the paper baseline; `scripts/check_witness.py` compares a candidate with the live record instead.

## Literature check (2026-12-10)

No published $(7, 5)$ difference triangle set with scope below 112 was found in:

- the arXiv listing for 2502.19517 (v2 of 2025-06-09 is the latest seen; the copy read was dated 2026-10-07);
- the two papers that cite it according to Semantic Scholar: arXiv 2505.23881 (Rosin), which lists difference triangle sets among its targets and reports no new scope, and arXiv 2602.13505, whose abstract uses existing DTSs to build quantum convolutional codes and claims no new scope;
- Shearer's IBM report RC24623 (2008), whose Table 8 gives 113 for this entry, the value the paper improves by one;
- the HorizonMath problem set on Hugging Face (copy dated 2026-10-21), whose (7,5) entry uses the paper's 112 as its baseline;
- web searches for newer difference triangle set records.

**Could not be checked:** the Handbook of Combinatorial Designs table (not online), the paper's code repository `dts-search-hdl` (did not load), and OEIS (not reachable, so not searched).

## Not claimed

- 112 is a best-known value, not a proven minimum.
- The lower bound 108 is quoted from Shearer's table and was not recomputed here.

## References

- M. Shehadeh, W. Kingsford, F. R. Kschischang (2025), *New Difference Triangle Sets by an FPGA-Based Search Technique*, [`arXiv:2502.19517`](https://arxiv.org/abs/2502.19517).
- J. B. Shearer (1999), *Improved LP lower bounds for difference triangle sets*, Electron. J. Combin. 6, #R31.
- J. B. Shearer (2008), *Difference triangle set constructions*, IBM Research Report RC24623.
- C. J. Colbourn, J. H. Dinitz (eds.) (2007), *Handbook of Combinatorial Designs*, 2nd ed., Part VI, Chapter 19.
