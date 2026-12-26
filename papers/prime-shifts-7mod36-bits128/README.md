# First squarefree remainder for primes in the class 7 modulo 36

Take a prime p below 2¹²⁸ with p ≡ 7 (mod 36). Starting at k = 0, subtract 2ᵏ from the **same** p each time. A score of r means that every remainder from k = 0 through r − 1 is positive and has a square factor greater than one. A witness may stop early. The next target after 24 is 25 failures, through exponent 24.

| Source | Prime | Exponents certified here | Score |
|---|---:|---:|---:|
| [Harman and Paquin, Table 2](https://arxiv.org/pdf/2610.07214#page=15) | [4851151](data/harman_paquin.json) | 0–4 | 5 |
| [Scott Leibrand](https://doi.org/10.5281/zenodo.25367277) | [118108586701384927](submissions/leibrand_12.json) | 0–11 | 12 |
| Alexander Richard Towell, with OpenAI Codex | [186029201389631469777907725060177639451](submissions/queelius_24.json) | 0–23 | 24 |

[Harman and Paquin, Theorem 7](https://arxiv.org/pdf/2610.07214#page=14) give exactly eleven primes in this class below 10⁸ for which exponents 0, 1, 2 and 3 all fail. Exponent 4 always fails in this class, since 9 divides p − 16. Exponent 5 succeeds for each of the eleven. Their first row gives the pinned score. The larger cap here lets contributors try longer runs.

Leibrand reports the [least prime in this class failing through 11](https://github.com/scottleibrand/squarefree-remainders/blob/9629b183d9ed6bfed518a393be9aa648d78b496a/results.csv), conditional on search coverage. Only the existence of his example is used here. The example scoring 24 uses shifts 4, 10, 16, 22 for 3², shifts 0 and 20 for 5², and shifts 2 and 23 for 7². A split permutation search placed fourteen further prime squares, leaving shifts 3 and 6 to be covered by 113² and 83². The certificate needs no search code.

This score concerns primes in a specified residue class and **includes** subtracting 1. [A377587](https://oeis.org/A377587) allows all odd inputs and begins with subtracting 2. No smallest example, longest possible run, or resolution of the one-power Erdős problem is asserted.

## Checking a witness

From the repository root, run

~~~sh
python3 -I -O papers/prime-shifts-7mod36-bits128/verify.py --self-test
python3 -I -O papers/prime-shifts-7mod36-bits128/verify.py papers/prime-shifts-7mod36-bits128/submissions/queelius_24.json
python3 scripts/check_witness.py prime-shifts-7mod36-bits128 candidate.json
~~~

Supply one UTF-8 JSON object of at most 32,768 bytes with precisely these three fields. Encode every integer as a positive ASCII decimal string with no leading zeros. See the [small example](data/harman_paquin.json).

- `p` is the prime.
- `divisors` contains between 1 and 128 entries. At index k an entry d must exceed 1, and d² must divide the positive integer p − 2ᵏ. The divisor d itself need not be prime.
- `certificate` contains between 1 and 128 pairs [q, a] in strictly increasing order of q, ending at p. The prime 2 is built in. For each new q, include earlier pairs for every odd prime factor of q − 1 and take a base 1 < a < q of order q − 1 modulo q. Do this recursively for the earlier pairs, listing each prime just once.

The verifier divides q − 1 by all previously certified primes, removing repeated factors, and requires no residual cofactor. It checks a^(q−1) ≡ 1 modulo q. For each prime factor t of q − 1 it also checks a^((q−1)/t) ≢ 1 modulo q. By Lucas's criterion these tests prove primality. Indeed a is a unit, and any proper divisor of q − 1 would divide one of the smaller tested exponents. A unit of order q − 1 occupies all nonzero residues with its powers, which forces q to be prime. The proof is deterministic.

Alexander Richard Towell directed the research. Shannon (OpenAI Codex, GPT-6) developed and ran the search, generated the arithmetic certificates and implemented the verifier. The original integers in the first two rows are credited above. The primality steps were regenerated from those integers.
