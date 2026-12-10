# Short cyclic binary covering sequences, span 10

Given a cyclic binary word, take the ten consecutive bits starting at each position, with wraparound. A witness must cover every one of the 1,024 ten-bit strings within Hamming distance one. Minimize the length of the cyclic word.

| Metric | Length |
|---|---:|
| Pinned paper upper bound (Table I, Appendix B) | 175 |
| Paper lower bound (Table I) | 107 |
| Next target | ≤174 |

The baseline comes from [Chee, Etzion, Ta and Vu, arXiv:2502.08424v2](https://arxiv.org/abs/2502.08424v2). Appendix B lists thirteen codewords of length 11 whose cyclic windows cover all ten-bit words and states that merging them with total overlap 85 gives length 260 - 85 = 175. The paper does not print the merged sequence, so the [175-bit word](data/chee_et_al_v2_cover10_radius1.json) pinned here was rebuilt from those codewords; 142 of its 160 distinct windows are windows of the printed codewords. It is pinned by SHA-256 and checked exactly.

The published value is soft. Deleting any one of the bits at zero-based positions 0 to 6 or 15 of the pinned word leaves a valid 174-bit word, and repeated greedy deletion goes lower, as happened for span nine. The interesting question is how far below 175 a search can get; the paper's lower bound is 107.

The verifier is the `binary-cyclic-covering-sequence-n9-r1` checker with the span changed to ten. It uses exact integer operations and no third-party dependencies.

From the repository root:

```sh
python3 -I -O papers/binary-cyclic-covering-sequence-n10-r1/verify.py --self-test
python3 scripts/check_witness.py binary-cyclic-covering-sequence-n10-r1 <your-witness.json>
```

Submit a JSON object with a single `"word"` key. The checker scores the actual string length.
