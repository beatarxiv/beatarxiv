# Low autocorrelation binary sequences: energy at length $N = 112$ (`labs-energy-n112`)

## Problem

For a sequence $s_1, \dots, s_N$ with every $s_i \in \{+1, -1\}$, the aperiodic autocorrelation at shift $k \in \{1, \dots, N-1\}$ is

$$C_k = \sum_{i=1}^{N-k} s_i s_{i+k},$$

and its energy is

$$E = \sum_{k=1}^{N-1} C_k^2.$$

The goal is to minimize $E$ (equivalently maximize the merit factor $F = N^2 / (2E)$).
This benchmark fixes $N = 112$.

## Baseline

- **Source:** Z. Zhang, J. Shen, N. Kumar and M. Pistoia, *New Improvements in Solving Large LABS Instances Using Massively Parallelizable Memetic Tabu Search*, [`arXiv:2504.00987v2`](https://arxiv.org/abs/2504.00987v2) (CC BY 4.0), Table II, row $N = 112$.
- **Value:** energy **728** (merit factor $8.62$; previous best quoted by the paper: 788, merit factor 7.96).
- **Pinned witness:** [`data/zhang_2025_n112_e728.json`](data/zhang_2025_n112_e728.json), transcribed from hexadecimal `A0496A493FAECCC8AFC3D50E738F` (MSB-first, first 112 bits) and SHA-256 pinned in [`data/pins.json`](data/pins.json).
- **Not proven optimal.** Optimal energies are proven only for $N \le 66$ (Packebusch and Mertens, 2016; OEIS [A102780](https://oeis.org/A102780)).

## Target

Any sequence of length 112 with energy **below 728**. At length $N = 112$, every valid sequence has energy congruent to $\lfloor N/2 \rfloor \equiv 0 \pmod 4$, so the next achievable value is **724**.

## Witness format

A JSON object with one required key, `sequence`: a string of exactly 112 characters, each `1` (for $+1$) or `0` (for $-1$). Optional string keys `source`, `url` and `notes` are allowed (at most 300 characters each); anything else is rejected. Files larger than 4096 bytes are rejected.

```json
{"sequence": "1010000001001001...10001111"}
```

## Commands

```bash
python3 -I -O papers/labs-energy-n112/verify.py --self-test
python3 -I -O papers/labs-energy-n112/verify.py papers/labs-energy-n112/data/zhang_2025_n112_e728.json
python3 -I -O papers/labs-energy-n112/verify.py --check-baseline papers/labs-energy-n112/data/zhang_2025_n112_e728.json
python3 scripts/check_witness.py labs-energy-n112 my_candidate.json
```

The verifier uses exact integers only, prints `{"verified": true, "metric_value": E, ...}` on success, and exits non-zero on any error. Its `--require-improvement` flag requires $E < 728$ (the pinned paper baseline); `scripts/check_witness.py` compares against the live record.

## Not claimed

- 728 is the best published value verified from `arXiv:2504.00987v2`, not a proven minimum.
- A verified finite certificate is not journal peer review.

## References

- Z. Zhang, J. Shen, N. Kumar, M. Pistoia (2025), *New Improvements in Solving Large LABS Instances Using Massively Parallelizable Memetic Tabu Search*, [`arXiv:2504.00987v2`](https://arxiv.org/abs/2504.00987v2).
- T. Packebusch, S. Mertens (2016), *Low autocorrelation binary sequences*, J. Phys. A: Math. Theor. 49, 165001, [`arXiv:1512.02475`](https://arxiv.org/abs/1512.02475).
- B. Boskovic, F. Brglez, J. Brest, *git_labs archive*, <https://github.com/borkob/git_labs>.
