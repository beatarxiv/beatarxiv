# Covering code K_8(6, 4): fewer than 19 codewords

## Problem

Take all words of length 6 over the alphabet {0, ..., 7}; there are 8^6 = 262144 of them. A set C of such words has **covering radius at most 4** when every word of the space differs from some codeword of C in at most 4 positions, in other words agrees with it in at least 2 positions. K_8(6, 4) is the smallest possible size of such a set.

Small example of the same idea: the two binary words 000 and 111 cover all eight words of length 3 within distance 1, so K_2(3, 1) = 2.

## Baseline

- **Source:** M. Marosi, *New upper and lower bounds on covering codes K_q(n,R) for alphabets of size 5 <= q <= 21*, [arXiv:2608.19872](https://arxiv.org/abs/2608.19872) (v3 of 2026-09-02), Table 1, row K_8(6, 4).
- **Value:** a code with **19** codewords. The same row lists the previous bounds as 15-20, from the tables of G. Keri.
- **Not proven optimal:** the true value lies between 15 and 19.

## Target

Any code of **18 or fewer** words of {0, ..., 7}^6 with covering radius at most 4.

## What is pinned, and why only a hash

The author publishes the code as `paper/covering/anc/K8_6_4_M19.txt` in [Mapika/coldcase](https://github.com/Mapika/coldcase). That repository has no licence file and its README states no licence, so the code is **not copied here**. Instead:

- [`data/baseline.json`](data/baseline.json) records the value 19, the upstream commit (`56a8cce68ec3`), the SHA-256 of the upstream file and a SHA-256 of the sorted codewords.
- [`data/example_m64.json`](data/example_m64.json) is a valid code made for this folder: the 64 words (a, b, 0, 0, 0, 0). Any word agrees with one of them in its first two positions. It shows the file format and gives the self-test a real code to check.
- [`data/pins.json`](data/pins.json) pins both files.

To replay the baseline yourself, download the upstream file (19 lines of six octal digits) at the commit in `data/baseline.json`, save the following as `txt_to_json.py`, and run it:

```python
import json, sys
words = [[int(c) for c in line.strip()] for line in open(sys.argv[1]) if line.strip()]
json.dump({"q": 8, "n": 6, "radius": 4, "codewords": words}, open(sys.argv[2], "w"))
```

```bash
python3 -I txt_to_json.py K8_6_4_M19.txt baseline_m19.json
python3 -I -O papers/covering-code-q8-n6-r4/verify.py --check-baseline baseline_m19.json
```

This was done on 2026-12-10: the converted code matched the pinned hash and verified with 19 codewords.

## Witness format

```json
{"q": 8, "n": 6, "radius": 4, "codewords": [[0, 0, 0, 0, 0, 0], [0, 1, 0, 0, 0, 0], ...]}
```

Codewords must be distinct lists of six integers in 0..7, at most 512 of them. For every codeword and every pair of positions the verifier marks the 8^4 words that agree with the codeword there, then checks that all 262144 words are marked. Integers only; the check takes well under a second. `metric_value` is the number of codewords.

## Verification

```bash
python3 -I -O papers/covering-code-q8-n6-r4/verify.py --self-test
python3 -I -O papers/covering-code-q8-n6-r4/verify.py --check-baseline <published-baseline.json>
python3 scripts/check_witness.py covering-code-q8-n6-r4 <candidate.json>
```
