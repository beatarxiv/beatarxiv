# Maximum `C_4`-Free Subgraph of `Q_8` (`ex(Q_8, C_4)`)

- **Source:** Minamo Minamoto, *C4-Free Subgraphs of the Hypercubes Q6, Q7, and Q8: Odd Squares, Fully Frustrated Models, and Computational Structure*, [arXiv:2603.29127](https://arxiv.org/abs/2603.29127) (2026-03-31).
- **Problem:** Maximize the number of edges in a `C_4`-free subgraph of the 8-dimensional hypercube `Q_8` (256 vertices, 1024 edges; Erdős Problem #86).
- **Pinned baseline:** `682` (`data/minamoto_2026_q8_682.json`, from `minamominamoto/c4free-hypercube/q8_odd_square_682.json`).
- **Closed:** [Zhou et al., Theorem 1.2](https://arxiv.org/abs/2611.27284v3), give a computer-assisted proof that `ex(Q_8, C_4) = 682`, so no graph with 683 edges exists. We have not replayed their proof.

## Verification

```bash
python3 -I -O papers/hypercube-c4-free-n8/verify.py --self-test
python3 scripts/check_witness.py hypercube-c4-free-n8 <candidate.json>
```
