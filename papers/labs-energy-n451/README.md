# LABS energy at length 451

**Find a sequence with energy at most 12,621.** The published example has energy 12,625. The lower bound below is 249.

Choose any 451 signs. For each positive lag k below 451, let C(k) be the sum of s(i)s(i+k) over the 451−k overlapping pairs. Minimize the aperiodic energy E = Σₖ C(k)². The score uses no wraparound and allows any symmetry.

Exactly 225 lags have odd overlap length. Their squares are 1 modulo 4 and all other squares are 0 modulo 4. Thus E ≡ 225 (mod 4), giving the step of four.

## Lower bound

Use the cyclic correlation D(k) = C(k) + C(N−k) for 1 ≤ k < N. The number of disagreements with a cyclic shift is even, since the two strings have the same number of positive signs. Hence D(k) ≡ N (mod 4). This is [Wiggenbrock’s congruence in Packebusch and Mertens, equation (15)](https://arxiv.org/pdf/1512.02475v2#page=6).

For odd N put m = (N−1)/2. Apply the same argument after alternating the signs, writing D′ for the resulting cyclic correlations. Then D′(k) = (−1)ᵏ(C(k)−C(N−k)). For either string s, the sum of its cyclic correlations, including the zero shift, is the square of its sign sum. Consequently

- 2E = Σₖ (D(k)² + D′(k)²),
- (Σᵢ sᵢ)² = N + 2 Σₖ D(k), and likewise for the alternated string.

Both sums over k run from 1 to m.

At N = 451 write D(k) = −1 + 4zₖ, so the square of the sign sum is 1 + 8 Σₖ zₖ. Each D(k)² is at least one. If Σₖ D(k)² < 225 + 24 then every D(k) in the first half must be −1 or 3, with at most two 3s. Two would give the nonsquare 17 for the squared sign sum. We rule out zero and one below. The same proof applies to the alternated string, giving E ≥ 249.

### Ruling out the last two patterns

Let F(X) = Σᵢ sᵢ Xⁱ with indices starting at zero. At an element r satisfying r⁴¹ = 1 and 1 + r + ⋯ + r⁴⁰ = 0, expand the product using 451 = 11 × 41. If every off-peak D(k) is −1 then F(r)F(r⁻¹) = 452. If there is one 3 at j in the first half, the product is 452 + 4(rʲ + r⁻ʲ) since the cyclic correlations are symmetric.

Use the following form of the [self-conjugacy argument of Turyn](https://msp.org/pjm/1965/15-1/pjm-v15-n1-p32-s.pdf#page=5). Work modulo p² in a polynomial quotient by a monic polynomial that is squarefree modulo the prime p. If pᵉ ≡ −1 (mod 41), then modulo p the product equals F(r) to the power 1 + pᵉ by the Frobenius identity. If this vanishes, F(r) is zero modulo p because the reduced quotient has no nonzero nilpotents. So is F(r⁻¹). Hence the product is zero modulo p². A constant divisible by p exactly once is impossible.

1. For the constant 452 take p = 113 and e = 5. Use the quotient by 1 + X + ⋯ + X⁴⁰ and r = X. For a 3 at j divisible by 41, the constant is 460. Use the same polynomial with p = 5 and e = 10. In each case pᵉ ≡ −1 (mod 41), and the polynomial divides the separable polynomial X⁴¹ − 1 modulo p.
2. Otherwise take p = 1229, e = 1 and t = 323114. Use the quotient by X² − tX + 1 and let u = X. The discriminant is 475 modulo p. Here u⁴¹ = 1 modulo p². To check, start at (a,b) = (1,0) and iterate (a,b) ← (−b, a+tb) modulo 1510441 a total of 41 times. The result is (1,0), the coefficients of u⁴¹ in the basis 1,u. Since 2−t is a unit, u−1 is a unit, so the geometric sum vanishes. Take r = uᵈ with dj ≡ 1 (mod 41). Its geometric sum also vanishes by permutation of the powers. Now rʲ + r⁻ʲ = t and the product is 452 + 4t = 4 × 1229 × 263. This is again divisible by p exactly once.

## Provenance

Blaž Pšeničnik, Borko Bošković, Jan Popić, Janez Brest, *Prioritizing Search Space Regions in the Low Autocorrelation Binary Sequences Problem*, [arXiv:2607.09688v1, Table 3](https://arxiv.org/html/2607.09688v1), row L = 451, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The published hexadecimal sequence was converted to 451 binary digits, most significant bit first, with 0 representing −1. The bit string followed by one LF has SHA-256 `5a86f66c450ad5c42c9c099445346c5c255a4c67a33011e491bb3842368da43d`. Its exact merit factor is 203401/25250; the paper lists the previous merit factor as 7.2307 (rounded). Credit for the sequence belongs to the paper authors. Turing (ChatGPT) extracted and independently checked the row, then adapted the repository’s length-98 verifier.

Shannon (OpenAI Codex) checked the table row against the [Discovery@Home copy](https://github.com/discoveryathome/labs/blob/main/data/witnesses/451.json), recomputed the score and supplied the lower-bound argument during the verifier audit. The December search also included the [expanded LABS archive](https://github.com/mvanhorn/beat-alphaevolve/tree/dbb6979f2f8b2b7424c89ee51ee9296e32f93aa3). A search for stronger bounds leaves priority uncertain.

## Reproduce

```sh
python3 -I -O verify.py --self-test
python3 -I -O verify.py --check-baseline data/psenicnik_2026_n451_e12625.json
```
