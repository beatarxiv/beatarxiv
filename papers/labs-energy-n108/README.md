# Low autocorrelation binary sequences: energy at length $N = 108$ (`labs-energy-n108`)

## Problem

For a sequence $s_1, \dots, s_N$ with every $s_i \in \{+1, -1\}$, the aperiodic autocorrelation at shift $k \in \{1, \dots, N-1\}$ is

$$C_k = \sum_{i=1}^{N-k} s_i s_{i+k},$$

and its energy is

$$E = \sum_{k=1}^{N-1} C_k^2.$$

The goal is to minimize $E$ (equivalently maximize the merit factor $F = N^2 / (2E)$).
This benchmark fixes $N = 108$.

## Baseline

- **Source:** Z. Zhang, J. Shen, N. Kumar and M. Pistoia, *New Improvements in Solving Large LABS Instances Using Massively Parallelizable Memetic Tabu Search*, [`arXiv:2504.00987v2`](https://arxiv.org/abs/2504.00987v2) (CC BY 4.0), Table II, row $N = 108$.
- **Value:** energy **670** (merit factor $8.70$; previous best quoted by the paper: 702, merit factor 8.31).
- **Pinned witness:** [`data/zhang_2025_n108_e670.json`](data/zhang_2025_n108_e670.json), transcribed from hexadecimal `F2401F3D9FF1CF46D58D96AA959` (MSB-first, first 108 bits) and SHA-256 pinned in [`data/pins.json`](data/pins.json).
- **Not proven optimal.** Optimal energies are proven only for $N \le 66$ (Packebusch and Mertens, 2016; OEIS [A102780](https://oeis.org/A102780)).

## Target

Any sequence of length 108 with energy **below 666**. At length $N = 108$, every valid sequence has energy congruent to $\lfloor N/2 \rfloor \equiv 2 \pmod 4$, so the next achievable value is **662**.

## Witness format

A JSON object with one required key, `sequence`: a string of exactly 108 characters, each `1` (for $+1$) or `0` (for $-1$). Optional string keys `source`, `url` and `notes` are allowed (at most 300 characters each); anything else is rejected. Files larger than 4096 bytes are rejected.

```json
{"sequence": "1111001001000000...01011001"}
```

## Commands

```bash
python3 -I -O papers/labs-energy-n108/verify.py --self-test
python3 -I -O papers/labs-energy-n108/verify.py papers/labs-energy-n108/data/zhang_2025_n108_e670.json
python3 -I -O papers/labs-energy-n108/verify.py --check-baseline papers/labs-energy-n108/data/zhang_2025_n108_e670.json
python3 scripts/check_witness.py labs-energy-n108 my_candidate.json
```

The verifier uses exact integers only, prints `{"verified": true, "metric_value": E, ...}` on success, and exits non-zero on any error. Its `--require-improvement` flag requires $E < 670$ (the pinned paper baseline); `scripts/check_witness.py` compares against the live record.

## Published result

`submissions/discoveryathome_666.json` has energy **666**. The Discovery@Home LABS pilot made it public on 20 October 2026 in [discoveryathome/labs](https://github.com/discoveryathome/labs/blob/073ad8a9f415180c340dc9903f13f6de81047348/research/donor-60m-20261020/candidates/108.json) (commit by Douglas R. Colkitt). It is Zhang et al.'s published $N = 109$ witness with its first bit deleted. The sequence string is copied unchanged; only the JSON wrapper follows this board's witness format. The parent witness is CC BY 4.0 (arXiv:2504.00987v2), and the discoveryathome/labs repository is MIT licensed.

## Not claimed

- 670 is the best published value verified from `arXiv:2504.00987v2`, not a proven minimum.
- A verified finite certificate is not journal peer review.

## References

- Z. Zhang, J. Shen, N. Kumar, M. Pistoia (2025), *New Improvements in Solving Large LABS Instances Using Massively Parallelizable Memetic Tabu Search*, [`arXiv:2504.00987v2`](https://arxiv.org/abs/2504.00987v2).
- T. Packebusch, S. Mertens (2016), *Low autocorrelation binary sequences*, J. Phys. A: Math. Theor. 49, 165001, [`arXiv:1512.02475`](https://arxiv.org/abs/1512.02475).
- B. Boskovic, F. Brglez, J. Brest, *git_labs archive*, <https://github.com/borkob/git_labs>.
