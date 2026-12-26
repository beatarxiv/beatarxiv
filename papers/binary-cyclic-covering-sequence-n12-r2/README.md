# Length of a binary cyclic (12,2) covering sequence

Find a cyclic word of at most 100 bits that comes within Hamming distance two of every 12-bit word.

For each cyclic starting position take the n consecutive bits, wrapping at the end, and mark all words at Hamming distance at most two. Every n-bit word must be marked.

- Baseline: **127**, [versioned paper](https://arxiv.org/abs/2505.23881v1), Table 1 and the CPro1 author witness.
- Opposite bound: **52**. Sphere counting: ceil(2^12/(1+12+binom(12,2))) = 52.
- [Original witness or attributed source](https://github.com/Constructive-Codes/CPro1/blob/827f02b4048fc96a6b79f0970c87ca5a54f31f40/designs/covering-sequence/result-12-2-127-seed49000.txt). Apache-2.0, CPro1 author artifact; converted from tab-separated text to a JSON string.
- [CPro1 author witness, Git blob 93619cf27040221699b76709337f18909e58bbc0](https://github.com/Constructive-Codes/CPro1/blob/827f02b4048fc96a6b79f0970c87ca5a54f31f40/designs/covering-sequence/result-12-2-127-seed49000.txt)

## Verification

Object with one key word, holding a binary string. Read n-bit windows cyclically. Score is the number of bits in the string.

`python3 -I -O verify.py --self-test` checks the pinned witness and rejects invalid controls.

This is a cyclic word, not an unrestricted covering code or a two-dimensional covering array. The existence witness does not prove optimality.

## Published result

`submissions/sharpbound_101.json` is a cyclic word of **101** bits. sharpbound made it public on 17 December 2026 in [#102](https://github.com/beatarxiv/beatarxiv/pull/102) and then in [sharpbound/math](https://github.com/sharpbound/math/blob/55e1d70b59980bb9ebcd8f6eda4f9cad16c4f79c/witnesses/cyclic_covering_12_2_101.json). The file is an unmodified copy, licensed by sharpbound under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) ([notice](https://github.com/sharpbound/math/blob/55e1d70b59980bb9ebcd8f6eda4f9cad16c4f79c/LICENSE)).
