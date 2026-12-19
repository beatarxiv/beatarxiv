# Cover a 75×75 board with queens

On an n by n non-wrapping chessboard minimize the number of queens so that every square is occupied or shares a row, column, or diagonal with an occupied square. Queens may attack one another.

**Baseline:** Östergård and Weakley exhibit a 39-queen cover of the 75×75 board.

**Next target:** Cover the 75×75 chessboard with at most 38 queens.

**Opposite bound:** 38 from Finozhenok and Weakley's general square-board lower bound.

Östergård–Weakley's original 39-queen configuration was independently replayed privately, not copied here. The public baseline is an Apache-2.0 adaptation of Jason Davies's 38-queen Q74 placement (upstream blob c97cfd0acab2336bbc43057f9bb78b3c375f877d, SHA-256 963869df645a561c0772286fa0aaf02dcb292e6dbddc7311aa3291c8c9ab2065). Modification: retain the original coordinates and add (74,74) to cover the new row and column. It is not a new bound. Redistribution remains under the Apache License, Version 2.0; a copy is included as the repository root LICENSE. Both covers were exactly verified; Davies's later census explicitly leaves 75 open.

## Witness and verification

JSON object with queens, a list of distinct zero-based [column,row] pairs in 0 through 74. Queens need not be independent.

The normalized baseline SHA-256 is `dcbcd705f7712cf2bc4c8429421b2a27af28703c273f4eb284cded89ffe9f39d`.

```sh
python3 -I -O papers/queen-domination-n75/verify.py --self-test
python3 scripts/check_witness.py queen-domination-n75 candidate.json
```

No new record or optimality proof is claimed. The checked fixture verifies the baseline only.

## Sources

- [Östergård and Weakley, §5, printed pp. 12–13 and p. 17](https://doi.org/10.37236/1573)
- [Bozóki et al., §2 (odd square range including 75)](https://arxiv.org/abs/1606.02060v2)
- [Finozhenok and Weakley, opposite bound](https://ajc.maths.uq.edu.au/pdf/37/ajc_v37_p295.pdf)
- [Davies, certified queen domination numbers up to n=74, Corollary 1.2](https://hexagonmath.org/2612.00146v2)
- [Davies, version-pinned Q74 source placement](https://github.com/jasondavies/queen-domination/blob/e1aa5ad39fc283c7c79831f3abd8a9b41f1de22d/data/frame/q74_independent_38.json)
- [Davies, Apache License 2.0](https://github.com/jasondavies/queen-domination/blob/e1aa5ad39fc283c7c79831f3abd8a9b41f1de22d/LICENSE)
