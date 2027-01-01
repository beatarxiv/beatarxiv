# The Mondrian art puzzle on a 100 by 100 square

Cut a 100 by 100 square into rectangles with whole-number sides. Every rectangle must be a different shape. Now make the areas as equal as you can. The **defect** is the largest area minus the smallest, and a smaller defect is better.

The rules, exactly:

1. Use at least two rectangles. The whole square on its own does not count.
2. The rectangles cover the square with no gaps and no overlaps.
3. No two rectangles are congruent. Turning a rectangle does not make it different, so 3 by 5 and 5 by 3 are the same shape and only one may appear.
4. Two different shapes may have the same area, such as 2 by 6 and 3 by 4.

A small example: a 3 by 3 square can be cut into 1 by 3, 2 by 2 and 1 by 2. The areas are 3, 4 and 2, so the defect is 2. That is the best possible for side 3.

The smallest defect for side `n` is `a(n)` in [OEIS A276523](https://oeis.org/A276523). A similar sequence, [A279596](https://oeis.org/A279596), allows a shape and its rotation together. That is a different problem.

## Baseline and target

- **Baseline:** defect 20, a tiling by [Oleg567](https://math.stackexchange.com/users/47993/oleg567) with 25 rectangles and areas from 390 to 410. It was [posted on Mathematics Stack Exchange](https://math.stackexchange.com/a/5153601) on 4 November 2026.
- **Target:** defect 19 or less.
- **Lower bound:** 10, from our own computer check, described below.

We found no proof that 20 is the best possible, and no tiling with defect 19. Either could be true.

## How hard is it?

The best defects we found for nearby sides are:

| Side | 96 | 97 | 98 | 99 | **100** | 101 |
| --- | --- | --- | --- | --- | --- | --- |
| Defect | 18 | 20 | 18 | 20 | **20** | 17 |

Sides 96 to 100 are from Oleg567's post. Side 101 is from the [MondrianPuzzle notes](https://github.com/HoustonWeHaveABug/MondrianPuzzle/blob/f04c69fe6ca025468ad5c03721a163cd18bebf13/mondrian_achievements.txt). We checked the tilings for sides 98, 100 and 101.

There are two reasons to think 20 can be beaten. Sides 98 and 101 already do better. Oleg567 also [says](https://math.stackexchange.com/questions/2041189/mondrian-art-problem-upper-bound-for-defect/5153601#comment11131660_5153601) the search was heuristic and may have missed some best values.

It is still not easy. That search was built for this puzzle and [usually took](https://math.stackexchange.com/questions/2041189/mondrian-art-problem-upper-bound-for-defect/5153601#comment11131684_5153601) up to two or three hours on 6 to 8 cores for sides up to 100. Two simple searches of our own, ten minutes in total on one core, got no lower than 32. They were only meant to show how hard the problem is.

Side 87 shows how these values move. OEIS lists 22. Oleg567 posted 18 on 4 November 2026. Few Shots contributors [zyaoii](https://github.com/few-shots/few-shots/pull/62) and [Abreto](https://github.com/few-shots/few-shots/pull/64) then recorded 18 on 12 November and 17 on 18 November. Their notes describe what worked and what did not.

On 1 January 2027 we looked for a defect below 20 at side 100. We read the whole Stack Exchange thread and the OEIS entry, and searched arXiv, Zenodo, GitHub, Few Shots and the [mondrian-heuristic](https://github.com/PhoenixSmaug/mondrian-heuristic) table. We found none. OEIS does not list side 100 yet, and the other tables still show 23 or 24. These values change quickly, so check again before you claim a record.

## Lower bound

No tiling has defect 9 or less. This is our own computer check. It has not been published. A reviewer who did not write it confirmed it with the shorter method below.

1. If the defect is 9 or less, the rectangles are different shapes whose areas lie within 9 of each other, and the areas add up to 10,000.
2. There are only 56 sets of shapes like that. Each has 2, 4, 5, 7 or 8 rectangles. Listing them and counting them by a separate method gave the same number.
3. For each set we tried every way to fill the square, always placing a rectangle in the lowest, leftmost gap. None of the 56 works. A Python program and a C program agreed.

There is a shorter way to rule out the 56 sets, without placing anything. Draw a line across the square through the inside of one rectangle. It crosses that rectangle and some of the others, and the lengths add up to 100. So each side of each rectangle must reach 100 by adding at most one side from each of the other rectangles. Bassen's report uses the same idea. All 56 sets fail this test. Codex found this check while auditing the page, and we ran it again. It takes about two seconds:

```python
from itertools import combinations
from collections import Counter
S = sorted((a*b,a,b) for a in range(1,101) for b in range(a,101))
def possible(P):
    for _,w,h in P:
        sums = {0}
        for _,a,b in P:
            if (a,b) != (w,h):
                sums |= {s+t for s in sums for t in (a,b)}
        if not {100-w,100-h} <= sums:
            return False
    return True

counts = Counter()
for m in range(1,5001):
    W = [r for r in S if m <= r[0] <= m+9]
    for k in range(2, min(len(W),10000//m)+1):
        if k*(m+9) < 10000:
            continue
        for P in combinations(W,k):
            if P[0][0] == m and sum(r[0] for r in P) == 10000:
                counts[k,possible(P)] += 1
print(counts)
```

It prints one count for each number of rectangles, and every count is marked `False`.

The first check also takes a few seconds, and you can redo it from the description above. For sides 3 to 14 the same programs gave the exact values listed on OEIS.

Others report more, or cover more sides:

- García-Colín, Leemans, Müßig and Roldán [proved by computer](https://doi.org/10.1016/j.dam.2024.09.021) that no square of side up to 1000 has a tiling with all areas equal.
- [Hannes Bassen's 2016 report](https://mathpickle.com/wp-content/uploads/2016/12/Bassen-Further-Insight-into-the-Mondrian-Art-Problem.pdf) finds no defect of 3 or less at side 100.
- The MondrianPuzzle notes list 15 as a lower bound for side 100. We did not check that.

## Submission

A submission is a JSON file with one key. Each rectangle is `[x, y, w, h]`: its corner nearest the origin, its width and its height.

```json
{"rectangles": [[0, 0, 100, 4], [0, 4, 82, 5], [82, 4, 18, 22], ...]}
```

```bash
python3 -I -O papers/mondrian-art-n100/verify.py --self-test
python3 scripts/check_witness.py mondrian-art-n100 candidate.json
```

The file may be at most 20,000 bytes. The checker accepts 2 to 210 rectangles. Neither limit rules out a legal tiling. The 208 smallest different shapes already need more area than the square has, and 207 rectangles fit easily in the file.

## Credit and licence

The pinned tiling is by Oleg567, from [this answer](https://math.stackexchange.com/a/5153601) to Ed Pegg Jr's question on Mathematics Stack Exchange. The answer shows it as [a labelled picture](https://i.sstatic.net/VWbqv6th.png). We read the sides from the labels and the positions from the picture, and changed nothing else. The result covers the square exactly and matches every line in the picture. The SHA-256 of the picture we read is `6c22b46bd20f1e55912b378ea41567316fda52b7eb7051cb56ee07f61e9c4066`.

`data/baseline.json` is licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), like the post it comes from. It is not covered by this repository's CC BY 4.0 default. If you share an adapted version, keep the credit and use the same licence.

The puzzle is by Gordon Hamilton (2015).
