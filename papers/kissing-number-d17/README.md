# Kissing number in 17 dimensions

Maximize the number of real Euclidean unit vectors such that every distinct pair has inner product at most one half. These vectors are equivalent to tangency directions of congruent nonoverlapping balls around a central ball.

**Published baseline:** Cohn–Li Theorem 1.1, Section 3: 5,346 points and two 192-point extensions.

**Challenge:** Exhibit at least 5,731 unit directions with pairwise inner product at most 1/2.

The fixture reconstructs the published coset recipe independently. The published cap of 192 per side applies only to the specified fixed construction, not to all 17-dimensional configurations. The verifier normalizes directions implicitly and supports the coordinate formats below, not general algebraic fields.

## Witness and verification

Use integer direction arrays under "vectors" (optional positive per-axis integer "weights"), or arrays of [a,b] coefficient pairs for a+b√2 under "coordinates". Directions are normalized implicitly. Do not combine formats.

The normalized fixture is pinned by SHA-256 `0cd3892fe871bca7ec2ce5a15a4c924d0f6d88b0609ef241e11fb4620026c1e5` and can be replayed locally:

```bash
python3 -I -O papers/kissing-number-d17/verify.py --self-test
python3 scripts/check_witness.py kissing-number-d17 candidate.json
```

Duplicate-direction controls fail in both encodings. No new construction search was run.

## Sources

- [Cohn and Li, Theorem 1.1 and Section 3](https://arxiv.org/abs/2411.04916v3)
