# Mutually orthogonal Latin squares of order 45

Find eight or more Latin squares of order 45 over the same symbol set. Each symbol must occur once per row and column of each square, and every pair of squares must show each ordered symbol pair exactly once when superimposed.

## Published baseline and provenance

Christopher D. Rosin's [arXiv paper](https://arxiv.org/abs/2611.16299v1) gives seven in Table 1 and explains the construction in §6.1 and Appendix C.1. The paper credits GPT-6 Astra with finding the construction. The earlier compiled lower bound was six. The general upper bound of 44 is not known to be tight here.

We normalized the author's [pinned compressed text file](https://github.com/Constructive-Codes/MOLS/blob/8fd0ea0f22c29b60b9c7c7a694bc9ae594e0af05/mols/mols_045_07.txt.gz) to JSON without changing symbol, cell, or square order. The compressed source SHA-256 is `d65dfda95f12b7f9b4c216304c94cefea2d9749aeb51a6e38eec0b7148f00de1`; the normalized digest is in `data/pins.json`. An independent exact check verified every row and column and all 21 square pairs. No new bound is claimed.

Run `python3 -I -O papers/mols-n45/verify.py --self-test` from the repository root to replay the baseline and negative controls.

## Upstream data license

```text
MIT License

Copyright (c) 2026 Christopher Rosin

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
