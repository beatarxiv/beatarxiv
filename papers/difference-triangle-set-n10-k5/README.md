# Six marks on 10 rulers

**How small can the scope be?** The lower bound below is 155. See [the live benchmark](https://beatarxiv.org/problems/difference-triangle-set-n10-k5/) or the `bound` object in [paper.json](paper.json) for the current record and target.

Give each ruler six strictly increasing integer marks starting at zero. Within each ruler take every positive difference of two marks. All 150 distances must be distinct across the entire collection. Minimize the largest mark.

## Check a construction

The [published example](data/fly_ctrl_n10_k5_s161.json) reaches 161. The [improved construction](submissions/queelius_n10_k5.json) reaches 159 with total length 1500. The score uses only the largest mark.

Write a JSON object with a `rows` array of 10 rows. Each row contains the five positive marks. Leave out the initial zero. Optional string fields are `source`, `url` and `notes`. From the repository root run

```sh
p=papers/difference-triangle-set-n10-k5
python3 -I -O "$p/verify.py" --self-test
python3 -I -O "$p/verify.py" --check-baseline "$p/data/fly_ctrl_n10_k5_s161.json"
python3 scripts/check_witness.py difference-triangle-set-n10-k5 candidate.json
```

## Construction

The search fixed four exterior marks $0,a,d-b,d$ on each ruler. Across the rulers, the four distances $d,d-a,d-b,d-a-b$ fill 120 through 159. The two outer gaps on each ruler collectively cover the integers 1 through 20. The search enumerated pairs of interior marks and used belief propagation to order the choices in a search for disjoint distance sets. A separate check formed all sums of consecutive gaps. These restrictions apply only to the search. The verifier accepts any valid construction.

## Lower bound

Suppose all distances fit in 1 through 154, leaving 4 unused. Put $x=\pi/216$. Expanding the sum of squared magnitudes over the rulers $A$ and allowing each unused distance to contribute at most two gives

$$
0 \le \sum_A \left|\sum_{a\in A} e^{2iax}\right|^2
\le 67+\frac{\sin(309x)}{\sin x}
= 67-\frac{\cos(15x)}{\sin x}.
$$

For $b=22/(7\cdot216)>x$, the inequality $\cos(15x)-67\sin x > 1-(15b)^2/2-67b=167/127008>0$ contradicts the display. This is the argument of [Garcia-Milà, §3](https://doi.org/10.5281/zenodo.25544649). The underlying trigonometric identity is in [Ma and Yi, equations (3)–(5)](https://arxiv.org/abs/2608.13739v1).

## Prior work and credit

[Ten upper bounds for difference triangle sets](https://aixiv.online/abs/2612.07819), Table 1 and Appendix A, improved the earlier [Shehadeh, Kingsford and Kschischang table](https://arxiv.org/abs/2502.19517v2). Pengfei Lian organized the project and GPT-6.3 Astra Persistent developed the published constructions. See the [contribution statement](https://github.com/fly-ctrl/difference-triangle-bounds/blob/v1.0.0/DISCLOSURE.md). The exterior construction uses [Liu’s partition on page 6](https://doi.org/10.5281/zenodo.22079671).

The [v1.0.0 certificate](https://github.com/fly-ctrl/difference-triangle-bounds/blob/v1.0.0/finite/rulers/n10-k5.txt) was released on 19 December 2026 under [CC0 1.0](https://github.com/fly-ctrl/difference-triangle-bounds/blob/v1.0.0/LICENSE.md). Its SHA-256 is `15d387628c33a1c8e0a96f727ffa0b8d53a741e1c7b3c1422a114ef4cc19db2d`. We omitted the count and the leading zeros and converted the text to JSON. The standalone verifier adapts the [seven-ruler checker](../difference-triangle-set-n7-k5/verify.py).
