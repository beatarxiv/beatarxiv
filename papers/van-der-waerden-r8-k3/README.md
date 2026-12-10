# Van der Waerden Number `W(8, 3)`

- **Source:** Younes Mouhib, *More lower bounds for Hales-Jewett and van der Waerden numbers*, [arXiv:2611.22205](https://arxiv.org/abs/2611.22205) (2026-11-17).
- **Problem:** Maximize `n + 1` (the certified lower bound on `W(8, 3)`) via an explicit 8-coloring of `{1, ..., n}` with no monochromatic 3-term arithmetic progression.
- **Pinned baseline:** `W(8, 3) >= 523` (`data/mouhib_2026_w8_3_522.json`, length-522 coloring from the arXiv ancillary `W_8_3_N522.json`).
- **Next target:** `W(8, 3) >= 524` (coloring of length `>= 523`).

## Verification

```bash
python3 -I -O papers/van-der-waerden-r8-k3/verify.py --self-test
python3 scripts/check_witness.py van-der-waerden-r8-k3 <candidate.json>
```
