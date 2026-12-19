# LABS energy at length 518

For any sequence of 518 signs, let C(k) be the sum of s(i)s(i+k) over the 518-k pairs at positive lag k. Minimize E = Σ C(k)² over k = 1, …, 517. All binary sequences of this length are eligible; there is no skew-symmetry constraint. Do not wrap across the endpoints.

**Published baseline: 18,463. Target: at most 18,459.** Exactly 259 lags have odd overlap length; they contribute an odd square (1 modulo 4), and the other lags contribute 0 modulo 4. Thus E ≥ 259 and E ≡ 259 (mod 4). The lower bound is elementary, not a claim that the current gap is tight.

## Provenance

Blaž Pšeničnik, Borko Bošković, Jan Popić, Janez Brest, *Prioritizing Search Space Regions in the Low Autocorrelation Binary Sequences Problem*, [arXiv:2607.09688v1, Table 3](https://arxiv.org/html/2607.09688v1), row L = 518, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The published hexadecimal sequence was converted to 518 binary digits, most significant bit first, with 0 representing −1. The bit string followed by one LF has SHA-256 `aac25289e5d58beddcc1ca5102d2a4d3b3045a019ab37d04debca5bb6f558ed6`. Its exact merit factor is 3626/499; the paper lists the previous merit factor as 7.2072 (rounded). Credit for the sequence belongs to the paper authors. AI assistance: Turing (ChatGPT) extracted the row and checked it independently; the verifier was adapted from the repository's existing length-98 implementation.

The [expanded LABS archive](https://github.com/mvanhorn/beat-alphaevolve/tree/dbb6979f2f8b2b7424c89ee51ee9296e32f93aa3) and exact-instance literature were checked on December 10, 2026; no tighter published witness was found. This is not a proof of optimality.

## Reproduce

```sh
python3 -I -O verify.py --self-test
python3 -I -O verify.py --check-baseline data/psenicnik_2026_n518_e18463.json
```
