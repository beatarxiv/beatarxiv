# Cover a 7×7×7 chessboard with as few queens as possible

Minimize the number of queen positions that cover the full n by n by n grid. Queens occupy their own cell and cover cells along all coordinate, face-diagonal, and body-diagonal lines.

**Published baseline:** Ramani, Table 1: 12 queens cover the 7×7×7 cube.

**Challenge:** Cover all 343 cells using at most 11 queens.

The author reports a computational lower bound of 10 after a time-limited ILP run; that exclusion was not independently replayed. An occupied cell is covered. Queens need not be nonattacking. The normalized JSON copies only the placement data from Ramani’s CC BY 4.0 companion q3dg.py (SHA-256 178242ef4b4d00a66d7c8cb9797d4eba0d7c2dcbb203959db3f96f206ec99dab).

## Witness and verification

{"queens":[[x,y,z], ...]} using distinct zero-based coordinates in the fixed cube. Cover every cell along straight lines in the 13 unoriented queen directions, counting occupied cells.

The normalized fixture is pinned by SHA-256 `69ff48b7e4a781331c4b086b5678e1851c6c5d1364a661cae61b21b83eeacda9` and can be replayed locally:

```bash
python3 -I -O papers/queen-domination-3d-n7/verify.py --self-test
python3 scripts/check_witness.py queen-domination-3d-n7 candidate.json
```

Removing the first queen leaves 17 cells uncovered. No new construction search was run.

## Sources

- [Ramani, On the Structure of 3D Queen Domination](https://arxiv.org/abs/2604.03793v1)
- [Ramani's CC BY 4.0 companion placement data](https://doi.org/10.5281/zenodo.19412672)
