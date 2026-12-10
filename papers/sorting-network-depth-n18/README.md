# `sorting-network-depth-n18`

Minimum parallel depth $D(18)$ of a sorting network on $n = 18$ channels.

- **Category:** `cs.DS` (Frontier)
- **Anchor:** C. Wang, *Depth-13 Sorting Networks for 28 Channels* ([arXiv:2511.04107](https://arxiv.org/abs/2511.04107), Table 1); baseline network restricted from T. Ehlers & M. Müller ([arXiv:1410.2736](https://arxiv.org/abs/1410.2736)).
- **Baseline:** `11` parallel layers (85 comparators, pinned in `data/baseline_depth11.json`).
- **Opposite bound:** `10` layers (Codish et al., 2019).
- **Target:** `10` parallel layers (which would settle $D(18) = 10$, the smallest open sorting-network depth).

## Verification

```bash
python3 -I -O papers/sorting-network-depth-n18/verify.py --self-test
python3 scripts/check_witness.py sorting-network-depth-n18 papers/sorting-network-depth-n18/data/baseline_depth11.json
```

`verify.py` checks wire disjointness in every layer and exhaustively evaluates all $2^{18} = 262{,}144$ binary inputs via the 0-1 principle in bit-parallel integer arithmetic.
