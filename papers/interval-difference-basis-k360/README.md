# A 360-mark interval difference basis

For a set of k distinct integer marks maximize the largest N for which each integer from 1 to N occurs as a difference of two marks, with no bound on the diameter and no modular wrap.

**Baseline:** Georgiev et al., Problem 6.7 and public AlphaEvolve artifact; prefix 49,109.

**Next target:** Choose 360 marks whose differences include every integer from 1 through 49,110.

**Opposite bound:** 64,620 from the number of unordered pairs of marks.

The input parameters from the published notebook (Git blob 0cdb812ada3b6053f749e05301a743fd191e8700) were used to independently construct integer marks: four blocks of 90 residues spaced by multiples of 8011. The normalized data adapt those parameters under Apache License 2.0, included as the repository root LICENSE. No notebook code is redistributed. All 64,620 pairs were checked; 52,071 positive differences are distinct, and 49,110 is the first absent. The published diameter is 55,033, larger than the covered prefix. The limit on coordinates is without loss: translate the minimum to zero and reduce gaps larger than 64,621 to 64,621; no pair crossing such a gap can affect a score at most 64,620. Uyar's separate finite inequality, if applied as stated, gives N≤53,235; the archival formal proof has not been locally replayed. The official opposite here uses the elementary argument.

## Witness and verification

JSON object with marks, exactly 360 distinct nonnegative integers including zero. The maximum accepted mark is 359×64,621. Score is one less than the first missing positive difference.

The normalized baseline SHA-256 is `7c0b10e549d8e1031c1f0912fa966fd3a265af6cb7fa39f53eddd8aa15f01baa`.

```sh
python3 -I -O papers/interval-difference-basis-k360/verify.py --self-test
python3 scripts/check_witness.py interval-difference-basis-k360 candidate.json
```

No new record or optimality proof is claimed. The checked fixture verifies the baseline only.

## Sources

- [Georgiev et al., Problem 6.7](https://arxiv.org/abs/2511.02864v3)
- [Google DeepMind, difference bases companion notebook, Data and verification](https://github.com/google-deepmind/alphaevolve_repository_of_problems/blob/main/experiments/difference_bases/difference_bases.ipynb)
- [Google DeepMind companion repository Apache License 2.0](https://github.com/google-deepmind/alphaevolve_repository_of_problems/blob/main/LICENSE)
- [Ali Uyar's reported stronger finite inequality](https://doi.org/10.5281/zenodo.24852178)
