# Difference triangle sets: scope $m(7, 5)$ (`difference-triangle-set-n7-k5`)

**The minimum scope is 109.** [Pau Garcia-Milà](https://doi.org/10.5281/zenodo.25249402) gave the seven rulers on 15 December 2026. Their 105 positive differences cover 1 through 109 except 70, 78, 86 and 87. The verifier accepts [the construction](submissions/garcia_mila_109.json).

## Problem

An $(n, k)$ difference triangle set (DTS) is a collection of $n$ rows, where row $i$ is a strictly increasing list of $k + 1$ integers $0 = a_{i,0} < a_{i,1} < \dots < a_{i,k}$, such that all $n \cdot k(k+1)/2$ within-row differences $a_{i,j} - a_{i,h}$ ($0 \le h < j \le k$) are pairwise distinct across the entire array. The **scope** is the largest entry $\max_{i,j} a_{i,j}$, and $m(n, k)$ is the smallest achievable scope.

This benchmark fixes $n = 7$ and $k = 5$: 7 rows, 6 marks per row (leading zero omitted in the JSON witness), and 105 distinct differences.

## Baseline

- **Source:** M. Shehadeh, W. Kingsford and F. R. Kschischang, *New Difference Triangle Sets by an FPGA-Based Search Technique*, [`arXiv:2502.19517v2`](https://arxiv.org/abs/2502.19517v2), Table I and Appendix A.
- **Value:** $m(7, 5) \le$ **112** (previous best quoted by the paper: 113).
- **Pinned witness:** [`data/shehadeh_2025_n7_k5_s112.json`](data/shehadeh_2025_n7_k5_s112.json), transcribed from Appendix A and SHA-256 pinned in [`data/pins.json`](data/pins.json).
- Shearer’s earlier linear programming bound was 108.

## Why 108 is impossible

[Garcia-Milà, §2](https://doi.org/10.5281/zenodo.25544649) applies [Ma and Yi’s inequality](https://arxiv.org/abs/2608.13739v1). If all 105 differences fit in 1 through 108, three distances are absent. Put x = π/152. For each ruler, sum exp(2iax) over its six marks a and take the squared modulus. Adding the seven nonnegative quantities gives at most

    42 + 2 Σ cos(2dx) + 6 = 47 − cos(11x)/sin(x),

where d runs from 1 to 108. The extra 6 allows for the three missing terms. With b = 22/(7 × 152) greater than x, the elementary estimates for cosine and sine give

    cos(11x) − 47 sin(x) > 1 − (11b)²/2 − 47b = 1319/566048 > 0.

The sum would be negative, a contradiction. This argument supplies the lower bound independently of the witness verifier.

The [v1.0 supplement](https://doi.org/10.5281/zenodo.25249402) licenses the original data under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The witness adapts Garcia-Milà’s `109-732.json` by omitting each leading zero and moving the parameters to the benchmark. The [v1.1 supplement](https://doi.org/10.5281/zenodo.25544649) has the same seven rows.

## Witness format

A JSON object with one required key, `rows`: a list of exactly 7 rows, each a list of exactly 5 strictly increasing positive integers (the leading zero of each row is omitted). Optional string keys `source`, `url` and `notes` are allowed (at most 300 characters each); anything else is rejected, as are booleans, floats, entries above 100000, and files larger than 8192 bytes.

```json
{"rows": [[11, 58, 75, 98, 112], [12, 32, 50, 103, 111], ...]}
```

## Commands

```bash
python3 -I -O papers/difference-triangle-set-n7-k5/verify.py --self-test
python3 -I -O papers/difference-triangle-set-n7-k5/verify.py papers/difference-triangle-set-n7-k5/data/shehadeh_2025_n7_k5_s112.json
python3 -I -O papers/difference-triangle-set-n7-k5/verify.py --check-baseline papers/difference-triangle-set-n7-k5/data/shehadeh_2025_n7_k5_s112.json
python3 scripts/check_witness.py --valid-only difference-triangle-set-n7-k5 papers/difference-triangle-set-n7-k5/submissions/garcia_mila_109.json
```

The verifier uses exact integers only, prints `{"verified": true, "metric_value": scope, ...}` on success, and exits non-zero on any error. Its `--require-improvement` flag requires scope $< 112$ (the pinned paper baseline); `scripts/check_witness.py` compares against the live record.

## References

- M. Shehadeh, W. Kingsford, F. R. Kschischang (2025), *New Difference Triangle Sets by an FPGA-Based Search Technique*, [`arXiv:2502.19517v2`](https://arxiv.org/abs/2502.19517v2).
- J. B. Shearer (1999), *Improved LP lower bounds for difference triangle sets*, Electron. J. Combin. 6, #R31.
- J. B. Shearer (2008), *Difference triangle set constructions*, IBM Research Report RC24623.
- C. J. Colbourn, J. H. Dinitz (eds.) (2007), *Handbook of Combinatorial Designs*, 2nd ed., Part VI, Chapter 19.
