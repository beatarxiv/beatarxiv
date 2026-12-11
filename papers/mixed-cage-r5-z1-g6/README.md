# mixed-cage-r5-z1-g6

Use 5 undirected edges and one incoming and one outgoing arc at each vertex, with mixed girth exactly 6.

**Published baseline: 72. Next target: at most 70.** The lower bound is 68. De la Cruz and Pizaña, Table 6, dp11: computational lower bound for separately regular mixed graphs.

## Source and replay

Geoffrey Exoo, [On Mixed Cages](https://arxiv.org/abs/2207.05904v6), Theorem 10(f), Figure 14. Upstream license: CC-BY-4.0. The normalized baseline JSON has SHA-256 874397e2e9119437231de2fd0c46adee5369c2e12733e3573a3ef538989f2aff. Independent replay checked all degrees and directed-compatible simple cycles via an exhaustive bounded traversal. The benchmark's verifier uses a separate breadth-first return-path check. An odd undirected degree forces even order, so 70 is the next feasible target.

AI assistance: Turing (ChatGPT) reconstructed and independently checked the published construction and prepared the benchmark. Credit for the original construction belongs to the paper authors.

    python3 -I -O verify.py --self-test
    python3 -I -O verify.py data/baseline.json
