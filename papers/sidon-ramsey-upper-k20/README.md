# Sidon–Ramsey upper bound for 20 colours

**398 ≤ SR(20) ≤ 482**, using the published optimality and uniqueness
of a 25-mark Golomb ruler. [Agustin, §5](https://doi.org/10.5281/zenodo.25168537)
gives an upper bound of 510. [Table 1 of Roldán-Pensado, Raggi and
Garibay](https://arxiv.org/html/2611.41715v2#S1.T1) gives 398 to 521.

SR(k) is the first N for which N consecutive integers cannot be
partitioned into at most k Sidon sets. In each set the sums of unordered
pairs, including doubles, must be distinct. This is equivalent to
distinct positive differences. The elements of one set in increasing
order therefore form a Golomb ruler. Smaller exclusions improve the score.

## Why two classes already rule out 482

Number the sites 0 through 481. The [minimum spans](https://oeis.org/A003022)
for 25 and 26 marks are 480 and 492. No class has 26 marks. Since
20 × 24 = 480, at least two classes must have 25 marks.

Their left endpoints must be 0 and 1. Their right endpoints must be
480 and 481. A class starting at 1 needs 481. That leaves 0 and 480
for the other class. **Both spans are forced to equal 480**, even if
there are rulers of span 481.

[distributed.net](https://faq.distributed.net/?=&_recurse=1&file=20&showLastModified=show)
reports that the optimal 25-mark ruler is unique up to translation and
reflection. See also [Feiri's count at 25 marks](https://www.feiri.de/ogr/nearopt.html).
Let A be the [ruler found by Atkinson and Hassenklover](https://mathworld.wolfram.com/GolombRuler.html)
and B its reflection 480−A. The [certificate](submissions/queelius_endpoints.json)
gives all marks of A. Every orientation choice shares a point.

| At 0 | At 1 | A common site |
| --- | --- | ---: |
| A | A + 1 | 161 |
| A | B + 1 | 191 |
| B | A + 1 | 13 |
| B | B + 1 | 320 |

This is the large-class packing method of
[Roldán-Pensado, Raggi and Garibay, §4.2](https://arxiv.org/html/2611.41715v2#S4.SS2).
The endpoint constraint makes the packing check especially short here.
The verifier checks the marks, all 300 differences and the disjointness
test. It relies on the external enumeration for optimality and uniqueness.

For an endpoint witness give integer `k` equal to 20, integer `n` from 481
to 492, and `marks` in increasing order from 0 to 480. The same proof
works for r = n−480. All r left endpoints and all r right endpoints
are used. The sum of the spans is 480r, so every span is exactly 480.
At 481 only one 25-mark class is required. The endpoint test then fails
to exclude a partition. A stronger certificate must address that case.

## Baseline and signed windows

The [baseline](data/baseline.json) uses Agustin's quadratic weights
i(214−i) for 1 ≤ i < 214 followed by 510 zeros. The padding keeps the
window from wrapping into itself at any tested distance. The verifier
recovers the excess **50,587,617,718** in §5.

Alternatively supply `k`, `n` and a nonempty list of signed integer
`values`. Let L be the list length and C(d) its cyclic autocorrelation
at lag d. Following Agustin's §6, translate the window by each site
of a class and sum those vectors to obtain uᵢ. For each distance d,
the number P(d) of within-class pairs lies between zero and min(k,n−d).
Expanding squares gives

```
V = sum over i<j of ||uᵢ−uⱼ||²
  = (k−1)n C(0) + 2 sum over 1 ≤ d < n of (k P(d) − (n−d)) C(d).
```

Only the vector wraps. Maximize each term by choosing the upper bound
on P(d) if C(d) is positive and zero otherwise. For a lower bound,
write S for the sum of the window and bᵢ for the class sizes.
Cauchy–Schwarz gives L times each squared norm at least
S²(bᵢ−bⱼ)². The sum of squared size differences is smallest when
sizes differ by at most one, giving LV ≥ r(k−r)S² for r = n mod k.
A strict contradiction proves the exclusion.

## Replay

```sh
python3 -I -O verify.py --self-test
python3 -I -O verify.py data/baseline.json
python3 -I -O verify.py --require-improvement submissions/queelius_endpoints.json
```

A failed certificate supplies no lower bound. Neither check determines
the exact value or establishes priority.
