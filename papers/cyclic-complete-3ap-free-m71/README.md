# Minimum size of a complete 3-AP-free set modulo 71

Minimize the cardinality of an inclusion-maximal 3-term-progression-free subset of Z/71Z. The pinned 10-element set is 3-AP-free, and each of its 61 missing residues completes a progression with two members.

**Published baseline:** Csajbók–Nagy arXiv:2606.30186v1 Appendix A: complete 3-AP-free set of size 10. **Opposite bound:** 7 + 3 binom(7,2) = 70 < 71, since a pair blocks at most three outsiders. **Challenge:** Supply an inclusion-maximal 3-AP-free set of nine or fewer residues.

**Witness.** JSON object with points: a list of distinct integers from 0 through 70.

The pinned fixture is independently checked by `python3 -I -O verify.py --self-test`. Completeness means maximal by inclusion, not maximum size, and this is not the stronger R-complete variant in the other appendix column.

## Sources

- [Bence Csajbók and Zoltán Lóránt Nagy (2026)](https://arxiv.org/abs/2606.30186v1)
- [Csajbók and Nagy (2025), earlier paper on complete 3-AP-free sets](https://doi.org/10.1016/j.jcta.2025.106061)

Scouted and packaged with Turing (OpenAI) assistance. Original authors retain credit for the published mathematical results.
