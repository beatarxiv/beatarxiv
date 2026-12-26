# Constant-Weight Code `A(51, 10, 6)` / Partial Steiner Packing `P(2, 6, 51)`

Two binary words of length `51` and Hamming weight `6` have Hamming distance at least `10` if and only if their supports (as `6`-subsets of a `51`-element set) intersect in at most one point. Thus a constant-weight code with parameters `(n, d, w) = (51, 10, 6)` is identically a `(2, 6, 51)` packing design covering every unordered pair of points at most once.

By the Johnson / Schönheim bound, `A(51, 10, 6) <= floor(51/6 * floor(50/5)) = 85`, and equality (`85` blocks, covering all `1,275` pairs exactly once) is equivalent to the existence of a **Steiner system `S(2, 6, 51)`**—one of only three unresolved orders (`51, 61, 81`) left open by Kirill Khoruzhii ([`lemmata:2611.00006`](https://lemmata.iol.berlin/steiner-six-spectrum)).

- **Baseline:** **79** blocks (`1,185 / 1,275` pairs covered, `92.94%`), transcribed and verified from A. E. Brouwer's [`cwc/d10/a51.10.6.79H`](https://aeb.win.tue.nl/codes/cwc/d10/a51.10.6.79H) (2026-11-21; live cell `79c-85` on [`Andw.html`](https://aeb.win.tue.nl/codes/Andw.html)).
- **Next target:** **80** blocks.
- **Exact ceiling:** **85** blocks (`S(2, 6, 51)`).

## Witness and verification

JSON object `{"n": 51, "d": 10, "w": 6, "size": <optional int>, "codewords": [...]}`, where each codeword is either an integer bitmask in `[0, 2^51)` or a 51-character `"0"`/`"1"` string of weight `6`.

The pinned baseline SHA-256 is `bb3ef60d1edc41b0054e189f42ded03c4a88a39330b9c8a6eb0d404c3ee08a51`.

```sh
python3 -I -O papers/constant-weight-code-n51-d10-w6/verify.py --self-test
python3 scripts/check_witness.py constant-weight-code-n51-d10-w6 candidate.json
```

## Sources

- [A. E. Brouwer, Bounds for binary constant weight codes (`Andw.html`)](https://aeb.win.tue.nl/codes/Andw.html)
- [A. E. Brouwer, `cwc/d10/a51.10.6.79H`](https://aeb.win.tue.nl/codes/cwc/d10/a51.10.6.79H)
- [Kirill Khoruzhii (Nov 2026), On the Existence Spectrum of Steiner Systems `S(2,6,n)`](https://lemmata.iol.berlin/steiner-six-spectrum)
- [D. H. Smith, L. A. Hughes & S. Perkins (2006), Electron. J. Combin. 13 #A2](https://doi.org/10.37236/1175)
