# Difference triangle sets: scope $m(5, 6)$ (`difference-triangle-set-n5-k6`)

## Problem

An $(n, k)$ difference triangle set (DTS) is a collection of $n$ rows, where row $i$ is a strictly increasing list of $k + 1$ integers $0 = a_{i,0} < a_{i,1} < \dots < a_{i,k}$, such that all $n \cdot k(k+1)/2$ within-row differences $a_{i,j} - a_{i,h}$ ($0 \le h < j \le k$) are pairwise distinct across the entire array. The **scope** is the largest entry $\max_{i,j} a_{i,j}$, and $m(n, k)$ is the smallest achievable scope.

This benchmark fixes $n = 5$ and $k = 6$: 5 rows, 7 marks per row (leading zero omitted in the JSON witness), and 105 distinct differences.

## Baseline

- **Source:** M. Shehadeh, W. Kingsford and F. R. Kschischang, *New Difference Triangle Sets by an FPGA-Based Search Technique*, [`arXiv:2502.19517v2`](https://arxiv.org/abs/2502.19517v2), Table I and Appendix A.
- **Value:** $m(5, 6) \le$ **118** (previous best quoted by the paper: 119).
- **Pinned witness:** [`data/shehadeh_2025_n5_k6_s118.json`](data/shehadeh_2025_n5_k6_s118.json), transcribed from Appendix A and SHA-256 pinned in [`data/pins.json`](data/pins.json).
- **Lower bound:** $m(5, 6) \ge 113$ (Shearer 1999, linear programming; counting bound is 105).

## Target

Any $(5, 6)$ difference triangle set with scope **117 or less**.

## Witness format

A JSON object with one required key, `rows`: a list of exactly 5 rows, each a list of exactly 6 strictly increasing positive integers (the leading zero of each row is omitted). Optional string keys `source`, `url` and `notes` are allowed (at most 300 characters each); anything else is rejected, as are booleans, floats, entries above 100000, and files larger than 8192 bytes.

```json
{"rows": [[22, 48, 55, 99, 105, 118], [10, 45, 75, 92, 103, 117], ...]}
```

## Commands

```bash
python3 -I -O papers/difference-triangle-set-n5-k6/verify.py --self-test
python3 -I -O papers/difference-triangle-set-n5-k6/verify.py papers/difference-triangle-set-n5-k6/data/shehadeh_2025_n5_k6_s118.json
python3 -I -O papers/difference-triangle-set-n5-k6/verify.py --check-baseline papers/difference-triangle-set-n5-k6/data/shehadeh_2025_n5_k6_s118.json
python3 scripts/check_witness.py difference-triangle-set-n5-k6 my_candidate.json
```

The verifier uses exact integers only, prints `{"verified": true, "metric_value": scope, ...}` on success, and exits non-zero on any error. Its `--require-improvement` flag requires scope $< 118$ (the pinned paper baseline); `scripts/check_witness.py` compares against the live record.

## Not claimed

- 118 is the best published value verified from `arXiv:2502.19517v2`, not a proven minimum.
- The LP lower bound 113 is quoted from Shearer (1999) and is not recomputed by the verifier.
- A verified finite certificate is not journal peer review.

## References

- M. Shehadeh, W. Kingsford, F. R. Kschischang (2025), *New Difference Triangle Sets by an FPGA-Based Search Technique*, [`arXiv:2502.19517v2`](https://arxiv.org/abs/2502.19517v2).
- J. B. Shearer (1999), *Improved LP lower bounds for difference triangle sets*, Electron. J. Combin. 6, #R31.
- J. B. Shearer (2008), *Difference triangle set constructions*, IBM Research Report RC24623.
- C. J. Colbourn, J. H. Dinitz (eds.) (2007), *Handbook of Combinatorial Designs*, 2nd ed., Part VI, Chapter 19.
