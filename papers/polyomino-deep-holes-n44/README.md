# Deep holes in a 44-cell polyomino

Among edge-connected unions of exactly n unit grid cells, maximize bounded components of the complement whose closures do not intersect any other complement component, including the exterior.

**Baseline:** Baralic and Uppal, Construction 3.1 and Section 6: 9 deep holes.

**Next target:** Place 44 edge-connected cells with at least 10 deep holes.

**Opposite bound:** 10 by Corollary 6.1.

Instantiate the 7×7 square, delete odd/odd coordinates and attach four cells in the next column at y=0,1,2,3. No original figure or code was reproduced. Complement components use edge adjacency and an outside moat. Corner contact with another component (including the exterior) makes a hole shallow. Moving the origin cell to the strip's far tip keeps the occupied area and ordinary-hole count, but lowers the deep-hole score by one. Section 6 leaves this four-cell extension case open. The coordinate box is complete up to translation because a connected n-cell polyomino spans at most n cells along each axis.

## Witness and verification

JSON object with exactly 44 distinct cells, given as [x,y] integer pairs in 0 through 43. The cells must be edge-connected. The count is of deep holes, not all bounded components.

The normalized baseline SHA-256 is `6f486a949a4a64bd5a6520fe4c10cb3aae932382e79457cc16e80f3cf945b500`.

```sh
python3 -I -O papers/polyomino-deep-holes-n44/verify.py --self-test
python3 scripts/check_witness.py polyomino-deep-holes-n44 candidate.json
```

No new record or optimality proof is claimed. The checked fixture verifies the baseline only.

## Sources

- [Baralic and Uppal, Construction 3.1, Corollary 6.1 and Theorem 6.8](https://arxiv.org/abs/2601.06840v1)
