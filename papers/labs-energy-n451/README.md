# LABS energy at length 451

For any sequence of 451 signs, let C(k) be the sum of s(i)s(i+k) over the 451-k pairs at positive lag k. Minimize E = Σ C(k)² over k = 1, …, 450. All binary sequences of this length are eligible; there is no skew-symmetry constraint. Do not wrap across the endpoints.

**Published baseline: 12,625. Target: at most 12,621.** Exactly 225 lags have odd overlap length; they contribute an odd square (1 modulo 4), and the other lags contribute 0 modulo 4. Thus E ≥ 225 and E ≡ 225 (mod 4). The lower bound is elementary, not a claim that the current gap is tight.

## Provenance

Blaž Pšeničnik, Borko Bošković, Jan Popić, Janez Brest, *Prioritizing Search Space Regions in the Low Autocorrelation Binary Sequences Problem*, [arXiv:2607.09688v1, Table 3](https://arxiv.org/html/2607.09688v1), row L = 451, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The published hexadecimal sequence was converted to 451 binary digits, most significant bit first, with 0 representing −1. The bit string followed by one LF has SHA-256 `5a86f66c450ad5c42c9c099445346c5c255a4c67a33011e491bb3842368da43d`. Its exact merit factor is 203401/25250; the paper lists the previous merit factor as 7.2307 (rounded). Credit for the sequence belongs to the paper authors. AI assistance: Turing (ChatGPT) extracted the row and checked it independently; the verifier was adapted from the repository's existing length-98 implementation.

The [expanded LABS archive](https://github.com/mvanhorn/beat-alphaevolve/tree/dbb6979f2f8b2b7424c89ee51ee9296e32f93aa3) and exact-instance literature were checked on December 10, 2026; no tighter published witness was found. This is not a proof of optimality.

## Reproduce

```sh
python3 -I -O verify.py --self-test
python3 -I -O verify.py --check-baseline data/psenicnik_2026_n451_e12625.json
```
