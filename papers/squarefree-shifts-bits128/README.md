# Nonsquarefree shifts below 2^128

Choose **one odd integer** `1 < n < 2^128`. Try subtracting 2, 4, 8, 16 and so on, always from the same n. How long can the list of positive nonsquarefree remainders be without a gap?

For example, 29 − 2 = 27 and 29 − 4 = 25. They are divisible by 3² and 5². The following certificate earns 2.

```json
{"n": "29", "divisors": ["3", "5"]}
```

The score is the length of the certified prefix. Entry `k-1` must be an integer d greater than 1 with `d*d` dividing the **positive** remainder `n - 2**k`. The verifier allows composite d and repeated d. It ignores no gaps and requires no factorization of the cofactor. A certificate may stop early. Positivity implies the length is at most 127.

Use decimal strings for every number, including divisors. This keeps all digits when a web browser parses the JSON. Use ASCII digits without leading zeros or signs. The root object must have exactly the two keys shown above. The maximum file size is 8192 bytes.

## Relation to the published results

[Christian Hercher, Table 3](https://cs.uwaterloo.ca/journals/JIS/VOL28/Hercher2/hercher24.pdf#page=11) gives the [baseline integer](data/hercher_12.json) for twelve positive exponents in a study of odd numbers below 2^50. It also fits the larger 128-bit search range chosen here. We reconstructed the divisors independently.

[James Campbell Ross Stuart Kerr](https://doi.org/10.5281/zenodo.24889451) supplies an example for 13. [Scott Leibrand](https://github.com/scottleibrand/squarefree-remainders/blob/9629b183d9ed6bfed518a393be9aa648d78b496a/results.csv) supplies 14 and 15. [Alexander Richard Towell’s LeftToSolve ledger](https://github.com/queelius/lefttosolve-ledger/blob/b39d7508801de8b15997f8918ecaa03ea83f48ba/evidence/erdos11-a377587/README.md) supplies 17 and 19. All six certificates can be checked without relying on any exhaustive search.

A score r proves an upper bound on the least example a(r) in [OEIS A377587](https://oeis.org/A377587). For fixed r the scoreboard gives no extra credit for a smaller n. It does not certify minimality, a globally optimal run, or a solution to [Erdős problem 11](https://www.erdosproblems.com/11). The exponent starts at 1, so no condition is imposed on n − 1.

## Two witnesses

The [127-bit example](submissions/queelius_25.json) is `118243799041057426178634083173305874841`. In addition to its 25 positive shifts it satisfies `n ≡ 1 (mod 4)`, so the difference at exponent zero also has a square factor.

We fixed residues for 3², 5² and 7² at exponents 1, 4 and 2 respectively. Their repeats leave 16 free exponents. We split their primes into two groups of eight, paired permutation sums with a fixed-point filter and reconstructed the surviving candidates by exact arithmetic. This incomplete search suffices to find a witness. Verification uses only the integer and its divisor list.

The [128-bit example](submissions/queelius_26.json) is `197993299529896845748505386045789761427`. It scores **26**. Exponent zero is excluded here and matters for this example. The number n − 1 is squarefree.

For this run the squares of 3, 5 and 7 cover the positions starting at 2, 1 and 3 with respective periods 6, 20 and 21. We set positions 4, 15 and 17 aside and assigned fourteen other primes to the remaining positions in two groups of seven. The candidate passed the three extra checks with divisors 149, 449 and 109. The next target is 27 positive exponents.

## Check a candidate

From the repository root, use

```sh
python3 -I -O papers/squarefree-shifts-bits128/verify.py --self-test
python3 scripts/check_witness.py squarefree-shifts-bits128 candidate.json
```

The first command checks the pinned example and rejection controls. The second compares a witness with the current record in [paper.json](paper.json).

One search strategy assigns a small prime p to each position k and imposes `n ≡ 2^k (mod p²)`. Powers of two repeat with period 6 modulo 9, so a single choice can cover several positions. Combine compatible residues with the Chinese remainder theorem and check the size and parity of n. The verifier makes no assumptions about how the witness was found.

Alexander Richard Towell directed this benchmark effort. Shannon (OpenAI Codex, GPT-6) developed the verifier and prepared the data and text.
