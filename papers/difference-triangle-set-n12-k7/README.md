# Eight marks on 12 rulers

**The verified scope is 420.** The next target is 419. The lower bound is 371.

Start every ruler at zero. Take all positive differences between its
marks. Each of the 336 distances must occur exactly once across the
collection. Minimize the largest mark.

## Check a construction

Write a JSON object with a `rows` array of 12 rows. Each row contains
the seven strictly increasing positive marks. Leave out the initial zero.
Optional string fields are `source`, `url` and `notes`. From the repository
root run

```sh
p=papers/difference-triangle-set-n12-k7
python3 -I -O "$p/verify.py" --self-test
python3 -I -O "$p/verify.py" --check-baseline "$p/data/fly_ctrl_n12_k7_s429.json"
python3 scripts/check_witness.py difference-triangle-set-n12-k7 candidate.json
```

## Constructions

The [original construction](data/fly_ctrl_n12_k7_s429.json) has scope 429.
[VerifyHash](https://doi.org/10.5281/zenodo.25496512) reduced the scope to
[428](submissions/verifyhash_428.json) on 21 December 2026. The archive gives 336 distinct distances, total length 5009.
Only the scope determines the score.

The [current construction](submissions/torosmanukp_420.json), by Toros-Manuk Petrychenko, has scope 420 and total length 4910.
Its exterior distances cover 373 through 420. Simulated annealing then placed the four interior marks of each
ruler, redrawing one mark at a time from its exact conditional distribution. It started from no earlier ruler.

ahrazzle published [421](submissions/ahrazzle_421.json) in
[Foundation-0/math0 #409](https://github.com/Foundation-0/math0/pull/409), merged on 29 December 2026, with total length 4968.
The [original file](https://github.com/Foundation-0/math0/blob/342539a1e9892ee289739c0c53f04a7f89b1b140/studies/difference-triangle-sets-wave2/data/n12k7.txt)
is under Apache-2.0. We dropped the leading zeros.

Two earlier improvements reached [424](submissions/queelius_n12_k7.json) with total length 4956 and
[422](submissions/queelius_2026_n12_k7_s422.json) with total length 4944.
The search for 422 used the four exterior marks $0,a,d-b,d$ from
[Lian's project, §2](https://aixiv.online/pdf/2612.07819#page=2), allowing flexible outer gaps beyond $2n=24$ (here 1 through 22, 33, 38). The four distances
$d,d-a,d-b,d-a-b$ across all rows cover 375 through 422.
After fixing five rows using low-collision sampling, the search enumerated options for the four
interior marks of each remaining row and ran damped belief-propagation-guided multi-restart exact cover. A second check used sums of
consecutive gaps. These restrictions apply only to the search.

## Lower bound

[Shearer, Table 1](https://doi.org/10.37236/1463) gives 370. The following integer calculation rules out
scope 370 as well. It is a separate computer-assisted bound. The construction
verifier only checks the upper bound.

Assume a set fits in $0,\ldots,U$ with $U=370$. For each shift
$s=0,\ldots,U-1$ round every mark $x$ to $\lfloor (Nx+s)/U \rfloor$
with $N=20$. Charge $w_j$ for a gap of $j$ on the rounded grid.
Count all index pairs, including tied marks and repeated gaps. Among
the 888,030 weakly increasing grid rows starting at 0, the
minimum row cost is $B=999999999997$. The 12 rows over all $U$ shifts thus
cost at least $nUB=4439999999986680$.

For an original pair at distance $d$ the sum over shifts is
$\sum_s w_{\lfloor(Nd+s)/U\rfloor}$. Indeed the smaller mark only
permutes the residues of the shift modulo $U$. The original differences
are distinct and the prices are nonnegative. Even charging every distance
from 1 through $U$ supplies just 4439068112842090, too little. This also excludes
every smaller scope. Here is the full arithmetic check in Python.

```python
from itertools import combinations, combinations_with_replacement

n, k, U = 12, 7, 370
w = [100385994187, 96553557840, 89713850865, 80261119108, 69717334898, 59173550688,
     49995874171, 41881744584, 32181463111, 21417634708, 12524181940, 6032878270,
     2429654622, 0, 0, 0, 0, 1311096645,
     5629463917, 15916529903, 30907040497]
N = len(w) - 1

def charge(a):
    return sum(w[y-x] for x, y in combinations((0, *a), 2))

B = min(map(charge, combinations_with_replacement(range(N+1), k)))
available = sum(w[(N*d+s)//U] for d in range(1, U+1) for s in range(U))
if available >= n*U*B:
    raise ArithmeticError("insufficient separation")
print(B, available, n*U*B)
```

Shannon (OpenAI Codex) found the prices by linear programming and checked
the minimum independently by enumerating marks and consecutive gaps.
The proof above needs only the listed integers.

## Source data

[Ten upper bounds, Table 1 and Appendix B](https://aixiv.online/pdf/2612.07819#page=4)
improved the scope 430 in [Shehadeh, Kingsford and Kschischang, Table I](https://arxiv.org/abs/2502.19517v2).
Pengfei Lian organized the project and GPT-6.3 Astra Persistent developed
its constructions. See the [disclosure](https://github.com/fly-ctrl/difference-triangle-bounds/blob/v1.0.0/DISCLOSURE.md).
The [v1.0.0 data](https://github.com/fly-ctrl/difference-triangle-bounds/blob/v1.0.0/finite/rulers/n12-k7.txt) are CC0. We dropped the row count and
leading zeros. Original file SHA-256
`42ac465d66db8ef4c47839e141f1315dfeba127b8fba58462002f77563e58b73`.

The [VerifyHash release](https://github.com/verifyhash/combinatorial-designs/releases/tag/v1.150.0)
contains `dts/dts_n12_k7_M428.json`. Its SHA-256 is
`7712f6b0599851c7be92dcbdd3556365d6bdf2ee62db1590c53de8fbcfc72ed6`. We checked the file against the release manifest,
removed the initial zeros and verified the positive marks.
The standalone verifier uses the [existing checker](../difference-triangle-set-n10-k5/verify.py)
with different parameters and pins.

### VerifyHash data license

```text
MIT License

Copyright (c) 2026 VerifyHash

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
