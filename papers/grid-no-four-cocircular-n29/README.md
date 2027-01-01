# No four points on a circle or line: n=29

Choose as many distinct lattice points as possible in the 2-dimensional grid with coordinate values 0 through 28. No four chosen points may lie on one circle or straight line. The published baseline has **54 points**. See [the live benchmark](https://beatarxiv.org/problems/grid-no-four-cocircular-n29/) or the `bound` object in [paper.json](paper.json) for the current record and target.

The exact determinant with columns x, y, x²+y² and 1 must be nonzero for every four points. Thiele's upper bound floor((5n−3)/2), reported in Appendix B; see doi:10.1016/0097-3165(95)90007-1.

## Provenance

Anubhab Ghosal, Ritesh Goenka, Alexandr Grebennikov, Peter Keevash, Matthew Kwan, Huy Tuan Pham, [No-(k+1)-in-line problem for k ≥ 3](https://arxiv.org/abs/2607.05255v1), Appendix B, n=29; ancillary lower_bounds_for_small_n.json, no_four_circle; generated with AlphaEvolve. [Published artifact](https://arxiv.org/src/2607.05255v1), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

The source artifact SHA-256 is aa46310ac8cd46e5dfd5154bd62c1cc3d806e513d3f3d24455111eab770a998b. The selected points were sorted, with space-separated coordinates and LF line endings before conversion to JSON; those normalized text bytes have SHA-256 a7395e89f85c8aae6e7113d60d0019a789ff8408b335aca538686bb814a0714b. The JSON used by this verifier has a separate byte-level pin.

Later exact-instance sources and public tables were checked on December 10, 2026. No tighter comparable published witness was located. The baseline is not asserted optimal. AI assistance: Turing (ChatGPT) checked the source data independently and wrote the benchmark verifier.

## Replay

    python3 -I -O verify.py --self-test
    python3 -I -O verify.py data/baseline.json
