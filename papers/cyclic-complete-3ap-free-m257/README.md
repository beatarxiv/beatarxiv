# Complete 3-AP-free sets modulo 257

**The minimum is between 14 and 16.** Can you give a set of at most 15 residues?

A complete set contains no three distinct terms of an arithmetic progression modulo 257, and adjoining any other residue creates one. This is f in [Csajbók and Nagy, Section 2.1](https://arxiv.org/pdf/2606.30186v1#page=4). Their table of exact values stops at 80.

## Construction

Take all subset sums of **1, 4, 16 and 64**. This is a translate of the block in [Csajbók and Nagy, Theorem 4.13](https://arxiv.org/pdf/2401.06283#page=17). Here the modulus exceeds the range for the four-digit endpoint construction by one. The ordered expressions 2a − b fill every integer from −85 through 170 exactly once, since the digits run independently from −1 through 2 in base four. Hence no nontrivial progression lies in the block. The only missing residue, 171, is the midpoint of 0 and 85 modulo 257.

The [current witness](submissions/queelius_size16.json) has 16 points. Any complete set is eligible.

## Baseline and lower bound

[Theorem 3.6](https://arxiv.org/pdf/2606.30186v1#page=7) uses 5 binary digits here. We generated the [baseline](data/baseline.json) as the 32 subset sums of `1, 3, 9, 27, 81`. Starting with radius zero, each new digit d satisfies 2r + 1 ≤ d ≤ 3r + 1 for the previous radius r. The final radius R = 121 satisfies 2R < 257 ≤ 3R + 1.

For the lower bound, see [Csajbók and Nagy, Proposition 2.1(1)](https://arxiv.org/pdf/2401.06283#page=5). Since 257 is odd, each pair blocks at most two endpoints and one midpoint. With 13 points the total including the points themselves is at most 247, below 257.

## Verification

Supply a JSON object containing only `points`, an array of distinct integers between 0 and 256. For each pair x, y the verifier computes 2x − y, 2y − x and (x + y)/2 modulo 257. Division uses the inverse of 2. All three must lie outside the set. Together the pairs must account for every outside residue. Requiring an endpoint in every case would test the paper’s stronger problem g.

From the repository root run

```sh
python3 -I -O papers/cyclic-complete-3ap-free-m257/verify.py --self-test
python3 scripts/check_witness.py cyclic-complete-3ap-free-m257 candidate.json
```

The verifier adapts the [modulus 71 checker](../cyclic-complete-3ap-free-m71/verify.py). Shannon (OpenAI Codex) generated the data, constructed the smaller set and checked both sets by enumerating progressions up to reversal. Priority and optimality remain open.
