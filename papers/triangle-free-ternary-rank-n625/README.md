# triangle-free-ternary-rank-n625

Minimize the GF(3) rank of A(G)+I among all simple triangle-free 625-vertex undirected graphs. This is the fixed matrix, not minrank.

**Published baseline: 309. Next target: at most 308.** The lower bound is 35. An independent-set principal submatrix is I. Goedgebeur–Radziszowski give R(3,16) ≤ 98; the standard recurrence gives R(3,35) ≤ 592 < 625.

## Source and replay

Yong Lu, Qi Wu, Qiannan Zhou, [Triangle-free Rank–Ramsey graphs from ordered incidence lifts](https://arxiv.org/abs/2610.22902v1), §3, finite G(5,5) example after Proposition 3.4. Upstream license: CC0-1.0. The normalized baseline JSON has SHA-256 60801f6da2b2b706475ff054beaeeff6c5e6a58247e62c179dfadbe34b30efd5. Reconstructed the published G(5,5) over the geometric field GF(5), labeling each flag by 125*t+25*x+5*y+a with intercept y−a*x. The fixed matrix rank is measured over GF(3), not the geometric field. Independently verified all 20,000 edges have no common neighbor and recomputed the rank by modular elimination. Nonincidence-lift graphs are eligible.

AI assistance: Turing (ChatGPT) reconstructed and independently checked the published construction and prepared the benchmark. Credit for the original construction belongs to the paper authors.

    python3 -I -O verify.py --self-test
    python3 -I -O verify.py data/baseline.json
