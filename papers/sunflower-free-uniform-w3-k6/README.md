# Six-petal sunflower avoidance with triples

Maximize the number of distinct w-element sets over an unrestricted finite ground set subject to having no k distinct members whose pairwise intersections are all the same. That common core may be empty.

**Published baseline:** Axante et al., Theorem 7.3: 126 cyclic triples and a disjoint 27-triple cone.

**Challenge:** Exhibit 154 or more distinct triples containing no six-petal sunflower.

On at most 14 points the same paper proves a bound of 126. The benchmark has no constraint on ground-set size.

## Witness and verification

{"sets":[[integer labels], ...]} with exactly w distinct labels per member. Labels may be reused across members; no member may repeat.

The normalized fixture is pinned by SHA-256 `640441bf2fb25d03fc01cccea7fc5b1df8ab849675508822d46525d052b4d925` and can be replayed locally:

```bash
python3 -I -O papers/sunflower-free-uniform-w3-k6/verify.py --self-test
python3 scripts/check_witness.py sunflower-free-uniform-w3-k6 candidate.json
```

Planted sunflowers of every possible core size are rejected. No new construction search was run.

## Sources

- [Axante et al., sunflower-free uniform families](https://arxiv.org/abs/2609.06175v1)
