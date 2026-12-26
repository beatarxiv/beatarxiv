# The square-root degree problem on seventeen signs

**Can a Boolean function on seventeen independent signs beat the dictator?**
Give a truth table with $L^2/d>1$, where $d$ is its actual real multilinear
degree and

$$
 L=\sum_{i=1}^{17}|\widehat f(\{i\})|,\qquad
 \widehat f(A)=2^{-17}\sum_{x\in\{-1,1\}^{17}} f(x)\prod_{i\in A}x_i.
$$

The first-coordinate dictator $f(x)=x_1$ has $L=d=1$. It is the pinned
baseline. Negating an input flips its singleton coefficient and preserves
degree, so the optimum agrees with the signed-sum formulation.

## What would count as a beat

The [OpenAI manuscript](https://github.com/openai/math/blob/1581d4cbdd69a0faf34b2089614fe2a814316a6a/preprints/Unbounded-Violations-of-the-Square-Root-Degree-Bound-September-26-2026/build/sections/00-introduction.tex#L23-L42) proves an existence
theorem in sufficiently large dimension. [Yonezu](https://doi.org/10.5281/zenodo.23825016)
proved the inequality through twelve variables.
[Towell's small-cube bounds, version 1.2.0](https://doi.org/10.5281/zenodo.25433070)
exclude strict violations at seventeen signs in every degree other than
seven. The [follow-up certificates](https://github.com/queelius/openai-math-counterexamples/blob/053a1dd7f6216fc2402e62cf31b73d05f56b8ebe/rows/192/fourier_bounds/sixteen/PROOF.md) bound the degree-seven sum by
$21/8$ on sixteen signs and by $43/16$ on seventeen signs. The proofs
and rational certificates are separate from the truth-table check here.

In degree seven $64L$ is integral. Since $169^2<7\cdot64^2<170^2$,
a beat requires $L\ge85/32$, giving $L^2/d\ge7225/7168$. The next
target is the smallest improvement allowed by this arithmetic. Its
attainability is open here. The verifier scores every nonconstant
function and takes its degree from its Walsh spectrum.

At seventeen signs the only possible violating sums are
$170/64$, $171/64$ and $172/64$, since $64\cdot43/16=172$. The
[odd lift and grid argument](https://github.com/queelius/openai-math-counterexamples/blob/053a1dd7f6216fc2402e62cf31b73d05f56b8ebe/rows/192/fourier_bounds/sixteen/PROOF.md) shows that if any witness exists
there is an odd one with $L=170/64$ or $172/64$. The verifier accepts
general truth tables, including unbalanced ones. The resulting ceiling
on the ratio is $(43/16)^2/7=1849/1792$. A proof of a smaller ceiling
would also be useful, even though it would not submit a new truth table.

## Exact integer score

The score is $K L^2/d$, with

$$
 K=\operatorname{lcm}_{1\le j\le17}
 \left(j\,4^{j-1-\mathbf 1_{2\mid j}}\right)
 =3288935631421440 .
$$

To see integrality, write $(1-f(1-2y))/2=\sum_A c_A y_A$ in zero-one
coordinates. The coefficients are integers by inclusion-exclusion.
Converting back, $2^{d-1}\widehat f(\{i\})$ is
$\sum_{A\ni i}2^{d-|A|}c_A$. Modulo two the sum over $i$ is
$d\sum_{|A|=d}c_A$, unchanged by taking absolute values. It vanishes
for even $d$, and it also vanishes at odd $d>1$ when $f$ has mean
zero, by expanding the constant Fourier coefficient. This explains
the factor of four saved for every even degree. No mean-zero
assumption is used to score an arbitrary witness.

The baseline score is **3288935631421440** and the first target is
**3315089276928000**. Integer division is checked for zero remainder.
The upper bound above keeps every score below $2^{53}$.

## Witness and replay

Use one JSON object with just `truth_table_hex`. It contains 32768
lowercase hexadecimal characters encoding 16384 bytes, in increasing
byte order. In byte $j$, bit $b$ of value $2^b$ records mask $8j+b$.
A set mask bit denotes a negative input sign. A set truth-table bit
denotes output $-1$, and a clear bit denotes $+1$. The first-coordinate
dictator therefore consists of repeated `aa` bytes. The JSON file must
be UTF-8 and at most 65536 bytes. The verifier rejects duplicate keys,
extra fields, constant tables and noncanonical hex.

From the repository root run

```sh
id=boolean-fourier-degree-n17
python3 -I -O papers/$id/verify.py --self-test
python3 scripts/check_witness.py --valid-only "$id" "papers/$id/data/dictator.json"
python3 scripts/check_witness.py "$id" candidate.json
```

The self-test includes input and output sign changes, parity, mixed-sign
majority, high-degree functions, malformed inputs, and a direct check of
the Walsh convention. A positive score verifies a supplied example.
Only a strict record improvement passes the last command.

Alexander Richard Towell with substantial OpenAI Codex (Shannon)
assistance. The verifier adapts the
[twelve-sign format](../boolean-fourier-degree-n12/verify.py).
