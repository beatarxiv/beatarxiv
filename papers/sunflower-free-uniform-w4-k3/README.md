# Three-petal sunflower avoidance with four-element sets

Maximize the number of distinct w-element sets over an unrestricted finite ground set subject to having no k distinct members whose pairwise intersections are all the same. That common core may be empty.

**Published baseline:** Axante et al., Theorem 6.9, two disjoint 27-set Abbott–Hanson blocks.

**Challenge:** Exhibit 55 or more four-element sets containing no three-petal sunflower.

Globally, the September paper reports at most 83. Babanskyy’s later preprint reports at most 68, not independently replayed here. The intersecting-only case has a different optimum (27) and is not the benchmark.

## Witness and verification

{"sets":[[integer labels], ...]} with exactly w distinct labels per member. Labels may be reused across members; no member may repeat.

The normalized fixture is pinned by SHA-256 `8abc7e8d23c78886ed7b9ffda474ce98d596c8f9224c9b1cf7ac305cc4a2f2df` and can be replayed locally:

```bash
python3 -I -O papers/sunflower-free-uniform-w4-k3/verify.py --self-test
python3 scripts/check_witness.py sunflower-free-uniform-w4-k3 candidate.json
```

Planted sunflowers of every possible core size are rejected. No new construction search was run.

## Sources

- [Axante et al., sunflower-free uniform families](https://arxiv.org/abs/2609.06175v1)
- [Babanskyy, computer-assisted upper bound 68](https://hexagonmath.org/2611.00552v1)
