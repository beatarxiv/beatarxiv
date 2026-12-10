# `binary-poly-mul-mc-n5`

Unrestricted Boolean multiplicative complexity $\operatorname{MC}(\operatorname{Mul}_5)$ of 5-term binary polynomial multiplication $\operatorname{Mul}_5 : \mathbb{F}_2^{10} \to \mathbb{F}_2^9$.

- **Category:** `cs.CC` (Frontier)
- **Anchor:** G. Morse, *Unrestricted Boolean Multiplicative Complexity of Four-Term Binary Polynomial Multiplication* ([arXiv:2608.30238](https://arxiv.org/abs/2608.30238), Section 10).
- **Baseline:** `13` two-input AND gates (Montgomery division-free construction, pinned in `data/baseline_and13.json`).
- **Opposite bound:** `9` AND gates (from $\operatorname{MC}(\operatorname{Mul}_4) = 9$, Theorem 9.1 of `arXiv:2608.30238`).
- **Target:** `<= 12` AND gates in an unrestricted `{XOR, AND, NOT}` Boolean circuit.

## Verification

```bash
python3 -I -O papers/binary-poly-mul-mc-n5/verify.py --self-test
python3 scripts/check_witness.py binary-poly-mul-mc-n5 papers/binary-poly-mul-mc-n5/data/baseline_and13.json
```

`verify.py` evaluates the circuit over all $2^{10} = 1{,}024$ binary inputs in bit-parallel integer arithmetic and verifies exact equality with all nine product coefficients $c_k = \bigoplus_{i+j=k} a_i b_j$.
