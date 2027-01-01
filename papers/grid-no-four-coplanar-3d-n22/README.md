# Points with no coplanar quadruple in a 22 × 22 × 22 cube

Place as many points as possible in the 22 × 22 × 22 integer cube with no four coplanar. See [the live benchmark](https://beatarxiv.org/problems/grid-no-four-coplanar-3d-n22/) or the `bound` object in [paper.json](paper.json) for the current record and target.

Every four distinct points must have nonzero signed tetrahedron volume, tested by an integer determinant. The coordinate bounds are inclusive; cyclic coordinate symmetry is not required.

- Baseline: **49**, [versioned paper](https://arxiv.org/abs/2609.25133v1), Section 4 and the tagged original construction data.
- Opposite bound: **66**. At most three points in each of the 22 planes x = constant.
- [Original witness or attributed source](https://github.com/iwasborninbali/oeis-A280537/blob/oeis-approved-2026-11-14/witnesses/A280537_no4coplanar_cube.txt). CC BY 4.0, original tagged author data (not the third-party OEIS attachment).
- [Tagged original data, Git blob 240aa1b63fba22d630ac9fc116369e839c3fbb10](https://github.com/iwasborninbali/oeis-A280537/blob/oeis-approved-2026-11-14/witnesses/A280537_no4coplanar_cube.txt)

## Verification

Object with key points, a list of distinct integer [x,y,z] triples with each coordinate in [0,n−1]. Score is the length of that list.

`python3 -I -O verify.py --self-test` checks the pinned witness and rejects invalid controls.

The baseline is a construction, not an optimality claim. Any valid integer point set is eligible.

## Published result

`submissions/sharpbound_50.json` holds **50** points. sharpbound made it public on 17 December 2026 in [#105](https://github.com/beatarxiv/beatarxiv/pull/105) and then in [sharpbound/math](https://github.com/sharpbound/math/blob/55e1d70b59980bb9ebcd8f6eda4f9cad16c4f79c/witnesses/grid3d_no4coplanar_n22_50.json). The file is an unmodified copy, licensed by sharpbound under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) ([notice](https://github.com/sharpbound/math/blob/55e1d70b59980bb9ebcd8f6eda4f9cad16c4f79c/LICENSE)).

## Improvement

`submissions/quantgeekdev_2026_n22_51.json` holds **51** points (29 December 2026). It was found with a tabu search over sets that the symmetry (x,y,z) → (y,z,x) maps to themselves. AI was used as part of the process. It is a construction, not an optimality claim.
