# General-position planar points without a convex heptagon

Maximize the number of planar points in general position with no k of them in convex position. Other points inside the polygon are allowed; this is not a convex-hole problem.

**Published baseline:** Classical Erdős–Szekeres 32-point construction, instantiated using Baek–Balko Section 4.

**Challenge:** Exhibit 33 points in general position with no convex heptagon.

Erdős and Szekeres originated the construction; the fixture instantiates it independently. A 33-point witness would show ES(7) at least 34. The exact threshold for decomposable sets is not a solution for arbitrary sets. Schroeder’s reported threshold 81 means at most 80 avoiding points.

## Witness and verification

{"points":[[integer x,integer y], ...]}. For rational points, clear denominators by a common positive factor. The verifier rejects repeated points, collinear triples, and convex heptagons.

The normalized fixture is pinned by SHA-256 `ca82c84838a56fd27082cc697d4fffa2cdebd0b45abea5b55de2e67dbd2f35c8` and can be replayed locally:

```bash
python3 -I -O papers/erdos-szekeres-avoidance-k7/verify.py --self-test
python3 scripts/check_witness.py erdos-szekeres-avoidance-k7 candidate.json
```

A convex seven-point parabola and a collinear triple are rejected. No new construction search was run.

## Sources

- [Baek and Balko, SoCG 2025, Section 4](https://doi.org/10.4230/LIPIcs.SoCG.2025.13)
- [Erdős and Szekeres, original construction](https://renyi.hu/~p_erdos/1960-09.pdf)
- [Dumitru, Notes on the 33-point problem](https://arxiv.org/abs/2512.24061)
- [Schroeder, finite upper bound for arbitrary sets](https://michaelschroeder.ai/research/ErdosSzekeres/erdos_szekeres_upper_bounds_v1.pdf)
