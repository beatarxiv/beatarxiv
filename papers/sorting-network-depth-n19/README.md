# 19-channel sorting network parallel depth

Minimize the number of disjoint parallel comparator layers in a sorting network on 19 channels. Exhaustive binary inputs suffice by the 0–1 principle. The published 11-layer frontier remains open to a 10-layer construction.

**Published baseline:** D(19) <= 11 from Ehlers–Müller; pinned Dobbelaere 87-comparator depth-11 witness. **Opposite bound:** D(19) >= 10, Wang arXiv:2511.04107v1 Table 1; also monotonicity and D(17) = 10. **Challenge:** Exhibit a sorting network on 19 channels with at most 10 layers.

**Witness.** JSON object with n = 19 and layers, a list of layers of disjoint ordered comparator pairs [u,v] satisfying 0 <= u < v < 19.

The pinned fixture is independently checked by `python3 -I -O verify.py --self-test`. Scores depth, not comparator count. The pinned array is from Dobbelaere’s catalog, not a claim that Ehlers–Müller published this exact array.

## Sources

- [Thorsten Ehlers and Mike Müller (2014)](https://arxiv.org/abs/1410.2736v1)
- [Bert Dobbelaere, catalog entry N19L87D11 (87 comparators, 11 layers)](https://bertdobbelaere.github.io/sorting_networks.html#N19L87D11)
- [Chengu Wang (2025), comparison of depth bounds, Table 1](https://arxiv.org/abs/2511.04107v1)

Scouted and packaged with Turing (OpenAI) assistance. Original authors retain credit for the published mathematical results.
