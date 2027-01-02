# Kobon triangles with 51 lines

Draw 51 straight lines. They cut the plane into regions, and some of those regions are triangles. Make as many triangles as you can. This is the Kobon triangle problem, named after the Japanese puzzle expert Kobon (Kozaburo) Fujimura. The earliest statement we found is by [Gisaku Nakamura in 1977](https://orsj.org/wp-content/or-archives50/pdf/bul/Vol.22_10_613.pdf#page=3), who says that Fujimura posed it. The best count for `n` lines is `a(n)` in [OEIS A006066](https://oeis.org/A006066), whose table stops at `n = 50`. The exact value of `a(51)` is not known.

A triangle counts only if no other line cuts through it. Parallel lines are allowed, and so are points where three or more lines meet.

## Baseline and target

- **Baseline:** 818 triangles. This is Theorem 1.1 of [Alejandro Zarzuelo Urdiales](https://doi.org/10.5281/zenodo.23355255) at `n = 51`. His formula `floor(n(n-3)/3) + 1 + (n mod 2)` works for every `n >= 4`. He makes no claim of priority.
- **Best verified:** 828 triangles, by [torosmanukp](submissions/torosmanukp_828.json) on 2 January 2027.
- **Target:** 829 triangles.
- **Upper bound:** 833.

On 1 January 2027, before that result, we looked for more than 818 triangles in OEIS, arXiv, Zenodo, GitHub and a web search. We found none.

We found records of three short searches at 51 lines. None of them reached 818, and we found no search that started from an 818 drawing.

- Zarzuelo moved [one line at a time](https://github.com/alejandrozu/kobon-proof/blob/112409e2c62b78ecff7adcad49f1e014ea5f0773/experiments/2026-09-20/local-n051.json.search.json) in a drawing with 816 triangles. He tried 1,672,596 moves in three minutes and found no gain.
- He also [added one line](https://github.com/alejandrozu/kobon-proof/blob/112409e2c62b78ecff7adcad49f1e014ea5f0773/experiments/2026-09-20/hybrid-n051.json.search.json) to a 50-line drawing. He tried 686,297 positions in 33 seconds and reached 812.
- Rohith18p [added one line](https://github.com/Rohith18p/rsi-kobon-triangles/blob/f462d8e18aea2a458376c523c9b6c2980237071f/kobon-triangles/RESULTS.md) to a 50-line drawing with 792 triangles and reached 815.

## How 818 was beaten

The baseline comes from a general formula, and the searches above were short. At 39 lines the same formula gives 470, and [Parpalak and Utkin](https://github.com/ud1/kobon-solutions) have drawn 480. At 47 lines it gives 691, and [Fraser King](https://github.com/frasertheking/kobon-results) has drawn 701. That was the reason to try 51.

King's [far-line doubling recipe](https://github.com/frasertheking/kobon-results/blob/main/notes/far_doubling.md) led to the record. Take 25 lines that form 191 triangles, the most possible. Add one line far away, then 25 more lines in a narrow strip around it. The recipe promises `191 + 12 + 625 = 828` triangles if all 51 lines can be drawn straight. That last step means solving a linear program, and King writes that for most starting drawings it has no solution. torosmanukp solved it by letting the 25 starting lines move too, while keeping their 191 triangles. Their [51 straight lines](submissions/torosmanukp_828.json) form 828 triangles.

With 25 starting lines this recipe cannot give more than 828, because 191 is the most that 25 lines can form. Reaching 829 needs a different idea. Nothing here shows that 829 is possible.

## Where 833 comes from

Three times the number of triangles is at most `n(n-2)`. For 51 lines this is `51 * 49 = 2499`, which gives exactly 833.

If no two lines are parallel and no three meet in a point, the reason is short. Each line is crossed at 50 points, which leaves 49 bounded pieces between them. Every triangle uses three pieces, and no piece is a side of two triangles. Nakamura's 1977 article already gives this bound.

The bound also holds with parallel lines and shared crossing points. That is Theorem 2(3) of [Felsner and Kriegel (1999)](https://doi.org/10.1007/PL00009471), who refer to a proof by Roudneff for the details. [Wu and Peng (2026)](https://github.com/zxcipo753/kobon-triangles-sharp-congruence-upper-bounds) write out a full proof as Theorem 2 of a preprint. The verifier does not use this bound.

## Submission

A submission is a JSON file with one key:

```json
{"lines": [[9276, 100000, -6195], [27712, 100000, -18445], ...]}
```

Each entry `[a, b, c]` is the line `a*x + b*y = c`. Give exactly 51 different lines. All numbers must be integers with at most 1000 digits, and `a` and `b` must not both be 0. The file can be at most 200,000 bytes. If your search uses decimals, multiply the three numbers of a line by the same large number, round, and check the count again. The score is the number of triangular regions. It is counted with exact integers.

```bash
python3 -I -O papers/kobon-triangles-n51/verify.py --self-test
python3 scripts/check_witness.py kobon-triangles-n51 <candidate.json>
```

## Credit and licence

Zarzuelo's construction refines one by Füredi and Palásti (1984). We computed the lines in [`data/baseline.json`](data/baseline.json) from his description and rounded them to integers. They are not a copy of his files. To rebuild them:

1. For `i = 0, ..., 50` let `t = (i + 1/2) * pi / 51`, and take the line `sin(t) x + cos(t) y = sin(3t)`. These 51 lines form 816 triangles.
2. Replace each line `(a, b, c)` by `(h a - c, h b, c)` with `h = -1.49`. This redraws the picture in perspective and gains two triangles.
3. Multiply each line `(a, b, c)` by `100000 / max(|a|, |b|)`, or by minus that number if `a` is negative. Then round all three numbers to integers. Note that `c` is not part of the maximum, so it can be larger than 100000.

The data is under this repository's CC BY 4.0 licence. Zarzuelo's preprint is also CC BY 4.0.
