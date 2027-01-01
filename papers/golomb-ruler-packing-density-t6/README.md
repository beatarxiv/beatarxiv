# Limiting coverage by six-mark Golomb rulers

What fraction of the distances 1 through U can we cover with six-mark
integer rulers? All positive differences within and across rulers must be
distinct and at most U. Let P_t(U) count the maximum number covered
when each ruler has t marks.

**Goal.** Raise the guaranteed value of liminf P_6(U)/U. The score is
the lower bound multiplied by one billion and rounded down. The
[proof](#why-the-certificate-works) also gives existence of the limit for every fixed t.

The [baseline](data/baseline.json) uses the eight rows of scope 124 in
[Pau Garcia-Milà, v1.1, §1](https://doi.org/10.5281/zenodo.25544649),
transcribed from 124-949.txt (CC BY 4.0). Give each row weight one and
use a grid of span 125. The 120 positive differences are all distinct.
The peak load is one, giving 120/125 and a score of **960000000**.
The original source supplies a finite construction. Its conversion to
limiting coverage is a deduction here.

The [first improved mixture](submissions/queelius_grid.json) has 1,681 patterns
on span 1152. Its coverage is at least $6850084044025/7007299270464$.
This gives **977564077** parts per billion.
Shannon (OpenAI Codex) used HiGHS to adjust the weights and refined
the grid near patterns of positive weight. The verifier computes the
peak load exactly after rounding the weights to integers.

See [the live benchmark](https://beatarxiv.org/problems/golomb-ruler-packing-density-t6/) or the `bound` object in [paper.json](paper.json) for the current record and target.

## What to submit

Supply a JSON object of at most one MiB. Set `marks` to 6 and choose a
positive integer `span` N up to one million. Give 1 to 8,192 entries in
`patterns`. Each has an integer `weight` from 1 to 10^40 and a `pattern` of
six nondecreasing integers in [0,N] starting at zero. If the last mark
is N, both endpoints must be unique. Repeated marks and repeated
differences are allowed on the grid. In the resulting rulers they are
excluded by the argument below. Repeating a row adds its weight again.
Scaling all weights by the same positive integer leaves the score
unchanged, provided the input still meets the caps.

This small valid example has an interior maximum. Its coverage is
3/5, below the baseline.

```json
{"marks":6,"span":2,"patterns":[{"pattern":[0,1,1,1,1,2],"weight":1}]}
```

From the repository root, check your mixture against the live record.

```sh
python3 scripts/check_witness.py golomb-ruler-packing-density-t6 candidate.json
```

To search, try positive masses on a few hundred patterns, then add
patterns that avoid overloaded gaps. For a fixed span, bounding the loads
at chosen positions gives linear constraints on the masses. After solving,
check the exact peak on each interval and add a constraint at any missed
maximum. Only the final integer mixture is needed for verification.
The guarantee is asymptotic and gives no threshold for any finite U.

## Opposite bound

[Ma and Yi, §§3–5](https://arxiv.org/abs/2608.13739v1) study these
packings. Their displayed Fourier inequality forces an unused fraction of about 0.021542035 in the limit.
For this benchmark, [integer prices](data/prices.json) and the
[common-shift bound](#checking-a-separate-upper-bound)
give the following upper estimate.

* Width 480. The minimum over 219,050,929,097 patterns is 9,999,999,999,999.
* Coverage at most 625645900737215/639999999999936, so at most **977571719** parts per billion after flooring.

Two integer enumerations checked this minimum. The submission verifier
checks the lower certificate alone. It does not rerun the upper
computation. Neither endpoint is claimed sharp.

## Why the certificate works

This argument applies at any fixed $t\ge3$. Put $C=\binom t2$.
Each row $b$ has a positive integer weight $r_b$. Let $S=\sum_b r_b$.

### Computing the peak load

For every pair of indices $i<j$, add $r_b$ to $L_{b_j-b_i}$.
Double $L_0$ and $L_N$ after all rows have been counted. In a row ending
at $N$, also count the links between an endpoint and an interior mark.
For each interior index with mark $a$, add $r_b$ to both $A_a$ and
$A_{N-a}$, twice at the same index if $2a=N$. All counts include
multiplicities. Unused entries are zero.

For $0\le k<N$ and $0\le x\le1$ form

$$
Q_k(x)=(1-x)L_k+xL_{k+1}+x(1-x)(A_{k+1}-A_k).
$$

Let $D$ be the largest of these values. A maximum occurs at a knot, or
at $x=s/(2q)$ where $q=A_{k+1}-A_k$, $s=L_{k+1}-L_k+q$ and $0<s<2q$.
In the latter case the value is $L_k+s^2/(4q)$. Such an interval requires
$A_{k+1}>0$, so the verifier can visit just the occupied links and
compare exact fractions.

**Claim.** The limiting coverage is at least $CS/(ND)$.

### Turning a pattern into rulers

Fix the certificate and take $M=\lfloor U/N\rfloor$. Independently for
each index draw a uniform integer offset in $0,\ldots,M-1$. If the row
ends at $N$, sort its two outside offsets to put the larger one first.
Add the offsets to the marks $Mb_i$. For rows of span less than $N$,
the resulting span is at most $NM-1$. In a full-span row the unique
endpoints remain the extreme marks, and sorting the offsets makes the
span at most $NM$. Use absolute distances and sort the marks.

Give each of the $M^t$ ordered draws for $b$ mass
$M r_b/(D M^t)$. At a positive integer distance $d<NM$, put $d/M=k+x$
with $k$ integral and $0\le x<1$. Before dropping invalid draws, the
total mass counting $d$ with multiplicity is $Q_k(x)/D$.

To see this, multiply each pair's probability by $M$.

* An independent pair of grid gap $j>0$ contributes the triangular
  function $(1-|d/M-j|)_+$. At $j=0$ there are two signs, giving the
  doubled load.
* The two outer marks of a full-span pattern give twice that triangular
  function to the left of $N$. At $d=NM$ their contribution is only one,
  so the doubled load is still an upper bound.
* Consider a link from the first endpoint to an interior mark in a full
  row. The maximum of two offsets equals $u$ in $2u+1$ ordered draws.
  For a displacement $h/M$ to the right of the grid gap, summing
  $2u+1$ from $0$ to $M-h-1$ gives normalized load $(1-h/M)^2$.
  For a displacement $h/M$ to the left the complementary sum gives
  $1-(h/M)^2$. Complementing all offsets gives the same rule for a link
  to the last endpoint. Relative to a linear hat, the corrections on
  interval $k+x$ are $-x(1-x)$ at gap $k$ and $+x(1-x)$ at gap $k+1$.

Thus every distance has load at most one.

### From fractional to integral

Discard collisions of marks and repeated absolute distances within one
draw. Each such event entails one of a bounded number of nontrivial
linear equations in the offsets. Before sorting, a given equation holds
with probability at most $1/M$ by fixing all but one variable with a
nonzero coefficient. Sorting two offsets multiplies the probability of
any event by at most two. The discarded mass is therefore $O(1)$ as
$M\to\infty$ for this fixed certificate.

Take the distances $1,\ldots,U$ as vertices. Every surviving draw gives
a $C$-element edge. Combine weights of identical edges, retaining one
ruler per edge. The vertex loads show this is a fractional matching.
Two different distances require two different unordered index pairs.
Fix their signs and all offsets except an exclusive endpoint of each
pair. This leaves at most one assignment of the remaining two offsets,
even if the pairs share a mark. The probability for both distances is
$O_t(M^{-2})$, including the possible sorting. The total weight through
any two vertices is $O(M^{-1})$.

Apply [Kahn (1996), Theorem 1.5](https://onlinelibrary.wiley.com/doi/abs/10.1002/%28SICI%291098-2418%28199603%298%3A2%3C149%3A%3AAID-RSA5%3E3.0.CO%3B2-Y)
with the constant edge test one. The rank is fixed, the weighted
codegrees vanish and the fractional mass $W=MS/D-O(1)$ tends to infinity,
so the second moment is $W=o(W^2)$. There is a matching of size at least
$(1-o(1))W$. Its representative rulers have disjoint distances.
Multiply by $C$ and divide by $U$ to get the claim.

### Why the limit exists

Let $F_n$ maximize total nonnegative mass on **all** nondecreasing
patterns of width $n$ starting at zero, with raw pair-count capacities
$1/2$ at 0 and $n$ and 1 at other gaps. Do not double the counts in
this LP. Its optimum is rational and $CF_n\le n$ by summing capacities.
Use an optimum, cleared of denominators, on span $N=n+1$ so no row
touches the upper endpoint. The claim gives a lower bound $CF_n/(n+1)$.

For the other direction, translate the first mark of a ruler to zero.
Round each mark $a_i$ to $\lfloor na_i/U+r\rfloor$ using the same
uniform $r\in[0,1)$ for every mark. A pair at distance $d$ rounds to
gap $j$ with probability $(1-|nd/U-j|)_+$. Summing over all possible
positive $d$ bounds each expected load by $U/n$ times its capacity
plus at most two, by the Riemann sum for this triangular function.
Dividing the expected pattern counts by $U/n+4$ gives a feasible LP
point. Thus

$$
CF_n/(n+1)\le\liminf P_t(U)/U\le\limsup P_t(U)/U\le CF_n/n .
$$

The gap is at most $1/(n+1)$ for every fixed $n$. This proves existence
and gives a rational approximation procedure. The limit $\rho_t$ is
positive, for instance by putting positive feasible mass on the all-zero
pattern. For minimum scope $u=M(I,t-1)$ we have
$P_t(u-1)<CI\le P_t(u)$ and hence $u/I\to C/\rho_t$. This is the
question after Theorem 6 of [Kløve (1988)](https://doi.org/10.1109/18.2652).
Priority for this argument is uncertain.

### Checking a separate upper bound

For nonnegative integer prices $w_0,\ldots,w_n$, let $B$ be the minimum
of $\sum_{i<j} w_{b_j-b_i}$ over all the grid patterns above. Multiplying
each capacity by its price yields

$$
\rho_t\le \frac{C(2\sum_j w_j-w_0-w_n)}{2nB}
$$

when $B>0$. Recompute $B$ by fixing $b_1=0$ and enumerating every
nondecreasing $(t-1)$-tuple from $0,\ldots,n$, including repeated marks.
The number of patterns must be $\binom{n+t-1}{t-1}$. A different traversal
chooses nonnegative consecutive gaps summing to at most $n$. It may
restrict the first gap to be no larger than the last by reversal and
count strict inequalities twice. Each gap between marks is then a sum
of consecutive gaps. The two traversals agreed on the integer minimum.
This larger computation is separate from replay of the lower certificates.
