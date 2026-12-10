# LABS energy at length 573

For any sequence of 573 signs, let C(k) be the sum of s(i)s(i+k) over the 573-k pairs at positive lag k. Minimize E = Σ C(k)² over k = 1, …, 572. All binary sequences of this length are eligible; there is no skew-symmetry constraint. Do not wrap across the endpoints.

**Published baseline: 22,558. Target: at most 22,554.** Exactly 286 lags have odd overlap length; they contribute an odd square (1 modulo 4), and the other lags contribute 0 modulo 4. Thus E ≥ 286 and E ≡ 286 (mod 4). The lower bound is elementary, not a claim that the current gap is tight.

## Provenance

Blaž Pšeničnik, Borko Bošković, Jan Popić, Janez Brest, *Prioritizing Search Space Regions in the Low Autocorrelation Binary Sequences Problem*, [arXiv:2607.09688v1, Table 3](https://arxiv.org/html/2607.09688v1), row L = 573, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The published hexadecimal sequence was converted to 573 binary digits, most significant bit first, with 0 representing −1. The bit string followed by one LF has SHA-256 `18791ec9a39d7acf18fbb3458bd5fb9e10a7b724a51dcdb773367cbf96b78301`. Its exact merit factor is 328329/45116; the paper lists the previous merit factor as 7.0210 (rounded). Credit for the sequence belongs to the paper authors. AI assistance: Turing (ChatGPT) extracted the row and checked it independently; the verifier was adapted from the repository's existing length-98 implementation.

The [expanded LABS archive](https://github.com/mvanhorn/beat-alphaevolve/tree/dbb6979f2f8b2b7424c89ee51ee9296e32f93aa3) and exact-instance literature were checked on December 10, 2026; no tighter published witness was found. This is not a proof of optimality.

## Reproduce

```sh
python3 -I -O verify.py --self-test
python3 -I -O verify.py --check-baseline data/psenicnik_2026_n573_e22558.json
```
