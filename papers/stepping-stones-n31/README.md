# Stepping stones with 31 ones: count past 277

## Problem

Start with an empty square grid that goes on forever. Each cell has eight **neighbours**: the cells that share a side or a corner with it.

1. Put a stone marked **1** on each of **31** different cells. You choose the cells, and ones may touch.
2. Then place stones marked 2, 3, 4, ... **in this order**. Stone k must go on an empty cell where the stones already on the eight neighbours add up to exactly k. Stones placed later don't count for k. No stone is ever moved or removed.

Your score is the last number you place. The best possible score with n ones is a(n) in [OEIS A337663](https://oeis.org/A337663). The known values are a(1), ..., a(6) = 1, 16, 28, 38, 49, 60. We found no exact value for 31 ones.

Thomas Ladouceur and Jeremy Rebenstock invented the puzzle in 2020. Numberphile made a video about it, "Stones on an Infinite Chessboard".

## Baseline

- **Value:** a play that reaches **277**.
- **Who found it:** David Spencer, on 5 November 2022, shortly after the end of Al Zimmermann's Stepping Stones contest. The best play in the contest itself was 276, by Rafaël Bocquet.
- **Source:** the contest's [Final Report](https://azspcs.com/Contest/SteppingStones/FinalReport), in the list of improvements received after the contest ended. We read it on 1 January 2027.

## Target

Any legal play from 31 ones that places stone **278** or further.

## Why 277 looks beatable

We found no proof that 277 is the best score. These signs suggest that a better one exists.

- **The neighbouring records just fell.** On 23 December 2026 the report listed four improvements by Andreas Artmeier: 223 for 24 ones, 259 for 28, 266 for 29 and 274 for 30. It lists nothing new for 31 since 2022.
- **It is low next to its neighbours.** From 12 to 30 ones, the record grows by almost 9 on average for each extra one. From 30 to 31 ones it grows by only 3.
- **It is an older play with a small change.** In Spencer's play, stones 2 to 180 are in the same places as in Bocquet's 276. The newer plays for 28, 29 and 30 ones are close relatives of each other and are built differently. We found no play of that kind for 31 ones.

A simple search is not enough, though. We spent about ten minutes on one processor core. We gave the 274 play for 30 ones one extra 1, threw away part of its end, and placed the stones again at random. This reached 276 within seconds and then got stuck. The same search on the 277 play found nothing better.

## Where to start

- **Add one stone marked 1.** Take a good play for 30 ones and look for the best place for one more 1. For each size the report prints the latest record play. Older improvements are listed without their plays.
- **Redo the end.** Keep the first 100 or 200 stones and search again for the rest.
- **Save some ones for later.** The ones go down first, but while you search you can leave their places open. If a cell's sum is too small by 1, you can put a 1 next to it, as long as that 1 doesn't touch an earlier stone. So prefer plays that reach a high number with few ones.

## Upper bound

No play from 31 ones gets past **5649**. The argument is by Charlotte Darroch and Robert Gerbicz, from January 2022 ([note on OEIS](https://oeis.org/A337663/a337663_13.txt)). Here it is for 31 ones. Let m be the last stone placed.

1. When stone k is placed, every other stone on the board is smaller than k. So it takes at least two neighbours to add up to k, and the smallest is at most k/2. Step to that neighbour, and repeat from there. After at most four steps we are on a one or on a stone of at most m/16. Call these the small stones. Stones carry whole numbers, so the largest small stone is at most M, which is m/16 rounded down.
2. So every stone lies within four steps of a small stone, counting diagonal steps.
3. Count the cells within four steps of a small stone. A one reaches 9 × 9 = 81 cells. Now add the other small stones in increasing order. Each has two smaller neighbours, which are small stones too and already counted. Together those two reach all but at most 9 of the cells it reaches.
4. There are m - 1 stones above 1, and 31 ones. All of them sit on the counted cells. So (m - 1) + 31 <= 31 × 81 + 9 (M - 1). For m = 5650 we get M = 353, so the left side is 5680 and the right side is 5679. That is impossible. For larger m the left side pulls further ahead, because it grows by 16 each time the right side grows by 9.

The note on OEIS does not round m/16 down. Its formula, (1280n - 128)/7, gives 5650.

OEIS lists smaller bounds from other short notes: a(n) <= 155n by Tejo Vrush, which would give 4805, and a(n) < 86n + 32 by Jonathan F. Waldmann, which would give 2697. We have not checked those arguments, so they are not used here.

## What is in this folder

The contest site states no licence for the plays it prints, so the 277 play is **not copied here**.

- [`data/baseline.json`](data/baseline.json) records the value, who found it and when, where the play is printed, and a SHA-256 of the play. The hash stays the same if you shift, turn or mirror the play, or list the ones in another order.
- [`data/example_m188.json`](data/example_m188.json) is a weaker play from 31 ones that reaches **188**. A short search written for this folder found it without using any published play. It shows the file format.
- [`data/pins.json`](data/pins.json) holds the hashes of both files.

**The self-test does not replay the record.** It replays our example to 188. For the record it only checks that the stored value and hash agree, because we don't copy a play that has no licence. So a passing self-test does not show that 277 can be reached.

Claude, the AI agent that prepared this folder for Alexander Richard Towell, took the play from the report on 1 January 2027 and replayed it to 277. A second AI agent rebuilt it from the report the same day with its own program, and got the same score and the same hash. You can do it too, with the steps below. Two other entries pin their records in the same way: [`stepping-stones-n10`](../stepping-stones-n10/README.md) ([#200](https://github.com/beatarxiv/beatarxiv/pull/200)) and [`topswops-n41`](../topswops-n41/README.md) ([#202](https://github.com/beatarxiv/beatarxiv/pull/202)).

To replay the record, copy the play printed for n = 31 in the report's list of improvements after the contest into `record.txt`. The report writes each row of the grid in parentheses. A positive number is a stone, and -j stands for j empty cells. Save this as `raw_to_json.py`:

```python
import json, re, sys
ones, cell_of = [], {}
for r, row in enumerate(re.findall(r"\(([^()]*)\)", open(sys.argv[1], encoding="utf-8").read())):
    c = 0
    for v in map(int, row.split(",")):
        if v < 0:
            c -= v
            continue
        if v == 1:
            ones.append([r, c])
        else:
            cell_of[v] = [r, c]
        c += 1
stones = [cell_of[k] for k in range(2, max(cell_of) + 1)]
json.dump({"n": len(ones), "ones": ones, "stones": stones}, open(sys.argv[2], "w"))
```

Then run:

```bash
python3 -I raw_to_json.py record.txt record_277.json
python3 -I -O papers/stepping-stones-n31/verify.py --check-baseline record_277.json
```

## Submission

A submission is a JSON file:

```json
{"n": 31, "ones": [[1, 17], [4, 7], ...], "stones": [[8, 13], [9, 13], ...]}
```

- `ones` lists the 31 cells of the stones marked 1, each as `[row, column]`.
- `stones` lists the cells of stones 2, 3, 4, ... in order. The score, `metric_value`, is the number of the last stone, which is the length of `stones` plus 1.
- Rows and columns are integers from 0 to 9999. The grid has no edge, so shift your play until no coordinate is negative. If it is still too wide, close up the gaps as well: cut each run of empty rows or columns down to one. This makes no new neighbours, and every legal play then fits.

The verifier replays the game on an empty board. It accepts a file when all of these hold:

1. It is an object with exactly the keys `n`, `ones` and `stones`, and `n` is the integer 31.
2. `ones` has exactly 31 cells, all different. `stones` has 1 to 8000 cells.
3. For k = 2, 3, 4, ... in turn, the cell of stone k is empty, and the ones and smaller stones on its eight neighbours add up to exactly k.

The file can be at most 500,000 bytes of valid UTF-8 JSON. Duplicate keys, booleans, floats, strings in place of numbers, `NaN` and `Infinity` are rejected. You must use exactly 31 ones, but you can park a one you don't need far from the others.

```bash
python3 -I -O papers/stepping-stones-n31/verify.py --self-test
python3 -I -O papers/stepping-stones-n31/verify.py papers/stepping-stones-n31/data/example_m188.json
python3 scripts/check_witness.py stepping-stones-n31 <candidate.json>
```

The self-test replays the example and two plays that reach the proved best values for 2 and 3 ones, 16 and 28. It then checks that broken plays are rejected. They include stones out of order, a missing stone, a stone on an occupied cell, a wrong sum, a wrong number of ones, and malformed JSON.

## What this does not claim

- A verified play proves a lower bound on a(31). It does not prove that the play is the best.
- The Final Report still accepts improvements, and several arrived in December 2026. Read it again before you call 278 new.

## Sources

- Al Zimmermann's Programming Contests, [Stepping Stones Final Report](https://azspcs.com/Contest/SteppingStones/FinalReport) and [contest page](https://azspcs.com/Contest/SteppingStones) with the rules. No licence is stated.
- [OEIS A337663](https://oeis.org/A337663), revision #391 of 27 October 2026: definition, exact values for n <= 6, bounds and attached notes. It lists no record for 31 ones. Its best general lower bound, a(n) >= 6n + 24 for n >= 6 from a remark by Menno Verhoeven, gives 210.

The same puzzle with 10 ones is at [`stepping-stones-n10`](../stepping-stones-n10/README.md).
