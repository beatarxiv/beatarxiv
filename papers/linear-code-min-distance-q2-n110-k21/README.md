# Binary linear [110, 21] codes: minimum distance above 38

## Problem

A binary linear **[n, k] code** is a k-dimensional subspace of F_2^n. It is given by a generator matrix: k linearly independent rows of n bits, whose 2^k sums (XORs of subsets of rows) are the codewords. The **minimum distance** d is the smallest number of ones in a nonzero codeword. For fixed n and k, larger d means better error correction.

Small example: the [7, 4] Hamming code has d = 3.

This benchmark fixes n = 110 and k = 21 and asks for the largest d.

## Baseline

- **Source:** C. Yu, S. Zhu, H. Chen, Y. Li and X. Zhang, *New record-breaking binary linear codes constructed from group codes*, [arXiv:2412.15551](https://arxiv.org/abs/2412.15551) (v1, 2024-12-20), Table 1: a [110, 21, 38] code from the group (C2 x C11) : C5, against the previous best [110, 21, 36].
- **Value:** minimum distance **38**. Replayed here by enumerating all 2^21 codewords: 2530 of them have weight 38.
- **Tables:** on 2026-12-10 [codetables.de](https://www.codetables.de/) showed lower bound 36 and upper bound 44 for this cell, so the table had not yet taken up the paper's 38.

## Target

Any binary linear [110, 21] code with minimum distance **39 or more**.

## What is pinned, and why only a hash

The authors publish the generator matrix in the file `Generator matrices` of [Yucong1234/New_binary_linear_codes](https://github.com/Yucong1234/New_binary_linear_codes). That repository has no licence file, so the matrix is **not copied here**. Instead:

- [`data/baseline.json`](data/baseline.json) records the value 38, the upstream commit (`c20c57df175e`), the SHA-256 of the upstream file and a SHA-256 of the code's reduced row echelon form, which is the same for every generator matrix of the code.
- [`data/example_d28.json`](data/example_d28.json) is a valid [110, 21] code made for this folder (an identity block followed by pseudo-random bits, minimum distance 28). It shows the file format and gives the self-test a real code to enumerate.
- [`data/pins.json`](data/pins.json) pins both files.

To replay the baseline yourself, download the upstream file at the commit in `data/baseline.json` (it is a Magma printout of several codes), save the following as `magma_to_json.py`, and run it:

```python
import json, re, sys
text = open(sys.argv[1]).read()
block = text[text.index("[110, 21, 38]"):]
rows = ["".join(r.split()) for r in re.findall(r"\[([01\s]+)\]", block)]
rows = [r for r in rows if len(r) == 110][:21]
json.dump({"q": 2, "n": 110, "k": 21, "generator": rows}, open(sys.argv[2], "w"))
```

```bash
python3 -I magma_to_json.py "Generator matrices" baseline_d38.json
python3 -I -O papers/linear-code-min-distance-q2-n110-k21/verify.py --check-baseline baseline_d38.json
```

This was done on 2026-12-10: the extracted matrix matched the pinned hash and verified with minimum distance 38.

## Witness format

```json
{"q": 2, "n": 110, "k": 21, "generator": ["1000...0110", "0100...1110", ...]}
```

Exactly 21 rows, each a string of exactly 110 characters `0` or `1`. The verifier checks that the rows are linearly independent, then walks through all 2^21 - 1 nonzero codewords in Gray-code order and takes the smallest weight. Integers only; about a second. `metric_value` is that minimum distance.

The family `linear-code-min-distance` also holds codes over larger fields, whose witnesses list field elements as integers; see each benchmark's own README.

## Verification

```bash
python3 -I -O papers/linear-code-min-distance-q2-n110-k21/verify.py --self-test
python3 -I -O papers/linear-code-min-distance-q2-n110-k21/verify.py --check-baseline <published-baseline.json>
python3 scripts/check_witness.py linear-code-min-distance-q2-n110-k21 <candidate.json>
```
