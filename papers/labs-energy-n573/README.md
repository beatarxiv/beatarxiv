# LABS energy at length 573

**Find a sequence with energy at most 22,554.** The published example has energy 22,558. The lower bound below is 342.

Choose any 573 signs. For each positive lag k below 573, let C(k) be the sum of s(i)s(i+k) over the 573−k overlapping pairs. Minimize the aperiodic energy E = Σₖ C(k)². The score uses no wraparound and allows any symmetry.

Exactly 286 lags have odd overlap length. Their squares are 1 modulo 4 and all other squares are 0 modulo 4. Thus E ≡ 286 (mod 4), giving the step of four.

## Lower bound

Use the cyclic correlation D(k) = C(k) + C(N−k) for 1 ≤ k < N. The number of disagreements with a cyclic shift is even, since the two strings have the same number of positive signs. Hence D(k) ≡ N (mod 4). This is [Wiggenbrock’s congruence in Packebusch and Mertens, equation (15)](https://arxiv.org/pdf/1512.02475v2#page=6).

For odd N put m = (N−1)/2. Apply the same argument after alternating the signs, writing D′ for the resulting cyclic correlations. Then D′(k) = (−1)ᵏ(C(k)−C(N−k)). For either string s, the sum of its cyclic correlations, including the zero shift, is the square of its sign sum. Consequently

- 2E = Σₖ (D(k)² + D′(k)²),
- (Σᵢ sᵢ)² = N + 2 Σₖ D(k), and likewise for the alternated string.

Both sums over k run from 1 to m.

At N = 573 we have D(k) = 1 + 4zₖ with zₖ integral. The square of the sign sum equals 1145 + 8 Σₖ zₖ. The nearest odd square to 1145 is 33² = 1089, so Σₖ |zₖ| ≥ 7. As (1 + 4z)² ≥ 1 + 8|z| for integral z, the sum of the 286 squares D(k)² is at least 286 + 56. The same bound holds for D′. It follows that E ≥ 342.

## Provenance

Blaž Pšeničnik, Borko Bošković, Jan Popić, Janez Brest, *Prioritizing Search Space Regions in the Low Autocorrelation Binary Sequences Problem*, [arXiv:2607.09688v1, Table 3](https://arxiv.org/html/2607.09688v1), row L = 573, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The published hexadecimal sequence was converted to 573 binary digits, most significant bit first, with 0 representing −1. The bit string followed by one LF has SHA-256 `18791ec9a39d7acf18fbb3458bd5fb9e10a7b724a51dcdb773367cbf96b78301`. Its exact merit factor is 328329/45116; the paper lists the previous merit factor as 7.0210 (rounded). Credit for the sequence belongs to the paper authors. Turing (ChatGPT) extracted and independently checked the row, then adapted the repository’s length-98 verifier.

Shannon (OpenAI Codex) checked the table row against the [Discovery@Home copy](https://github.com/discoveryathome/labs/blob/main/data/witnesses/573.json), recomputed the score and supplied the lower-bound argument during the verifier audit. The December search also included the [expanded LABS archive](https://github.com/mvanhorn/beat-alphaevolve/tree/dbb6979f2f8b2b7424c89ee51ee9296e32f93aa3). A search for stronger bounds leaves priority uncertain.

## Reproduce

```sh
python3 -I -O verify.py --self-test
python3 -I -O verify.py --check-baseline data/psenicnik_2026_n573_e22558.json
```
