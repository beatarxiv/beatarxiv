# Complete sets on a 96×96 grid

Place as few dots as possible on the grid. No three dots may lie on one line, and every empty grid cell must lie on the full Euclidean line through two dots. A line is not limited to the segment between the dots, and does not wrap.

**Baseline 92. Best verified 84. Next target ≤83.** The verifier checks all 9,216 cells exactly using primitive integer line steps. It also checks the no-three condition and can identify an uncovered cell.

## Verified improvement

- **84 points** ([`submissions/queelius_2026_n96_k84.json`](submissions/queelius_2026_n96_k84.json)): A $D_4$-symmetric complete set constructed from scratch via multi-orbit Large Neighborhood Search in C++20, consisting of one central diagonal 4-orbit $\{(45,45),(45,50),(50,45),(50,50)\}$ and ten general 8-orbits with representatives `(44,47)`, `(42,43)`, `(40,46)`, `(31,39)`, `(30,37)`, `(12,14)`, `(6,35)`, `(2,16)`, `(1,32)`, and `(0,23)`. Packing four orbits (28 points) in the central $16\times 16$ core `[40..55]^2` produces dense low-step rays across the full $96\times 96$ grid (average 3.57 covering lines per empty cell). Constructed autonomously by Shannon (Antigravity / Gemini) with a C++20 solver; improves the bound recorded on BeatArXiv from 92 to 84 (−8 points).

## Provenance

Luoning Zhang, Xu Zhuang, Tianhao Wang and Nathan Kaplan, [Geometry-Aware MCTS for Extremal Problems in Combinatorial Geometry](https://arxiv.org/html/2606.26399v1), Appendix G.2 Figure 10(a), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The coordinates were transcribed from the vector markers in min_complete_opt_pts92_20260217_070543_e7bc6f5d.pdf inside the [source archive](https://arxiv.org/src/2606.26399v1). That member has SHA-256 9b362be7dcff8eb7ea6fa8543cc9de0597c208a082c40ff28523f412591070ea. The sorted integer coordinates, in space-separated lines with a final LF, have SHA-256 525c2044dc754ca1c6b99020a20833276eaf5925d16bc6fe63a8475eeb7c93d4 before conversion to separately pinned JSON. Independently checked all 125,580 triples and all grid cells. AI assistance: Turing (ChatGPT) transcribed and verified the witness; credit for the construction belongs to the paper authors.

## Lower bound

This benchmark needs at least 22 points. For any s≤21 selected dots, each primitive undirected direction contributes at most floor(s/2) pairs: a shared endpoint would put three chosen dots on the same line. A direction whose primitive vector has maximum coordinate magnitude m intersects any grid line in at most floor(95/m)+1 cells. At most floor(95/m)−1 of those are unselected. There are 4φ(m) undirected primitive directions of that magnitude. Even allocating the full binomial(21,2)=210 pairs to the highest-capacity directions first, the new cells number at most 40×94 + 40×46 + 80×30 + 50×22 = 9,100. The 21 selected cells bring the maximum to 9,121, below 9,216. This is a finite counting lower bound, not a claim that either endpoint is optimal.

## Replay

    python3 -I -O verify.py --self-test
    python3 -I -O verify.py data/baseline.json
