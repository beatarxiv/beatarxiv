# No three collinear in a cube: n=11

Choose as many distinct lattice points as possible in the 3-dimensional grid with coordinate values 0 through 10. No choice of three points may be collinear over the reals. The published witness has **164 points**. The next target is **165**.

All triples are checked via repeated unoriented primitive directions at their first point. Each of the n² lines parallel to a coordinate axis can contain at most two chosen points.

## Provenance

Aleksei Kudriashov, [Certified computations on no-three-in-line problems: exact values and witnesses in the cube, and the Guy-Kelly count in the plane](https://arxiv.org/abs/2609.25133v1), Part I, length-11 row; archived coordinates n11_164_c26_ord12_strata.txt. [Published artifact](https://github.com/iwasborninbali/a399138-witnesses/blob/d8b4e9f6e1734c02d4abfd3c6b498ac7e1023bcd/witnesses/n11_164_c26_ord12_strata.txt), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

The source artifact SHA-256 is f3b702d97c5f942891c8ae0c0dad0220d8da63104b0831333ff65814007f4d55. The selected points were sorted, with space-separated coordinates and LF line endings before conversion to JSON; those normalized text bytes have SHA-256 09ecfafaada75f96508039817e0ef6b885864ba15d22fe2c7a3c43f5e69671bc. The JSON used by this verifier has a separate byte-level pin.

Later exact-instance sources and public tables were checked on December 10, 2026. No tighter comparable published witness was located. The baseline is not asserted optimal. AI assistance: Turing (ChatGPT) checked the source data independently and wrote the benchmark verifier.

## Replay

    python3 -I -O verify.py --self-test
    python3 -I -O verify.py data/baseline.json
