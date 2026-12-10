# Permutation codes in the Kendall tau metric: P(7, 11), more than 8 permutations

## Problem

The **Kendall tau distance** between two orderings of the same symbols is the number of pairs of symbols that appear in opposite order in the two. It is also the least number of swaps of neighbouring entries needed to turn one ordering into the other. For 7 symbols it ranges from 0 to 21.

Example: 0 1 2 3 4 5 6 and 1 0 2 3 4 5 6 are at distance 1, and 0 1 2 3 4 5 6 and 6 5 4 3 2 1 0 are at distance 21.

P(n, d) is the largest number of permutations of n symbols that are pairwise at distance at least d. Such codes are studied for rank modulation in flash memories. This benchmark fixes n = 7 and d = 11.

## Baseline

- **Source:** F. Parvaresh, R. Sobhani, A. Abdollahi, J. Bagherian, F. Jafari and M. Khatami, *Improved bounds on the size of permutation codes under Kendall tau-metric*, [arXiv:2406.06029](https://arxiv.org/abs/2406.06029), Theorem IV.6: P(7, 12) = 7 and 8 <= P(7, 11) <= 10.
- **Where the 8 comes from:** S. Bereg et al., *Bounds for permutation arrays under Kendall tau metric*, [arXiv:2301.11423](https://arxiv.org/abs/2301.11423), Table 2, row n = 7, gives 8 at d = 11, found there by a random greedy search. The permutations are not printed.
- **Value:** **8** permutations. The true value is 8, 9 or 10.

## Target

Any **9 or more** permutations of {0, ..., 6} pairwise at Kendall tau distance at least 11. With only 5040 permutations this is a clique question on a small graph, so an exhaustive search that settles P(7, 11) looks within reach.

## What is pinned

[`data/kendall_n7_d11_m8.json`](data/kendall_n7_d11_m8.json) holds 8 permutations. Neither paper prints its code, so this one was **found again for this benchmark** with a random greedy search (start from a few random permutations, then add every permutation that keeps the distance). It reproduces the published value; it is not the authors' own array.

No ninth permutation can be added to the pinned code (all 5040 were tried), and 77,809 further random greedy trials found nothing larger than 8.

## Witness format

```json
{"n": 7, "d": 11, "permutations": [[1, 4, 3, 2, 5, 6, 0], [2, 6, 0, 4, 5, 1, 3], ...]}
```

Each permutation lists the symbols 0..6 once. Permutations must be distinct, at most 64 of them (the upper bound is 10). The verifier counts, for every two permutations, the symbol pairs in opposite order and rejects the witness if any count is below 11. Integers only. `metric_value` is the number of permutations.

This family is separate from `permutation-array`, which uses the Hamming distance.

## Verification

```bash
python3 -I -O papers/kendall-permutation-code-n7-d11/verify.py --self-test
python3 scripts/check_witness.py kendall-permutation-code-n7-d11 <candidate.json>
```
