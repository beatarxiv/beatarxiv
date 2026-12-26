# Shortest 15-mark 1-separated real Golomb ruler

Minimize the span of n real marks such that the positive difference for each pair of marks is at least one and differences from any two different pairs are separated by at least one. Rational witnesses are accepted.

**Published baseline:** Shearer’s integer ruler of span 151, feasible for Notik’s real problem.

**Challenge:** Exhibit a real 1-separated ruler with certified span at most 150.999999999.

Shearer’s optimum is for integer marks only. This benchmark also accepts rational marks. A bound of 129 follows from the reported 14-real-mark optimum 127 by dropping one endpoint: the two end gaps are distinct, differ by at least one, and each is at least one. The score is the ceiling of one billion times exact span.

## Witness and verification

{"denominator": positive integer, "marks":[15 scaled integers beginning at 0]}. Divide by denominator to recover the exact marks; the verifier checks distances using integer numerators.

The normalized fixture is pinned by SHA-256 `11904d665994840634607e2249f1fffd6d7eba344f488faa124ae726960ae602` and can be replayed locally:

```bash
python3 -I -O papers/golomb-real-separated-n15/verify.py --self-test
python3 scripts/check_witness.py golomb-real-separated-n15 candidate.json
```

Distinct-distance and sub-unit-gap controls are rejected. No new construction search was run.

## Sources

- [Notik, real 1-separated definition and later small values](https://arxiv.org/abs/2611.22656v3)
- [Shearer, Some new optimum Golomb rulers](https://doi.org/10.1109/18.50388)
- [Kyzlasov, 14 real marks](https://doi.org/10.5281/zenodo.24817798)
