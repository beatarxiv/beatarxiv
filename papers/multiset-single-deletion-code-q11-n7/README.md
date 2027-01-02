# Eleven-symbol, length-seven multiset single-deletion codes

Maximize the size of a family of length-n multisets over q symbols such that no two codewords can become the same multiset after deleting one occurrence. Order is ignored and repeated symbols are allowed.

- **Baseline:** 1,768 length-seven multisets in one cyclic checksum class.
- **Next target:** Find at least 1,769 length-seven multisets whose one-deletion shadows are pairwise disjoint.
- **Opposite bound:** 1,773, by [Andrea Berdondini](https://github.com/beatarxiv/beatarxiv/issues/271). The earlier value here was 3,105, from v3 §9.2 Eq. (67).

The pinned class uses sum(i*c_i) ≡ 0 mod 11. All 8,008 possible deletion shadows occur once; this does not prove maximum size because shadow sizes differ. The v4 eventual optimality theorem does not settle this finite instance.

## Why at most 1,773

The certificate in [issue #271](https://github.com/beatarxiv/beatarxiv/issues/271) gives a weight to each multiset of size five, six and eight, depending only on its multiplicities. A multiset of size six or eight meets at most one codeword. One of size five can be extended by two different symbols to at most five codewords. Every possible codeword collects weight 420, and the total capacity is 745,085 = 420 × 1,774 + 5. With 1,774 codewords only 5 would be left over, but any leftover is at least 21, so 1,773 is the most.

We checked this with a separately written program.

## Witness and verification

JSON with words, an array of 11-entry nonnegative integer multiplicity vectors, each summing to seven.

The normalized baseline SHA-256 is `8182a7768ea4f904a82b30414213d30090652e770e15ec922e8ac3c2421b6d45`.

```sh
python3 -I -O papers/multiset-single-deletion-code-q11-n7/verify.py --self-test
python3 scripts/check_witness.py multiset-single-deletion-code-q11-n7 candidate.json
```

No new record or optimality proof is claimed. The checked fixture verifies the baseline only.

## Sources

- [Zabokritskiy, Proposition 2.3 and Eq. (2.2)](https://arxiv.org/abs/2607.13733v4)
- [Earlier explicit fractional upper bound, §9.2 Eq. (67)](https://arxiv.org/abs/2607.13733v3)
