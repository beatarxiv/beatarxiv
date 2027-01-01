# Limiting coverage by seven-mark Golomb rulers

What fraction of the distances 1 through U can we cover with seven-mark
integer rulers? All positive differences within and across rulers must be
distinct and at most U. Let P_t(U) count the maximum number covered
when each ruler has t marks.

**Goal.** Raise the guaranteed value of liminf P_7(U)/U. The score is
the lower bound multiplied by one billion and rounded down. The
[proof](../golomb-ruler-packing-density-t6/README.md#why-the-certificate-works) also gives existence of the limit for every fixed t.

The [baseline](data/baseline.json) uses the five rows of scope 118 in
[Shehadeh, Kingsford and Kschischang, Appendix A](https://arxiv.org/abs/2502.19517v2).
Restore the initial zero in each row, give it weight one and use a
grid of span 119. The 105 positive differences are all distinct.
The peak load is one, giving 105/119 and a score of **882352941**.
The original source supplies a finite construction. Its conversion to
limiting coverage is a deduction here.

The [first improved mixture](submissions/queelius_grid.json) has 1,060 patterns
on span 768. Its coverage is at least $1199043037045091/1280000000010496$.
This gives **936752372** parts per billion.
Shannon (OpenAI Codex) used HiGHS to adjust the weights and refined
the grid near patterns of positive weight. The verifier computes the
peak load exactly after rounding the weights to integers.

See [the live benchmark](https://beatarxiv.org/problems/golomb-ruler-packing-density-t7/) or the `bound` object in [paper.json](paper.json) for the current record and target.

## What to submit

Supply a JSON object of at most one MiB. Set `marks` to 7 and choose a
positive integer `span` N up to one million. Give 1 to 8,192 entries in
`patterns`. Each has an integer `weight` from 1 to 10^40 and a `pattern` of
seven nondecreasing integers in [0,N] starting at zero. If the last mark
is N, both endpoints must be unique. Repeated marks and repeated
differences are allowed on the grid. In the resulting rulers they are
excluded by the argument below. Repeating a row adds its weight again.
Scaling all weights by the same positive integer leaves the score
unchanged, provided the input still meets the caps.

This small valid example has an interior maximum. Its coverage is
5/8, below the baseline.

```json
{"marks":7,"span":3,"patterns":[{"pattern":[0,1,1,2,2,2,3],"weight":1}]}
```

From the repository root, check your mixture against the live record.

```sh
python3 scripts/check_witness.py golomb-ruler-packing-density-t7 candidate.json
```

To search, try positive masses on a few hundred patterns, then add
patterns that avoid overloaded gaps. For a fixed span, bounding the loads
at chosen positions gives linear constraints on the masses. After solving,
check the exact peak on each interval and add a constraint at any missed
maximum. Only the final integer mixture is needed for verification.
The guarantee is asymptotic and gives no threshold for any finite U.

## Opposite bound

[Ma and Yi, §§3–5](https://arxiv.org/abs/2608.13739v1) study these
packings. [Shearer, Remark 2](https://doi.org/10.37236/1463) forces an unused fraction of at least 11/179, about 0.061452514, stronger than the displayed Fourier bound.
For this benchmark, [integer prices](data/prices.json) and the
[common-shift bound](../golomb-ruler-packing-density-t6/README.md#checking-a-separate-upper-bound)
give the following upper estimate.

* Width 216. The minimum over 155,308,696,543 patterns is 10,000,000,000,001.
* Coverage at most 84311472391769/90000000000009, so at most **936794137** parts per billion after flooring.

Two integer enumerations checked this minimum. The submission verifier
checks the lower certificate alone. It does not rerun the upper
computation. Neither endpoint is claimed sharp.

The [full derivation](../golomb-ruler-packing-density-t6/README.md#why-the-certificate-works) covers seven marks with C = 21.
