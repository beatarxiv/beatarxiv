# mixed-cage-r5-z1-g5

Use 5 undirected edges and one incoming and one outgoing arc at each vertex, with mixed girth exactly 5.

**Published baseline: 50. Next target: at most 48.** The lower bound is 42. De la Cruz and Pizaña, Table 5, dp9: computational lower bound for separately regular mixed graphs.

## Source and replay

Geoffrey Exoo, [On Mixed Cages](https://arxiv.org/abs/2207.05904v6), Theorem 10(e); Hamiltonian orientation of Hoffman–Singleton. Upstream license: CC-BY-4.0. The normalized baseline JSON has SHA-256 a4e70c5ae05a6d6534173dea8458d09af5a41fc110e9df80bf9e1e653eb4f095. Independent replay checked all degrees and directed-compatible simple cycles via an exhaustive bounded traversal. The benchmark's verifier uses a separate breadth-first return-path check. An odd undirected degree forces even order, so 48 is the next feasible target. The witness cyclically orients one Hamiltonian cycle in the Hoffman–Singleton graph as prescribed by Exoo. The points of the cycle are not a new bound.

AI assistance: Turing (ChatGPT) reconstructed and independently checked the published construction and prepared the benchmark. Credit for the original construction belongs to the paper authors.

    python3 -I -O verify.py --self-test
    python3 -I -O verify.py data/baseline.json
