# `fides-sbox-mc-n5`

Multiplicative complexity (AND-gate count) of the Fides-80 5-bit cryptographic S-box over `{XOR, AND, NOT}`.

- **Category:** `cs.CR` (Accessible / Warm-up)
- **Anchor:** E. Pohle, A. Abidin & B. Preneel, *Fast Evaluation of S-boxes with Garbled Circuits* ([arXiv:2405.20713](https://arxiv.org/abs/2405.20713), Appendix B-C, Figure 8).
- **Baseline:** `10` two-input AND gates (pinned in `data/baseline_and10.json`).
- **Opposite bound:** `5` AND gates (the 5 output bits are linearly independent modulo affine functions).
- **Target:** `<= 9` two-input AND gates in an `{XOR, AND, NOT}` Boolean circuit.

## Verification

```bash
python3 -I -O papers/fides-sbox-mc-n5/verify.py --self-test
python3 scripts/check_witness.py fides-sbox-mc-n5 papers/fides-sbox-mc-n5/data/baseline_and10.json
```

`verify.py` evaluates the circuit over all $2^5 = 32$ binary inputs in bit-parallel integer arithmetic and verifies exact equality with the Fides-80 5-bit S-box truth table.
