# Sorting network depth, 28 channels

- **Source:** Chengu Wang, *Depth-13 Sorting Networks for 28 Channels*, [arXiv:2511.04107](https://arxiv.org/abs/2511.04107), Theorem 1 (Section 3.3): a reflection-symmetric sorting network for 28 channels with 13 layers. Table 1 gives the previous upper bound 14 and the lower bound 10.
- **Problem:** Minimize the number of parallel layers of a comparator network that sorts every input on 28 channels.
- **Pinned baseline:** depth 13 (`data/wang_n28_depth13.json`, 159 comparators, converted from `paper/n28d13.txt` in the author's [repository](https://github.com/wcgbg/sorting-network-n28d13) at commit `41950ab`, MIT License, Copyright (c) 2025 Chengu Wang).
- **Next target:** depth 12.

The verifier is the `sorting-network-depth-n18` verifier with the channel count changed. Because 2^28 input vectors do not fit in one machine-friendly integer, it runs the same bit-parallel 0-1 check in 256 blocks of 2^20 inputs. It is exact and takes a few seconds on the baseline.

## Verification

```bash
python3 -I -O papers/sorting-network-depth-n28/verify.py --self-test
python3 scripts/check_witness.py sorting-network-depth-n28 <candidate.json>
```
