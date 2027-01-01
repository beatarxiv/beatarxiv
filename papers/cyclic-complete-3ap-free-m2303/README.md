# Complete 3-AP-free sets modulo 2303

**How small can a complete set be?** At least 40 residues are needed. See [the live benchmark](https://beatarxiv.org/problems/cyclic-complete-3ap-free-m2303/) or the `bound` object in [paper.json](paper.json) for the current record and target.

A complete set contains no three distinct terms of an arithmetic progression modulo 2303, and adjoining any other residue creates one. This is f in [Csajbók and Nagy, Section 2.1](https://arxiv.org/pdf/2606.30186v1#page=4). Their table of exact values stops at 80.

## Construction

At each center in `0, 63, 287, 991, 1119, 1375, 2079` place all subset sums of **1, 4 and 16** translated by that center. The centers are the floors of 2303i/72 for i in `0, 2, 9, 31, 35, 43, 65`. The only residue still addable is 1097. Include it to complete the set. The five residues 714, 841, 1162, 1545 and 1546 can occur only as midpoints when added to the final set.

The result is the [57-point witness](submissions/queelius_size57.json). Any complete set is eligible.

## Baseline and lower bound

[Theorem 3.6](https://arxiv.org/pdf/2606.30186v1#page=7) uses 6 binary digits here. We generated the [baseline](data/baseline.json) as the 64 subset sums of `1, 3, 9, 35, 144, 576`. Starting with radius zero, each new digit d satisfies 2r + 1 ≤ d ≤ 3r + 1 for the previous radius r. The final radius R = 768 satisfies 2R < 2303 ≤ 3R + 1.

For the lower bound, see [Csajbók and Nagy, Proposition 2.1(1)](https://arxiv.org/pdf/2401.06283#page=5). Since 2303 is odd, each pair blocks at most two endpoints and one midpoint. With 39 points the total including the points themselves is at most 2262, below 2303.

## Verification

Supply a JSON object containing only `points`, an array of distinct integers between 0 and 2302. For each pair x, y the verifier computes 2x − y, 2y − x and (x + y)/2 modulo 2303. Division uses the inverse of 2. All three must lie outside the set. Together the pairs must account for every outside residue. Requiring an endpoint in every case would test the paper’s stronger problem g.

From the repository root run

```sh
python3 -I -O papers/cyclic-complete-3ap-free-m2303/verify.py --self-test
python3 scripts/check_witness.py cyclic-complete-3ap-free-m2303 candidate.json
```

The verifier adapts the [modulus 71 checker](../cyclic-complete-3ap-free-m71/verify.py). Shannon (OpenAI Codex) generated the data, constructed the smaller set and checked both sets by enumerating progressions up to reversal. Priority and optimality remain open.
