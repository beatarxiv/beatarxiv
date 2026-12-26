# Van der Waerden number W(13,3)

W(r,k) is the first interval length forcing a monochromatic k-term arithmetic progression in every r-coloring.

- **Baseline:** 2390 from a checked 2389-point coloring.
- **Next target:** Color [1,2405] without a monochromatic 3-term progression to certify W(13,3) ≥ 2406.
- **Opposite bound:** No useful numerical opposite bound pinned.

Independent exact replay tested 1,425,636 possible progressions. The scope is r=13 only; later improvements to adjacent color counts do not change this baseline.

## Witness and verification

JSON object with coloring, a nonempty string containing only letters a through m, at most 8000 positions. The score is length plus one.

The normalized baseline SHA-256 is `1c88ccafddc9065a967f7527ff938d1338591114ff782cd97aab1cb77078cd03`.

```sh
python3 -I -O papers/van-der-waerden-r13-k3/verify.py --self-test
python3 scripts/check_witness.py van-der-waerden-r13-k3 candidate.json
```

No new record or optimality proof is claimed. The checked fixture verifies the baseline only.

## Sources

- [Roldán-Pensado, Raggi and Garibay, Theorem 1.3 and Table 2](https://arxiv.org/abs/2611.41715v1)
- [Exact author coloring in best[13], pinned commit](https://github.com/mraggi/sidon-ramsey-verification/blob/6f2607208a3315d1db6bd29762575250f7f7c230/vdw/certificates.json)

## Published result

`submissions/sharpbound_2405.json` colors 2,404 integers, so **W(13,3) ≥ 2405**. sharpbound made it public on 17 December 2026 in [#108](https://github.com/beatarxiv/beatarxiv/pull/108) and then in [sharpbound/math](https://github.com/sharpbound/math/blob/55e1d70b59980bb9ebcd8f6eda4f9cad16c4f79c/witnesses/vdw_W_13_3_2405.json). The file is an unmodified copy, licensed by sharpbound under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) ([notice](https://github.com/sharpbound/math/blob/55e1d70b59980bb9ebcd8f6eda4f9cad16c4f79c/LICENSE)). It was public one day before the 2,402-point coloring by Scott Brown recorded here on 18 December. Between the baseline and these two, Horton (2,392 points) and Lodha (2,396 points) posted longer colorings, listed in Table 12 of [arXiv:2611.41715v2](https://arxiv.org/abs/2611.41715v2).

## Upstream witness license

The upstream witness data retains the following license and copyright notice.

```text
MIT License

Copyright (c) 2026 Edgardo Roldán, Miguel Raggi and Tania Garibay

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
