# Minimum Hamming distance of a ternary [25,5] Euclidean LCD code

**Closed at distance 14.** An, Hong, Kim and Lim give a ternary [25,5] Euclidean LCD code of this distance in [Proposition 4.1, C3,4, and Table 1](https://arxiv.org/abs/2601.20600v2). The [pinned generator](data/baseline.json) is a transcription of their matrix under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See also the [journal version](https://doi.org/10.3934/amc.2026048).

## Upper bound

The [Grassl/Brouwer tables](https://www.codetables.de/BKLC/BKLC.php?q=3&n=25&k=5) give 15 as the largest minimum distance for an unrestricted ternary linear [25,5] code. [Bouyuklieva and Dzhumalieva-Stoeva, Table A11](https://doi.org/10.3390/math13152491) list all 23 inequivalent ternary [25,5,15] codes. Each has a hull of dimension 5. The hull is the intersection of the code with its Euclidean dual. An LCD code requires this dimension to be zero, so its distance cannot exceed 14.

## Verification

The witness contains a `generator` matrix with 5 rows of 25 entries in {0, 1, 2}. The verifier checks that its Gram matrix is nonsingular over GF(3) and computes the minimum Hamming weight over all 242 nonzero messages. This establishes the lower bound. The classification supplies the upper bound separately.

```sh
python3 -I -O verify.py --self-test
python3 -I -O verify.py data/baseline.json
```
