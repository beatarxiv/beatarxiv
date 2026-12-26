# Minimum comparator count for a 13-channel sorting network

**The minimum is 45 comparators.** [Tejasvi Singh Tomar, Theorem 1.1](https://doi.org/10.5281/zenodo.24845910) gives S(13) = 45. The count includes every compare-exchange operation. There is no restriction on parallel depth.

The [pinned example](data/baseline_size45.json) comes from [Bert Dobbelaere’s SorterHunter](https://github.com/bertdobbelaere/SorterHunter/blob/master/Networks/Sorters/Sort_13_45_10.json) under the MIT license. It uses 45 comparators and sorts all 8,192 binary inputs. The zero-one principle therefore gives a sorting network.

The verifier checks this upper bound. The matching lower bound comes from Tomar’s computer-assisted proof. The [Lean development](https://doi.org/10.5281/zenodo.23603571) is available separately and was not rebuilt in this audit.

## Witness Format

```json
{
  "n": 13,
  "comparators": [[0, 12], [1, 10], "..."]
}
```

Each comparator `[u, v]` must satisfy `0 <= u < v < 13`. Correctness is verified exhaustively across all `2^13 = 8,192` binary inputs via the 0-1 principle. `metric_value` is the number of comparators.

## Verification

```bash
python3 -I -O verify.py --self-test
python3 -I -O verify.py data/baseline_size45.json
```
