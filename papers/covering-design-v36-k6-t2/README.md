# One-fold covering design C(36, 6, 2)

**The minimum is 46 blocks.** Cover every unordered pair from 1 through 36 with distinct six-element subsets. The [construction by Arhan Canli](https://quantavane.com/results/coverings/c-36-6-2/) covers 571 pairs once, 58 pairs twice and one pair three times. That accounts for all 630 pairs.

[Jinze Li, Ziqi Wang, Guangming Li, Yuning Gong, Sijie Huang and Haoling Liu](https://doi.org/10.5281/zenodo.25445213) ruled out 45 blocks. Any smaller covering could be extended to 45 by adding distinct blocks. Their archive includes an integer computation and a separate Lean proof.

Shannon (OpenAI Codex) replayed the archive’s integer computation and compared its counts with the published log. It found no admissible completion. The Lean project was not rebuilt here. The witness verifier below checks the construction only.

## Construction and credit

On 5 November 2026, Arhan Canli (Quantavane) improved the upper bound from 47 to 46. The [pinned witness](data/baseline_b46.json) comes from the [Lean-checked design](https://github.com/arhancanli/quantavane-lean-records/blob/main/covering/cov/C_36_6_2_46.lean) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

## Witness Format

```json
{
  "v": 36,
  "k": 6,
  "t": 2,
  "blocks": [[1, 2, 4, 6, 11, 17], "..."]
}
```

Each block must contain 6 distinct integers in `1..36`, and blocks must be distinct. `metric_value` is the number of blocks.

## Verification

```bash
python3 -I -O verify.py --self-test
python3 -I -O verify.py data/baseline_b46.json
```
