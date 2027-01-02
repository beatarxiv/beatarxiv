# Peaceable queens on the 43 by 43 torus

Two armies of queens, white and black, share a 43 by 43 chessboard. No queen may attack a queen of the other colour. Queens of the same colour may attack each other. The armies must be equal, and the goal is to make them as large as possible.

The board wraps around. A queen that leaves through one edge comes back in on the opposite edge, like the ship in some old video games. This is true of her diagonals too. A board like this is called a torus. The best army size on an `n` by `n` torus is `a(n)` in [OEIS A279405](https://oeis.org/A279405). The exact value for `n = 43` is not known.

The ordinary board, where diagonals stop at the edge, is a different problem ([OEIS A250000](https://oeis.org/A250000)). Its answers do not carry over.

## Even boards have an exact formula

[Jan Philipp Harries](https://github.com/jphme/math-problems/tree/main/peaceable-queens-even-torus) gives an exact formula for every even `n`, with a proof checked in Lean. It gives 231 for `n = 42` and 256 for `n = 44`. We checked that the formula agrees with OEIS at every even size up to 22, but we did not rerun the proof.

We found no such formula for odd `n`. Odd boards hold fewer queens than even boards of about the same size. The OEIS table lists every size up to 18. A [computer proof from December 2026](https://doi.org/10.5281/zenodo.24943980) by jdubian815 gives 32 for `n = 19`. We found no exact value for a larger odd size.

## Baseline and target

- **Baseline:** 162 queens of each colour, by [Katie Clinch, Matthew Drescher, Tony Huynh and Abdallah Saffidine](https://arxiv.org/abs/2406.06974) (Appendix A, 2024).
- **Target:** 163 of each colour.
- **Upper bound:** 205.

**162 is a published search result.** The authors found it by local search, and we found no proof that it is optimal. No queen of either colour can be added to their board, so a better board must move some queens.

On 1 January 2027 we looked for a later value at `n = 43` in OEIS, in the papers that cite this one, and on arXiv, Zenodo and GitHub. We found none.

## Why it may be improved

The value looks low beside its neighbours in the same table:

| Side of the board | 37 | 39 | 41 | **43** | 45 | 47 | 49 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Queens of each colour | 126 | 144 | 156 | **162** | 184 | 197 | 212 |

From 41 to 43 the army grows by 6. From 43 to 45 it grows by 22. The authors say their search usually finds armies of about `n²/11`, which would be 168 here. They also see no regular pattern, and 53 comes out below 51 in their table. So the dip is a reason to try this size. It does not prove that 163 is possible.

Reaching 162 is quick, and passing it is not. On 2 January 2027 we ran a simple search eight times for five minutes each. Every run reached 162 and none reached 163. You will probably need a new idea, not only more time.

## Upper bound

Two equal armies can have at most `floor(43²/9) = 205` queens each. (One army can be larger if the other is smaller, but the score counts the smaller one.) The bound comes from a [2026 preprint by the Mutuo Research AI scientist](https://doi.org/10.5281/zenodo.24415850), which proves `n²/9` for every odd `n`. It is not refereed. We read the proof and found no gap.

The refereed bound is weaker. Theorem 1.4 of Clinch et al. gives `n²/8`, which is 231 here. The verifier uses neither bound.

## Submission

A submission is a JSON file with one key:

```json
{"board": ["...W..W....W..........W..W..W..............", ...]}
```

Give 43 rows of 43 characters each: `W` for a white queen, `B` for a black queen and `.` for an empty square. The armies may have different sizes, and the score is the size of the smaller one. The file can be at most 20,000 bytes. The verifier numbers rows and columns from 0 to 42. Two squares share a diagonal when `row + column` or `row - column` agrees modulo 43.

```bash
python3 -I -O papers/toroidal-peaceable-queens-n43/verify.py --self-test
python3 scripts/check_witness.py toroidal-peaceable-queens-n43 <candidate.json>
```

## Starter search

[`starters/toroidal-peaceable-queens-n43.py`](../../starters/toroidal-peaceable-queens-n43.py) is a short Python search that reaches the record. Run it, check what it writes, then improve it. The comment at its top says what it has not tried.

```bash
python3 starters/toroidal-peaceable-queens-n43.py ../queens.json
```

## Credit and licence

The 162-queen board is by Clinch, Drescher, Huynh and Saffidine. We read the squares from the `n = 43` figure in the source files of arXiv:2406.06974v3 and wrote them as text in [`data/baseline.json`](data/baseline.json). Nothing else was changed. The paper and the board are under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
