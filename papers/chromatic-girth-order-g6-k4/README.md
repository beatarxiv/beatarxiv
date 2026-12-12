# Minimum order for girth at least six and chromatic number four

Minimize the number of vertices of a finite simple undirected graph with girth at least six and chromatic number exactly four. The 64-vertex baseline is reconstructed from published edge orbits and a published proper four-coloring.

**Published baseline:** Rampone arXiv:2608.23652v1, Theorem 1: 64 vertices. **Opposite bound:** Rampone arXiv:2608.23652v1, Theorem 2: no witness below order 29. **Challenge:** Give a graph with at most 63 vertices, girth at least six and chromatic number exactly four.

**Witness.** JSON object with n (vertex count), edges (distinct ascending pairs of labels 0..n-1), and colors (one integer in 0..3 per vertex).

The pinned fixture is independently checked by `python3 -I -O verify.py --self-test`. The checker does not certify global optimality or replay the author’s Lean proof. If the three-color search exceeds its fixed node cap it gives no verdict.

## Sources

- [Glauco Rampone (2026)](https://arxiv.org/abs/2608.23652v1)
- [Glauco Rampone, G64 verification and data archive](https://doi.org/10.5281/zenodo.21861488)
- [House of Graphs 57236](https://houseofgraphs.org/graphs/57236)

Scouted and packaged with Turing (OpenAI) assistance. Original authors retain credit for the published mathematical results.
