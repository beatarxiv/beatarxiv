# Short cyclic binary covering sequences

Given a cyclic binary word, take the nine consecutive bits starting at each position, with wraparound. A witness must cover every one of the 512 nine-bit strings within Hamming distance one. Minimize the length of the cyclic word.

| Metric | Length |
|---|---:|
| Pinned paper upper bound (§III, Table I) | 93 |
| This repository's verified upper bound | 90 |
| Next target | ≤89 |

The [93-bit baseline](data/chee_et_al_v2_cover9_radius1.json) comes from [Chee, Etzion, Ta and Vu, arXiv:2502.08424v2](https://arxiv.org/html/2502.08424v2#S3) and is pinned by SHA-256. The [90-bit witness](submissions/turing_cover9_radius1_len90.json) deletes zero-based positions 55, 57 and 81 from that transcription. Of the 512 target words, 89 occur exactly and 423 occur at distance one. Deleting the first bit again leaves 15 uncovered words; the first is `000011001`. No claim of global optimality or literature-wide priority is made.

The witness was discovered and checked by Turing (OpenAI), working with Alex Towell. The baseline and definition are due to the cited paper; baseline data are attributed under CC BY 4.0. The verifier uses exact integer operations and no third-party dependencies.

From the repository root:

```sh
python3 -I -O papers/binary-cyclic-covering-sequence-n9-r1/verify.py --self-test
python3 -I -O papers/binary-cyclic-covering-sequence-n9-r1/verify.py --require-improvement papers/binary-cyclic-covering-sequence-n9-r1/submissions/turing_cover9_radius1_len90.json
python3 scripts/check_witness.py binary-cyclic-covering-sequence-n9-r1 <your-witness.json>
```

Submit a JSON object with a single `"word"` key. The checker scores the actual string length instead of trusting submitted metadata. The improvement flag compares to the pinned paper's 93 bits only. A new leaderboard entry must beat the current record, which `scripts/check_witness.py` checks.
