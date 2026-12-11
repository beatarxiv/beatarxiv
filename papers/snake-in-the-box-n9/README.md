# Snake-in-the-box in dimension 9: a snake longer than 191

## Problem

Take the corners of a 9-dimensional cube: the 512 strings of nine bits, two corners being **adjacent** when they differ in exactly one bit. A **snake** is a path along the edges of the cube that never comes back next to itself: its corners are all different, and two corners of the path are adjacent only when one directly follows the other on the path. In graph terms it is an **induced path** (a path with no chords) in the hypercube graph Q_9. Its **length** is the number of edges, one less than the number of corners.

The **snake-in-the-box problem** (Kautz, 1958) asks for the longest snake in the n-dimensional cube. The answer is known for n up to 8: 1, 2, 4, 7, 13, 26, 50, 98 ([OEIS A099155](https://oeis.org/A099155)). Dimension 9 is the first open case.

## Baseline

- **Source:** P. Orland, L. Fagan, M. Tarquini, D. Passaro, M. Manko, E. Heyes, A. Gruen, G. Butbaia, J. Tan and S. Gukov, *New Snake-in-the-Box Records via Snakepit Surgery and Learned Construction*, [arXiv:2607.15270](https://arxiv.org/abs/2607.15270) (v3 of 2026-09-30), Table 1, row n = 9.
- **Value:** a snake of length **191**. The same row gives the previous record, 190 (Wynn, 2012), and the abstract says that record had stood for 14 years.
- **Not proven optimal:** the paper states that the optimum is known only through dimension 8. Its Eq. (7) (from Huang's sensitivity theorem) limits a snake in Q_9 to 256 corners, so the true maximum lies between 191 and 255. Sharper published upper bounds may exist and were not looked up.

## Target

Any snake in the 9-dimensional cube with **192 or more** edges.

## What is pinned

The paper prints one length-191 snake in Appendix E, and arXiv distributes v3 under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). That snake is the baseline witness:

- [`data/orland_appendix_e_length191.json`](data/orland_appendix_e_length191.json) holds the Appendix E transitions, copied unchanged from [arXiv:2607.15270v3, Appendix E](https://arxiv.org/html/2607.15270v3#A5), with the source and licence in the file. The construction is due to Orland and colleagues. The [exhibit](../../docs/exhibits/snake-in-the-box-n9.html) replays the same sequence, and a test keeps the two identical.
- [`data/baseline.json`](data/baseline.json) records the value 191, the witness file, its SHA-256 and, under `provenance`, the earlier hash-only pin described below.
- [`data/example_length114.json`](data/example_length114.json) is a valid snake of length 114 made for this folder by a one-minute random depth-first search. It shows the file format.
- [`data/pins.json`](data/pins.json) pins all three files.

`--self-test` verifies the Appendix E snake at length 191, checks its hash, and checks that each of the nine possible next steps at its end is rejected.

### Earlier pin: the authors' CSV, by hash only

The authors also publish their record snakes in `record_snakes.csv.zip` in [Math-AI-Caltech/Snake-in-the-Box](https://github.com/Math-AI-Caltech/Snake-in-the-Box). That repository has **no licence file**, so none of its snakes is copied here. Until 2026-12-11 this benchmark pinned only the SHA-256 of the first data row; `data/baseline.json` keeps that hash and the archive commit, and `--check-baseline` still accepts that row. The Appendix E snake is a different path: it equals CSV data row 93 after relabelling the coordinates.

The upstream file lists 131 different snakes of length 191 in dimension 9. Each of them is a valid witness of length 191. To replay the first row, download the archive at the commit in `data/baseline.json`, unzip it, save the following as `row_to_json.py`, and run it:

```python
import csv, json, sys
csv.field_size_limit(10**9)
with open(sys.argv[1], newline="") as fh:
    row = next(csv.DictReader(fh))      # first data row: n = 9, length 191
steps = [int(t) for t in row["actions"].split()]
json.dump({"n": int(row["n"]), "transitions": steps}, open(sys.argv[2], "w"))
```

```bash
python3 -I row_to_json.py record_snakes.csv csv_row1_length191.json
python3 -I -O papers/snake-in-the-box-n9/verify.py --check-baseline csv_row1_length191.json
```

This was done on 2026-12-10: the converted snake matched the pinned hash and verified with length 191, and all 131 rows verified as snakes of length 191. The audit of the hash-only pin, and the Appendix E transcription, are by Pico ([beatarxiv#64](https://github.com/beatarxiv/beatarxiv/issues/64)).

## Witness format

```json
{"n": 9, "transitions": [7, 1, 5, 2, 4, 7, 5, 0, ...]}
```

The path starts at corner 0 (all bits zero). Each entry of `transitions` is the position, from 0 to 8, of the bit flipped at that step. Starting at corner 0 loses nothing, because flipping a fixed set of bits everywhere moves any corner to corner 0 and maps snakes to snakes.

The verifier walks the path and rejects it if a corner is visited twice, or if any two corners that are not consecutive on the path differ in exactly one bit. It uses integers only. `metric_value` is the number of transitions. Files over 100 kB or with more than 511 transitions are rejected.

A closed loop (a *coil*) is not accepted: its last step returns to the start. Coils have their own records and are a separate problem.

## Verification

```bash
python3 -I -O papers/snake-in-the-box-n9/verify.py --self-test
python3 -I -O papers/snake-in-the-box-n9/verify.py --check-baseline papers/snake-in-the-box-n9/data/orland_appendix_e_length191.json
python3 scripts/check_witness.py snake-in-the-box-n9 <candidate.json>
```
