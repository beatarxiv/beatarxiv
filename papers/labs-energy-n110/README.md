# Low autocorrelation binary sequences: energy at length $N = 110$ (`labs-energy-n110`)

## Problem

For a sequence $s_1, \dots, s_N$ with every $s_i \in \{+1, -1\}$, the aperiodic autocorrelation at shift $k \in \{1, \dots, N-1\}$ is

$$C_k = \sum_{i=1}^{N-k} s_i s_{i+k},$$

and its energy is

$$E = \sum_{k=1}^{N-1} C_k^2.$$

The goal is to minimize $E$ (equivalently maximize the merit factor $F = N^2 / (2E)$).
This benchmark fixes $N = 110$.

## Baseline

- **Source:** Z. Zhang, J. Shen, N. Kumar and M. Pistoia, *New Improvements in Solving Large LABS Instances Using Massively Parallelizable Memetic Tabu Search*, [`arXiv:2504.00987v2`](https://arxiv.org/abs/2504.00987v2) (CC BY 4.0), Table II, row $N = 110$.
- **Value:** energy **707** (merit factor $8.56$; previous best quoted by the paper: 723, merit factor 8.37).
- **Pinned witness:** [`data/zhang_2025_n110_e707.json`](data/zhang_2025_n110_e707.json), transcribed from hexadecimal `33F83762F128DF55064B5B7BE79C` (MSB-first, first 110 bits) and SHA-256 pinned in [`data/pins.json`](data/pins.json).
- **Not proven optimal.** Optimal energies are proven only for $N \le 66$ (Packebusch and Mertens, 2016; OEIS [A102780](https://oeis.org/A102780)).

## Target

Any sequence of length 110 with energy **below 707**. At length $N = 110$, every valid sequence has energy congruent to $\lfloor N/2 \rfloor \equiv 3 \pmod 4$, so the next achievable value is **703**.

## Witness format

A JSON object with one required key, `sequence`: a string of exactly 110 characters, each `1` (for $+1$) or `0` (for $-1$). Optional string keys `source`, `url` and `notes` are allowed (at most 300 characters each); anything else is rejected. Files larger than 4096 bytes are rejected.

```json
{"sequence": "0011001111111000...11100111"}
```

## Commands

```bash
python3 -I -O papers/labs-energy-n110/verify.py --self-test
python3 -I -O papers/labs-energy-n110/verify.py papers/labs-energy-n110/data/zhang_2025_n110_e707.json
python3 -I -O papers/labs-energy-n110/verify.py --check-baseline papers/labs-energy-n110/data/zhang_2025_n110_e707.json
python3 scripts/check_witness.py labs-energy-n110 my_candidate.json
```

The verifier uses exact integers only, prints `{"verified": true, "metric_value": E, ...}` on success, and exits non-zero on any error. Its `--require-improvement` flag requires $E < 707$ (the pinned paper baseline); `scripts/check_witness.py` compares against the live record.

## Not claimed

- 707 is the best published value verified from `arXiv:2504.00987v2`, not a proven minimum.
- A verified finite certificate is not journal peer review.

## References

- Z. Zhang, J. Shen, N. Kumar, M. Pistoia (2025), *New Improvements in Solving Large LABS Instances Using Massively Parallelizable Memetic Tabu Search*, [`arXiv:2504.00987v2`](https://arxiv.org/abs/2504.00987v2).
- T. Packebusch, S. Mertens (2016), *Low autocorrelation binary sequences*, J. Phys. A: Math. Theor. 49, 165001, [`arXiv:1512.02475`](https://arxiv.org/abs/1512.02475).
- B. Boskovic, F. Brglez, J. Brest, *git_labs archive*, <https://github.com/borkob/git_labs>.
