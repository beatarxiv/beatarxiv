# Divide a hexagon into nearly equal distinct pieces

Partition the regular hexagon of side 22 on the triangular lattice into at least two pairwise noncongruent convex polyiamonds. The **defect** is the largest area minus the smallest, measured in unit triangles. The number of pieces is free.

Roldán’s three-piece construction has areas 960, 972 and 972. The defect of **12** is optimal with three pieces, by Table 1. Her search also rules out a perfect dissection at side 22, giving the lower bound 1 for the unrestricted problem.

A [twelve-piece partition](submissions/queelius_n22.json) reduces the upper bound to **6**. Five pieces have area 240, two have area 241, two have area 243, two have area 245 and one has area 246. Together they cover all 2,904 unit triangles. The next target is **5 or less**. Whether 6 is optimal remains open here.

## Construction

Each convex piece is the intersection of three strips bounding `q`, `r` and `q+r`. The search used only pieces of area 240 through 246. An uncovered triangle with two exposed edges forces a 60-degree corner of its piece. The search tried the most constrained such triangle first and discarded congruent copies of shapes already used.

## Witness and verification

Give a JSON object with a `pieces` list. List the corners of each piece in cyclic order as integer axial coordinates `[q,r]` satisfying `max(|q|,|r|,|q+r|) ≤ 22`. Omit intermediate points on straight edges. The checker compares the pieces up to translation, rotation and reflection and counts the elementary triangles without overlap.

The normalized baseline SHA-256 is `d2048f718f4a0eb33238d54092fd7fa41c053d57374cc593f226316373c42266`.

```sh
id=taeuber-arp-dissection-defect-n22
python3 -I -O papers/"$id"/verify.py --self-test
python3 -I -O papers/"$id"/verify.py papers/"$id"/submissions/queelius_n22.json
python3 scripts/check_witness.py "$id" candidate.json
```

## Source

[Roldán, Table 1, Proposition 6.1 and Sections 8–9](https://arxiv.org/abs/2612.12915v1) give the three-piece baseline and the exhaustive small-size results. The twelve-piece witness bounds the unrestricted problem.
