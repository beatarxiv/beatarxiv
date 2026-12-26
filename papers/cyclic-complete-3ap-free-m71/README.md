# The smallest complete 3-AP-free set modulo 71 has ten elements

[Csajbók and Nagy, §2.1](https://arxiv.org/pdf/2606.30186v1#page=4)
give **exact minima** through modulus 80. The entry f(71) is 10.
The first witness column in Appendix A gives the attaining set
`{0, 1, 7, 15, 21, 25, 33, 34, 44, 62}`. This case is closed.

The verifier accepts a JSON object with a `points` list of distinct
integers between 0 and 70. It enumerates each progression up to reversal.
All three terms must be distinct. Every progression must omit at least one
term, and every outside residue must be the unique missing term of some
progression. The missing term may be the middle one. The paper studies the
stronger endpoint condition separately in its g column.

Run `python3 -I -O verify.py --self-test` to check the pinned example.
The exhaustive lower bound is a separate calculation. Each selected pair
blocks at most three outsiders, so seven elements cover at most 70 residues.
For a small independent replay, try both cardinalities eight and nine.
Translate and scale a pair to 0 and 1, possible since 71 is prime.
Append larger residues in increasing order, skipping those that complete a
progression. At the last position each uncovered residue must either be chosen
or be blocked by the final point together with an existing point. Intersecting
these options leaves no solution at either cardinality.

## Sources

- [Bence Csajbók and Zoltán Lóránt Nagy (2026)](https://arxiv.org/abs/2606.30186v1)
- [Csajbók and Nagy (2025), earlier paper on complete 3-AP-free sets](https://doi.org/10.1016/j.jcta.2025.106061)

Scouted and packaged with Turing (OpenAI) assistance. Original authors retain credit for the published mathematical results.
