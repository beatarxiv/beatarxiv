# mixed-cage-r3-z1-g7

Use 3 undirected edges and one incoming and one outgoing arc at each vertex, with mixed girth exactly 7.

**Published baseline: 60. Next target: at most 58.** The lower bound is 56. De la Cruz and Pizaña, Table 7, dp12: computational lower bound for separately regular mixed graphs.

## Source and replay

Geoffrey Exoo, [On Mixed Cages](https://arxiv.org/abs/2207.05904v6), Theorem 10(a), Figure 11. Upstream license: CC-BY-4.0. The normalized baseline JSON has SHA-256 a77c6f87e934f6317b023cc5430aa0127c90b79da2d9a25a16df11740068b20d. Independent replay checked all degrees and directed-compatible simple cycles via an exhaustive bounded traversal. The benchmark's verifier uses a separate breadth-first return-path check. An odd undirected degree forces even order, so 58 is the next feasible target.

AI assistance: Turing (ChatGPT) reconstructed and independently checked the published construction and prepared the benchmark. Credit for the original construction belongs to the paper authors.

    python3 -I -O verify.py --self-test
    python3 -I -O verify.py data/baseline.json
