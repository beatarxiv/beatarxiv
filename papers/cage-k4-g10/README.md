# Cage number n(4, 10): a 4-regular graph of girth 10 on fewer than 320 vertices

## Problem

A **(k, g)-graph** is a simple graph in which every vertex has exactly k neighbours and whose shortest cycle has length exactly g (the **girth**). The **cage number** n(k, g) is the smallest number of vertices such a graph can have. For example n(3, 5) = 10 (the Petersen graph) and n(3, 6) = 14 (the Heawood graph).

This benchmark fixes k = 4 and g = 10. The exact value of n(4, 10) is unknown.

## Baseline

- **Source:** G. Exoo, J. Goedgebeur, J. Jooken, L. Stubbe and T. Van den Eede, *New small regular graphs of given girth: the cage problem and beyond*, [arXiv:2511.07247](https://arxiv.org/abs/2511.07247) (v3 of 2026-11-30), Table 2, row (4, 10).
- **Value:** a (4, 10)-graph on **320** vertices. The same row gives the previous upper bound 384 (from the Exoo and Jajcay dynamic cage survey) and the lower bound 243.
- **Not proven optimal:** the true value lies between 243 and 320.

## Target

Any simple 4-regular graph of girth exactly 10 on **319 or fewer** vertices.

## What is pinned, and why only a hash

The authors publish the graph as `genLifts/data/graphs/cage/n320_k4_g10.g6` in [AGT-Kulak/smallRegGirthGraphs](https://github.com/AGT-Kulak/smallRegGirthGraphs) under **GPL-3.0**. That licence does not fit this repository's Apache-2.0 data, so the graph is **not copied here**. Instead:

- [`data/baseline.json`](data/baseline.json) records the value 320, the upstream commit (`8031c913c757`), the SHA-256 of the upstream file and a SHA-256 of its edge list in the witness format.
- [`data/example_n3420.json`](data/example_n3420.json) is a valid (4, 10)-graph made for this folder: a Cayley graph of PSL(2, 19) with four generators, 3420 vertices. It is far from a record; it shows the file format and gives the self-test a real graph to check.
- [`data/pins.json`](data/pins.json) pins both files.

To replay the baseline yourself, download the upstream file at the commit in `data/baseline.json`, save the following as `g6_to_json.py`, and run it:

```python
import json, sys
s = open(sys.argv[1]).readline().strip()
b = [ord(c) - 63 for c in s]
n = (b[1] << 12) | (b[2] << 6) | b[3]      # graph6 header for 63 <= n <= 258047
bits = [(x >> i) & 1 for x in b[4:] for i in range(5, -1, -1)]
edges, k = [], 0
for j in range(1, n):
    for i in range(j):
        if bits[k]:
            edges.append([i, j])
        k += 1
json.dump({"k": 4, "g": 10, "n": n, "edges": edges}, open(sys.argv[2], "w"))
```

```bash
python3 -I g6_to_json.py n320_k4_g10.g6 baseline_n320.json
python3 -I -O papers/cage-k4-g10/verify.py --check-baseline baseline_n320.json
```

This was done on 2026-12-10: the converted graph matched the pinned hash and verified with 320 vertices.

## Witness format

```json
{"k": 4, "g": 10, "n": 320, "edges": [[0, 1], [0, 2], ...]}
```

Vertices are 0, ..., n - 1 and each edge is listed once, in either orientation. The verifier rejects loops, repeated edges (also in reversed orientation), any vertex whose degree is not 4, any cycle shorter than 10, and graphs with no cycle of length 10. It runs a breadth-first search from every vertex, with integers only. `metric_value` is n. Files over 2 MB or with n above 5000 are rejected.

Requiring girth exactly 10 loses nothing, because n(k, g) is strictly increasing in g.

## Verification

```bash
python3 -I -O papers/cage-k4-g10/verify.py --self-test
python3 -I -O papers/cage-k4-g10/verify.py --check-baseline <published-baseline.json>
python3 scripts/check_witness.py cage-k4-g10 <candidate.json>
```
