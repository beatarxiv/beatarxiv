# Six marks on 14 rulers

**How small can the scope be?** The lower bound below is 216. See [the live benchmark](https://beatarxiv.org/problems/difference-triangle-set-n14-k5/) or the `bound` object in [paper.json](paper.json) for the current record and target.

Give each ruler six strictly increasing integer marks starting at zero. Within each ruler take every positive difference of two marks. All 210 distances must be distinct across the entire collection. Minimize the largest mark.

## Check a construction

The [published example](data/fly_ctrl_n14_k5_s228.json) reaches 228. The [improved construction](submissions/queelius_n14_k5.json) reaches 225 with total length 2994. The score uses only the largest mark.

Write a JSON object with a `rows` array of 14 rows. Each row contains the five positive marks. Leave out the initial zero. Optional string fields are `source`, `url` and `notes`. From the repository root run

```sh
p=papers/difference-triangle-set-n14-k5
python3 -I -O "$p/verify.py" --self-test
python3 -I -O "$p/verify.py" --check-baseline "$p/data/fly_ctrl_n14_k5_s228.json"
python3 scripts/check_witness.py difference-triangle-set-n14-k5 candidate.json
```

## Construction

The search fixed four exterior marks $0,a,d-b,d$ on each ruler. Across the rulers, the four distances $d,d-a,d-b,d-a-b$ fill 170 through 225. The outer gaps are distinct but need not fill the initial interval. Here they are 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 27, 29, 39, 42, 45. The search enumerated pairs of interior marks and used belief propagation to order the choices in a search for disjoint distance sets. A separate check formed all sums of consecutive gaps. These restrictions apply only to the search. The verifier accepts any valid construction.

## Lower bound

Suppose all distances fit in 1 through 215, leaving 5 unused. Put $x=\pi/300$. Expanding the sum of squared magnitudes over the rulers $A$ and allowing each unused distance to contribute at most two gives

$$
0 \le \sum_A \left|\sum_{a\in A} e^{2iax}\right|^2
\le 93+\frac{\sin(431x)}{\sin x}
= 93-\frac{\cos(19x)}{\sin x}.
$$

For $b=22/(7\cdot300)>x$, the inequality $\cos(19x)-93\sin x > 1-(19b)^2/2-93b=13019/2205000>0$ contradicts the display. This applies [Garcia-Milà’s argument from §3](https://doi.org/10.5281/zenodo.25544649) with five unused distances. Section 3 itself treats four. The underlying trigonometric identity is in [Ma and Yi, equations (3)–(5)](https://arxiv.org/abs/2608.13739v1).

## Prior work and credit

[Ten upper bounds for difference triangle sets](https://aixiv.online/abs/2612.07819), Table 1 and Appendix A, improved the earlier [Shehadeh, Kingsford and Kschischang table](https://arxiv.org/abs/2502.19517v2). Pengfei Lian organized the project and GPT-6.3 Astra Persistent developed the published constructions. See the [contribution statement](https://github.com/fly-ctrl/difference-triangle-bounds/blob/v1.0.0/DISCLOSURE.md). The exterior construction uses [Liu’s partition on page 6](https://doi.org/10.5281/zenodo.22079671).

The [v1.0.0 certificate](https://github.com/fly-ctrl/difference-triangle-bounds/blob/v1.0.0/finite/rulers/n14-k5.txt) was released on 19 December 2026 under [CC0 1.0](https://github.com/fly-ctrl/difference-triangle-bounds/blob/v1.0.0/LICENSE.md). Its SHA-256 is `344668cc53ed4d127b7c37eb488d1991a5098e4ab37dca6d58c1397a81a0b113`. We omitted the count and the leading zeros and converted the text to JSON. The standalone verifier adapts the [seven-ruler checker](../difference-triangle-set-n7-k5/verify.py).
