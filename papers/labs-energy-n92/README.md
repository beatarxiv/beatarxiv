# Low autocorrelation binary sequences, length 92 (energy below 490)

## Problem

Take a sequence $s_1, \dots, s_N$ in which every $s_i$ is $+1$ or $-1$. For each shift $k = 1, \dots, N-1$ its **aperiodic autocorrelation** is

$$C_k = \sum_{i=1}^{N-k} s_i \, s_{i+k},$$

which measures how much the sequence looks like a copy of itself moved $k$ places. The **energy** is $E = \sum_{k=1}^{N-1} C_k^2$. The low autocorrelation binary sequences (LABS) problem asks for the smallest energy at a given length $N$. The **merit factor** $N^2 / (2E)$ is the same score read the other way round: lower energy means higher merit factor.

Small example with $N = 5$: the sequence $+1, +1, +1, -1, +1$ (written `11101`) has $C_1 = 0$, $C_2 = 1$, $C_3 = 0$, $C_4 = 1$, so $E = 2$, which is the optimum for length 5.

This benchmark fixes $N = 92$.

## Baseline

- **Source:** Z. Zhang, J. Shen, N. Kumar and M. Pistoia, *New Improvements in Solving Large LABS Instances Using Massively Parallelizable Memetic Tabu Search*, [`arXiv:2504.00987v2`](https://arxiv.org/abs/2504.00987v2), Table II, row $N = 92$.
- **Value:** energy **490** (merit factor $92^2 / (2 \cdot 490) = 2116/245 \approx 8.64$). The paper quotes the previous best as 498 (merit factor 8.50), taken from the git_labs archive of Bošković, Brglez and Brest.
- **Not proven optimal.** The paper states that optimal sequences are proven only for $N \le 66$ (Packebusch and Mertens, 2016) and that it found its new values with a memetic tabu search on one GPU in under 48 hours.

## Target

Any sequence of length 92 with energy **below 490**. At a fixed length all energies are congruent mod 4 (each $C_k$ has the parity of $N-k$, and odd squares are $1 \bmod 8$), here $2 \bmod 4$, so the next possible value is **486**.

## What is pinned, and why only a hash

The paper's licence could not be read on 2026-12-10, so the paper's sequence is **not copied into this folder**. Instead:

- [`data/baseline.json`](data/baseline.json) records the baseline energy and the SHA-256 of the paper's sequence written as a string of `0` and `1`. The paper prints 2 sequences for this length; both hashes are pinned and either one passes `--check-baseline`.
- [`data/example_n92.json`](data/example_n92.json) is a valid sequence made for this folder (energy 1142, far from a record). It shows the file format and gives the self-test something real to check.
- [`data/pins.json`](data/pins.json) pins both files.

To replay the baseline yourself: copy the hexadecimal string from Table II, row $N = 92$, turn each hex digit into 4 bits (most significant bit first), keep the first 92 bits, save them as `{"sequence": "<92 characters>"}` and run `--check-baseline`. This was done on 2026-12-10: the transcribed sequence matched the pinned hash and scored energy 490.

## Witness format

A JSON object with one required key, `sequence`: a string of exactly 92 characters, each `1` (for $+1$) or `0` (for $-1$). Optional string keys `source`, `url` and `notes` are allowed; anything else is rejected. Files larger than 4096 bytes are rejected.

```json
{"sequence": "001111010110...1101"}
```

## Commands

```bash
python3 -I -O papers/labs-energy-n92/verify.py --self-test
python3 -I -O papers/labs-energy-n92/verify.py papers/labs-energy-n92/data/example_n92.json
python3 -I -O papers/labs-energy-n92/verify.py --check-baseline transcribed_paper_witness.json
python3 scripts/check_witness.py labs-energy-n92 my_candidate.json
```

The verifier uses integers only, prints `{"verified": true, "metric_value": E, ...}` on success and exits non-zero on any error. Its `--require-improvement` flag also requires $E < 490$, the paper baseline; `scripts/check_witness.py` compares a candidate with the live record instead.

## Literature check (2026-12-10)

No published energy below 490 at $N = 92$ was found in:

- the arXiv listing for 2504.00987 (versions v1 and v2 seen; the copy read was dated 2026-10-07, and a direct request for a v3 failed);
- the papers that cite it according to Semantic Scholar (arXiv 2611.22688, 2610.27329, 2607.09688, 2606.05311, 2603.04584, 2506.17391, 2504.03832): those opened report no energies for lengths 92 to 118;
- web searches for newer LABS records at lengths 92 to 120, which only turned up work on other lengths (for example arXiv 2607.09688 for lengths 450 to 573, and Computer Science 26(4), 2025, for lengths 128 to 256).

**Could not be checked:** the results folder of the [git_labs archive](https://github.com/borkob/git_labs) did not open, so it was not re-read for updates after the paper. The Quantum Optimization Benchmarking Library named in arXiv 2504.03832 keeps solution records that were not opened either, and OEIS was not reachable, so it was not searched.

## Not claimed

- 490 is a best-known value, not a proven minimum.
- Beating it here is a verified improvement over this paper's table; check the archive above before calling it a world record.

## References

- Z. Zhang, J. Shen, N. Kumar, M. Pistoia (2025), *New Improvements in Solving Large LABS Instances Using Massively Parallelizable Memetic Tabu Search*, [`arXiv:2504.00987`](https://arxiv.org/abs/2504.00987).
- T. Packebusch, S. Mertens (2016), *Low autocorrelation binary sequences*, J. Phys. A: Math. Theor. 49, 165001, [`arXiv:1512.02475`](https://arxiv.org/abs/1512.02475).
- B. Bošković, F. Brglez, J. Brest, *A GitHub archive for solvers and solutions of the labs problem*, <https://github.com/borkob/git_labs>.
