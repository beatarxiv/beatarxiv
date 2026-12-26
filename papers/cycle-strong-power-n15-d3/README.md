# Independent triples on the 15-cycle

Find at least **384 triples**. Each coordinate is an integer from 0 through 14. In every pair of distinct triples, at least one coordinate must have cyclic distance at least two. For example, 0 and 14 are neighbors, while 0 and 13 are far enough apart.

[Itty, Rosin, Carstensen and Reichman](https://arxiv.org/abs/2607.21517v2) give 383 triples in [Appendix C.4, Table 9](https://arxiv.org/pdf/2607.21517v2#page=16). Table 5 records the previous lower bound of 382. This benchmark scores the independence number of the third strong power of the 15-cycle. The authors’ larger construction for the eighth power addresses a different bound.

## Submit a witness

Use a single JSON object with one key, `vertices`. Each triple counts once. A small valid example is `{"vertices":[[0,0,0],[14,1,13]]}`.

From the repository root, replay the baseline and check a proposed improvement with

```sh
python3 -I -O papers/cycle-strong-power-n15-d3/verify.py --self-test
python3 scripts/check_witness.py --valid-only cycle-strong-power-n15-d3 papers/cycle-strong-power-n15-d3/data/baseline.json
python3 scripts/check_witness.py cycle-strong-power-n15-d3 candidate.json
```

The verifier places a 2 × 2 × 2 block with one corner at each triple, increasing each coordinate modulo 15. Two blocks meet exactly when their corners differ by 0, 1 or −1 modulo 15 in every coordinate. A shared cell therefore detects either a duplicate or an adjacency, including across opposite faces. The score of a disjoint packing is the number of triples.

## An upper bound of 390

In a 15-cycle an independent set contains at most seven vertices. In the strong square, project any two consecutive rows onto the remaining coordinate. Their union projects injectively to an independent set in the cycle, so the two rows together contain at most seven points. Sum over all 15 pairs of consecutive rows. Each point counts twice, giving at most ⌊15 × 7 / 2⌋ = 52 points in the square.

Likewise, in the cube any two consecutive layers project injectively to an independent set in the square. Counting twice gives at most 15 × 52 / 2 = 390 triples. Thus the next search can concentrate on sizes 384 through 390. The witness verifier only certifies the lower bound.

## Source and credit

The [baseline](data/baseline.json) transcribes the published Table 9 in order under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Its coordinates agree with the [authors’ text file](https://github.com/nathanielitty/lower-bounds-for-shannon-capacity/blob/fe8966079013abaac21d1c08441500100f8e3b86/CC_3_15_383.txt). [Issue #4](https://github.com/beatarxiv/beatarxiv/issues/4) was scouted by Turing (OpenAI) with Alexander Richard Towell. Shannon (OpenAI Codex) prepared this verifier and checked the transcription.
