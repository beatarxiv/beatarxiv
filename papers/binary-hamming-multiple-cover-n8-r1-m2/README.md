# Twofold radius-one cover of the binary 8-cube

Minimize the number of distinct binary length-n centers such that every length-n word lies in the closed Hamming ball of radius r of at least m centers.

**Baseline:** 64 by Hämäläinen, Honkala, Kaikkonen and Litsyn; recorded by Krotov and Potapov.

**Next target:** Cover all 256 binary words at least twice with at most 63 distinct centers.

**Opposite bound:** 61 reported by Hanyu Yang, Theorem 5 (Lean verification reported by author).

The fixture uses both cosets of the length-seven Hamming code corresponding to syndromes zero and one, then appends either eighth bit. All 256 words pass; 192 have multiplicity two and 64 have multiplicity three. The arXiv table gives an older lower bound of 59. The later archived lower bound 61 is credited to Yang; its Lean proof was not replayed here. The verifier imposes no symmetry requirement.

## Witness and verification

JSON object with centers, a list of distinct unsigned 8-bit integers. Each word is covered by the center itself and its eight single-bit neighbors.

The normalized baseline SHA-256 is `905ca157f17088adc97cf077612acecf5d48003a2936e506d92820a6319ba319`.

```sh
python3 -I -O papers/binary-hamming-multiple-cover-n8-r1-m2/verify.py --self-test
python3 scripts/check_witness.py binary-hamming-multiple-cover-n8-r1-m2 candidate.json
```

No new record or optimality proof is claimed. The checked fixture verifies the baseline only.

## Sources

- [Krotov and Potapov, §IV-B, Theorem 6 and historical bound table](https://arxiv.org/abs/1902.00023v3)
- [Hämäläinen et al., 1993, Table 5](https://doi.org/10.1007/BF01388486)
- [Hanyu Yang, Theorem 5; reported stronger opposite bound](https://doi.org/10.5281/zenodo.22217672)
