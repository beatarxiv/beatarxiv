# Four-petal sunflower avoidance with triples

Maximize the number of distinct w-element sets over an unrestricted finite ground set subject to having no k distinct members whose pairwise intersections are all the same. That common core may be empty.

**Published baseline:** Axante et al., Theorem 5.1: the explicit 39-triple family.

**Challenge:** Exhibit 40 or more distinct triples containing no four-petal sunflower.

The paper’s Theorem 5.10 reports a computer-assisted upper bound of 49. The 13-point support of the fixture is not a restriction on submissions.

## Witness and verification

{"sets":[[integer labels], ...]} with exactly w distinct labels per member. Labels may be reused across members; no member may repeat.

The normalized fixture is pinned by SHA-256 `cec1aa09b5f4d81b4356c9e4c5f0c0a542f4e049c3ecba79662d0b40d74a4781` and can be replayed locally:

```bash
python3 -I -O papers/sunflower-free-uniform-w3-k4/verify.py --self-test
python3 scripts/check_witness.py sunflower-free-uniform-w3-k4 candidate.json
```

Planted sunflowers of every possible core size are rejected. No new construction search was run.

## Sources

- [Axante et al., sunflower-free uniform families](https://arxiv.org/abs/2609.06175v1)
