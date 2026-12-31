# Covering the non-incident pairs of PG(2, 4) with rectangles

The projective plane `PG(2, 4)` has 21 points and 21 lines, with 5 points on each line. Number both from 0 to 20 so that point `p` lies on line `l` exactly when `(p - l) mod 21` is in the Singer difference set `{0, 1, 4, 14, 16}`.

A non-incidence rectangle is a set `A` of points and a set `B` of lines such that no point of `A` lies on a line of `B`. Cover all 336 pairs `(p, l)` with `p` not on `l`, using as few rectangles as possible. Rectangles may overlap.

This minimum is the Boolean rank of `J - M`, where `M` is the incidence matrix and `J` is the all-ones matrix. It is also the biclique cover number of the non-incidence graph.

## Baseline and target

- **Baseline:** 15 rectangles, from the cover `PG24_k15.json` in [Towell's Zenodo deposit](https://doi.org/10.5281/zenodo.25211510) of 14 December 2026. One rectangle per point gives the easy bound of 21.
- **Lower bound:** 13, from an exact rational branch-and-bound certificate with 66 leaves in the same deposit. We replayed it with the deposit's own checker on 30 December 2026.
- **Target:** 14 rectangles. A cover by 13 would settle the value.

The deposit also gives exact values for the two smaller planes: 7 for `PG(2, 2)` and 12 for `PG(2, 3)`.

As of 30 December 2026 we found no other published bound for `PG(2, 4)` in arXiv, Zenodo, aiXiv or GitHub searches. Earlier work on the Boolean rank of designs, which the deposit cites, was not checked in full text. An empty search cannot rule out a prior result.

## Witness and verification

A witness is `{"rectangles": [{"points": [...], "lines": [...]}, ...]}`. The verifier checks that no rectangle contains an incident pair and that every non-incident pair is covered. The score is the number of rectangles.

The pinned [baseline](data/baseline.json) keeps the points and lines of the source file and drops its two label fields. The source file has SHA-256 `fea52da770eb619c98808c22c2e3b4ad0e1a13a06c3964e35eff262aa2845264`.

```bash
python3 -I -O papers/projective-plane-nonincidence-cover-q4/verify.py --self-test
python3 scripts/check_witness.py projective-plane-nonincidence-cover-q4 <candidate.json>
```

## Sources

- A. R. Towell (2026), [Non-Incidence Rectangle Cover Numbers of Finite Projective and Affine Planes](https://doi.org/10.5281/zenodo.25211510), v1.0.0, Apache-2.0.
- [open-goat/pequalnp-proofs](https://github.com/open-goat/pequalnp-proofs), Apache-2.0. Its projective-plane benchmarks prompted the problem.
