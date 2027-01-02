# Cover an 8×8×8 chessboard with as few queens as possible

Minimize the number of queen positions that cover the full n by n by n grid. Queens occupy their own cell and cover cells along all coordinate, face-diagonal, and body-diagonal lines.

**Published baseline:** Ramani’s released companion code: explicit 16-queen placement for n=8.

**Challenge:** Cover all 512 cells using at most 15 queens.

The n=8 witness comes from the CC BY 4.0 companion file, not the paper’s Table 1. The paper’s analytic counting lower bound gives 6. [Andrea Berdondini](https://github.com/beatarxiv/beatarxiv/issues/271) raised it to 10.

By symmetry, one queen can be moved to one of 20 positions. For each of them the certificate puts weights on the cells that queen misses, so that eight more queens can't cover all the weight. Nine queens are therefore never enough. We checked all 20 cases with a separately written program.

Queens need not be nonattacking. The normalized JSON copies only the placement data from Ramani’s CC BY 4.0 companion q3dg.py (SHA-256 178242ef4b4d00a66d7c8cb9797d4eba0d7c2dcbb203959db3f96f206ec99dab).

## Witness and verification

{"queens":[[x,y,z], ...]} using distinct zero-based coordinates in the fixed cube. Cover every cell along straight lines in the 13 unoriented queen directions, counting occupied cells.

The normalized fixture is pinned by SHA-256 `a4834fd786e08b41c9ca10cd24177d6dbaa6ff8447c1679ac1173d4df54ad247` and can be replayed locally:

```bash
python3 -I -O papers/queen-domination-3d-n8/verify.py --self-test
python3 scripts/check_witness.py queen-domination-3d-n8 candidate.json
```

Removing the first queen leaves 10 cells uncovered. No new construction search was run.

## Starter search

[`starters/queen-domination-3d-n8.py`](../../starters/queen-domination-3d-n8.py) is a short Python search that reaches the record. Run it, check what it writes, then improve it. The comment at its top says what it has not tried.

```bash
python3 starters/queen-domination-3d-n8.py ../cube.json
```

## Sources

- [Ramani, On the Structure of 3D Queen Domination](https://arxiv.org/abs/2604.03793v1)
- [Ramani's CC BY 4.0 companion placement data](https://doi.org/10.5281/zenodo.19412672)
