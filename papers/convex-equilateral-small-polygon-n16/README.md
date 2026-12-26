# Maximum perimeter of an equilateral diameter-one 16-gon

**Closed at 3,135,287,888.** The metric is the floor of one billion times the perimeter of a strictly convex equilateral 16-gon of diameter at most one.

[Bingane and Audet](https://arxiv.org/abs/2105.10618v4) constructed the polygon $A_{16}$. [Wang’s theorem on page 1](https://doi.org/10.5281/zenodo.25440632) proves it maximizes the perimeter, even allowing collinear boundary vertices. This includes every strictly convex polygon in the benchmark. The maximum lies between 3.135287888 and 3.135287889, so the pinned construction attains the largest possible score.

## Witness and verification

JSON with root polynomial, rational bracket, common coordinate denominator polynomial, sixteen pairs of coordinate numerator polynomials in cyclic order, and claimed score. Coefficients are listed in increasing degree order.

The normalized baseline SHA-256 is `f200d63e3828f94776d5f565e98279d696286a349fa177f1c32b6a23add536c2`.

```sh
python3 -I -O papers/convex-equilateral-small-polygon-n16/verify.py --self-test
python3 scripts/check_witness.py --valid-only convex-equilateral-small-polygon-n16 papers/convex-equilateral-small-polygon-n16/data/baseline.json
```

The verifier uses exact intervals and polynomial divisibility to certify the geometry and score of this witness. The global upper bound relies on the separate theorem.

## Sources

- [Bingane and Audet, Theorem 1 and Figure 6](https://arxiv.org/abs/2105.10618v4)
- [Ayala Hoffmann and Ayala Coppola, §5.2, Proposition 6.2(2) and §6.7](https://arxiv.org/abs/2611.23066v1)
- [Bingane and Audet, version of record](https://doi.org/10.1007/s00013-022-01745-x)
- [Zhonghan Wang, global maximum and uniqueness](https://doi.org/10.5281/zenodo.25440632) and [proof files](https://github.com/Wangzhonghan311/reinhardt16)
