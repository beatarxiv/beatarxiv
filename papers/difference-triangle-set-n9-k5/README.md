# Can nine six-mark rulers fit in scope 139?

**The minimum scope is 139 or 140.** [Pau Garcia-Milà, version 1.1, §3](https://doi.org/10.5281/zenodo.25544649) gives [nine rulers of scope 140](data/garcia_mila_2026_n9_k5_s140.json). A valid construction at 139 would settle this case.

## What to find

Start each ruler at 0 and add five strictly increasing positive integer marks. Take the 15 positive differences between pairs of marks on each ruler. All 135 differences must be distinct across the nine rulers. The largest mark is the scope.

For the published construction, the differences cover 1 through 140 except 76, 95, 100, 102 and 105. At 139 only four values can be missing. The verifier accepts any placement of the four missing values.

## Why 138 cannot work

Suppose all 135 distances fit in 1 through 138. Let $H$ be the three unused distances. For $x=\pi/192$, sum the squared lengths of the nine complex sums, one for each ruler $A$. Expanding by differences gives

$$
0 \leq \sum_A\left|\sum_{a\in A} e^{2iax}\right|^2
=54+2\sum_{d=1}^{138}\cos(2dx)-2\sum_{h\in H}\cos(2hx)
\leq 59-\frac{\cos(11x)}{\sin x}.
$$

The last step uses $277x=3\pi/2-11x$. For $b=22/(7\cdot192)>x$,

$$
\cos(11x)-59\sin x > 1-(11b)^2/2-59b = 16271/903168 > 0.
$$

This contradicts the nonnegative sum of squares. The argument specializes Garcia-Milà’s §§2–3, based on [Ma and Yi, equations (3)–(5)](https://arxiv.org/abs/2608.13739v1).

## Check a candidate

Use a JSON object with a `rows` array. Each of the nine rows lists just the five marks **after** 0. The first published row is `[15, 52, 84, 118, 135]`. The verifier reconstructs each zero and checks all pairs using integer arithmetic. Optional string fields are `source`, `url` and `notes`.

From the repository root run

```sh
p=papers/difference-triangle-set-n9-k5
python3 -I -O "$p/verify.py" --self-test
python3 -I -O "$p/verify.py" --check-baseline "$p/data/garcia_mila_2026_n9_k5_s140.json"
python3 scripts/check_witness.py difference-triangle-set-n9-k5 candidate.json
```

## Sources

[Shehadeh, Kingsford and Kschischang, Table I and Appendix A](https://arxiv.org/abs/2502.19517v2) gave scope 145. The title of [Garcia-Milà’s paper](https://doi.org/10.5281/zenodo.25544649) refers to the cases with seven and eight rulers. Page 2 gives the nine-ruler case. Section 4 explains how the author chose the outer marks using [Liu’s partition on page 6](https://doi.org/10.5281/zenodo.22079671).

The pinned witness adapts Pau Garcia-Milà’s `Six-mark-rulers/140-1199.txt` from version 1.1, published 22 December 2026 under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We omitted the nine initial zeros and converted the text to JSON. The verifier adapts the [seven-ruler verifier](../difference-triangle-set-n7-k5/verify.py).
