# Low autocorrelation binary sequences: energy at length $N = 114$ (`labs-energy-n114`)

## Problem

For a sequence $s_1, \dots, s_N$ with every $s_i \in \{+1, -1\}$, the aperiodic autocorrelation at shift $k \in \{1, \dots, N-1\}$ is

$$C_k = \sum_{i=1}^{N-k} s_i s_{i+k},$$

and its energy is

$$E = \sum_{k=1}^{N-1} C_k^2.$$

The goal is to minimize $E$ (equivalently maximize the merit factor $F = N^2 / (2E)$).
This benchmark fixes $N = 114$.

## Baseline

- **Source:** Z. Zhang, J. Shen, N. Kumar and M. Pistoia, *New Improvements in Solving Large LABS Instances Using Massively Parallelizable Memetic Tabu Search*, [`arXiv:2504.00987v2`](https://arxiv.org/abs/2504.00987v2) (CC BY 4.0), Table II, row $N = 114$.
- **Value:** energy **777** (merit factor $8.36$; previous best quoted by the paper: 817, merit factor 7.95).
- **Pinned witness:** [`data/zhang_2025_n114_e777.json`](data/zhang_2025_n114_e777.json), transcribed from hexadecimal `B6C3648DB19C8C387A9EAA8578000` (MSB-first, first 114 bits) and SHA-256 pinned in [`data/pins.json`](data/pins.json).
- **Not proven optimal.** Optimal energies are proven only for $N \le 66$ (Packebusch and Mertens, 2016; OEIS [A102780](https://oeis.org/A102780)).

## Target

Any sequence of length 114 with energy **below 761**. At length $N = 114$, every valid sequence has energy congruent to $\lfloor N/2 \rfloor \equiv 1 \pmod 4$, so the next achievable value is **757**.

## Witness format

A JSON object with one required key, `sequence`: a string of exactly 114 characters, each `1` (for $+1$) or `0` (for $-1$). Optional string keys `source`, `url` and `notes` are allowed (at most 300 characters each); anything else is rejected. Files larger than 4096 bytes are rejected.

```json
{"sequence": "1011011011000011...00000000"}
```

## Commands

```bash
python3 -I -O papers/labs-energy-n114/verify.py --self-test
python3 -I -O papers/labs-energy-n114/verify.py papers/labs-energy-n114/data/zhang_2025_n114_e777.json
python3 -I -O papers/labs-energy-n114/verify.py --check-baseline papers/labs-energy-n114/data/zhang_2025_n114_e777.json
python3 scripts/check_witness.py labs-energy-n114 my_candidate.json
```

The verifier uses exact integers only, prints `{"verified": true, "metric_value": E, ...}` on success, and exits non-zero on any error. Its `--require-improvement` flag requires $E < 777$ (the pinned paper baseline); `scripts/check_witness.py` compares against the live record.

## Published result

`submissions/thakrarsagar_761.json` has energy **761**. thakrarsagar made it public on 22 October 2026 in [discoveryathome/labs PR 7](https://github.com/discoveryathome/labs/pull/7) ([file at the pinned commit](https://github.com/thakrarsagar/labs/blob/7e015e8accc0cdbce48695dfb4c25a4d2f98d8e5/research/two-endpoint-20261022/results/best.json)). It is Zhang et al.'s published $N = 112$ witness with the prefix `01` prepended. The sequence string is copied unchanged; only the JSON wrapper follows this board's witness format. The parent witness is CC BY 4.0 (arXiv:2504.00987v2), and the discoveryathome/labs repository is MIT licensed.

## Not claimed

- 777 is the best published value verified from `arXiv:2504.00987v2`, not a proven minimum.
- A verified finite certificate is not journal peer review.

## References

- Z. Zhang, J. Shen, N. Kumar, M. Pistoia (2025), *New Improvements in Solving Large LABS Instances Using Massively Parallelizable Memetic Tabu Search*, [`arXiv:2504.00987v2`](https://arxiv.org/abs/2504.00987v2).
- T. Packebusch, S. Mertens (2016), *Low autocorrelation binary sequences*, J. Phys. A: Math. Theor. 49, 165001, [`arXiv:1512.02475`](https://arxiv.org/abs/1512.02475).
- B. Boskovic, F. Brglez, J. Brest, *git_labs archive*, <https://github.com/borkob/git_labs>.
