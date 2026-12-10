# Two-stamp range with 25 denominations

Choose 25 distinct positive denominations. You may use one or two stamps and may use the same denomination twice. The score is the last value of the covered prefix starting at 1. The goal is 229 or higher.

Jukka Kohonen's [2014 paper](https://arxiv.org/abs/1403.5945v1), [Table 3](https://cs.uwaterloo.ca/journals/JIS/VOL17/Kohonen2/kohonen5.pdf#page=9), gives a restricted 25-denomination basis that reaches 228. Its largest denomination is 114. The same basis is valid in the unrestricted game, but Kohonen's restricted optimum is not an unrestricted upper bound. Here the published numerical witness is stored in JSON with zero implicit; no symmetry is required of a submission.

Appending zero represents a one-stamp sum or the empty sum. There are at most 351 unordered pairs, including repeats, so even a perfect prefix cannot exceed 350. A denomination larger than 350 cannot improve this prefix; such denominations can be replaced by distinct padding values from 351 to 375 without affecting the score.

Replay the pinned witness with `python3 -I -O papers/two-stamp-range-k25/verify.py --self-test`.
