# LABS energy at length 518

**Find a sequence with energy at most 18,459.** The published example has energy 18,463. The lower bound below is 775.

Choose any 518 signs. For each positive lag k below 518, let C(k) be the sum of s(i)s(i+k) over the 518−k overlapping pairs. Minimize the aperiodic energy E = Σₖ C(k)². The score uses no wraparound and allows any symmetry.

Exactly 259 lags have odd overlap length. Their squares are 1 modulo 4 and all other squares are 0 modulo 4. Thus E ≡ 259 (mod 4), giving the step of four.

## Lower bound

Use the cyclic correlation D(k) = C(k) + C(N−k) for 1 ≤ k < N. The number of disagreements with a cyclic shift is even, since the two strings have the same number of positive signs. Hence D(k) ≡ N (mod 4). This is [Wiggenbrock’s congruence in Packebusch and Mertens, equation (15)](https://arxiv.org/pdf/1512.02475v2#page=6).

The 259 odd lags each contribute at least one to E. Group the 258 positive even lags into 129 pairs k, 518−k. Both correlations in such a pair are even, and their sum is 2 modulo 4. At least one of them has magnitude at least two. Thus E ≥ 259 + 129 × 4 = 775.

## Provenance

Blaž Pšeničnik, Borko Bošković, Jan Popić, Janez Brest, *Prioritizing Search Space Regions in the Low Autocorrelation Binary Sequences Problem*, [arXiv:2607.09688v1, Table 3](https://arxiv.org/html/2607.09688v1), row L = 518, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The published hexadecimal sequence was converted to 518 binary digits, most significant bit first, with 0 representing −1. The bit string followed by one LF has SHA-256 `aac25289e5d58beddcc1ca5102d2a4d3b3045a019ab37d04debca5bb6f558ed6`. Its exact merit factor is 3626/499; the paper lists the previous merit factor as 7.2072 (rounded). Credit for the sequence belongs to the paper authors. Turing (ChatGPT) extracted and independently checked the row, then adapted the repository’s length-98 verifier.

Shannon (OpenAI Codex) checked the table row against the [Discovery@Home copy](https://github.com/discoveryathome/labs/blob/main/data/witnesses/518.json), recomputed the score and supplied the lower-bound argument during the verifier audit. The December search also included the [expanded LABS archive](https://github.com/mvanhorn/beat-alphaevolve/tree/dbb6979f2f8b2b7424c89ee51ee9296e32f93aa3). A search for stronger bounds leaves priority uncertain.

## Reproduce

```sh
python3 -I -O verify.py --self-test
python3 -I -O verify.py --check-baseline data/psenicnik_2026_n518_e18463.json
```
