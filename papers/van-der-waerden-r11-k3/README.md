# Van der Waerden Number `W(11, 3)`

- **Source:** Younes Mouhib, *More lower bounds for Hales-Jewett and van der Waerden numbers*, [arXiv:2611.22205](https://arxiv.org/abs/2611.22205), Section 6, Table 2: `W(11, 3) > 1193` (previous value in the table: `> 1187`, Komkov).
- **Problem:** Maximize `n + 1` (the certified lower bound on `W(11, 3)`) via an explicit 11-coloring of `{1, ..., n}` with no monochromatic 3-term arithmetic progression.
- **Pinned baseline:** `W(11, 3) >= 1194` (`data/mouhib_2026_w11_3_1193.json`, the length-1193 coloring from `certificates/vdw/W_11_3_N1193.json` in the author's [certificate repository](https://github.com/ysmouhib/hj-vdw-reproducibility) at commit `e1b4876`, MIT License, Copyright (c) 2026 Younes Mouhib; letters mapped to integers).
- **Next target:** `W(11, 3) >= 1195` (coloring of length `>= 1194`).

The verifier is the `van-der-waerden-r8-k3` verifier with the number of colors and the baseline changed. It checks every 3-term progression with exact integer comparisons.

## Verification

```bash
python3 -I -O papers/van-der-waerden-r11-k3/verify.py --self-test
python3 scripts/check_witness.py van-der-waerden-r11-k3 <candidate.json>
```
