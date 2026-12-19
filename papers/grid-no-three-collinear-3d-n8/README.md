# No three collinear in a cube: n=8

Choose as many distinct lattice points as possible in the 3-dimensional grid with coordinate values 0 through 7. No choice of three points may be collinear over the reals. The published witness has **94 points**. The next target is **95**.

All triples are checked via repeated unoriented primitive directions at their first point. Each of the n² lines parallel to a coordinate axis can contain at most two chosen points.

## Provenance

Aleksei Kudriashov, [Certified computations on no-three-in-line problems: exact values and witnesses in the cube, and the Guy-Kelly count in the plane](https://arxiv.org/abs/2609.25133v1), Part I, length-8 row; archived coordinates n8_94_c08_ord4_strata.txt. [Published artifact](https://github.com/iwasborninbali/a399138-witnesses/blob/d8b4e9f6e1734c02d4abfd3c6b498ac7e1023bcd/witnesses/n8_94_c08_ord4_strata.txt), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

The source artifact SHA-256 is 58794162b8127d9000f6c01ade3ad8e5b89a3bd82816a0ca11d975182e0b4179. The selected points were sorted, with space-separated coordinates and LF line endings before conversion to JSON; those normalized text bytes have SHA-256 077c426b2c89cdf45dc95b32f8c551092c5b241fa82be16c9c5457d1a450efe5. The JSON used by this verifier has a separate byte-level pin.

Later exact-instance sources and public tables were checked on December 10, 2026. No tighter comparable published witness was located. The baseline is not asserted optimal. AI assistance: Turing (ChatGPT) checked the source data independently and wrote the benchmark verifier.

## Replay

    python3 -I -O verify.py --self-test
    python3 -I -O verify.py data/baseline.json
