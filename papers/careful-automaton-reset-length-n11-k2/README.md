# An 11-state two-button reset puzzle

Among carefully synchronizing deterministic partial automata with n states and k letters, maximize the minimum length of a word defined on every currently active state that maps the full state set to a singleton.

**Baseline:** Cambie, de Bondt and Don, C²₁₁ in §2 and table in §9: 119.

**Next target:** Give an 11-state two-letter partial automaton whose shortest careful reset needs at least 120 letters.

**Opposite bound:** 2036 by counting distinct nonempty, nonsingleton subsets on a shortest route.

Every active state must have the chosen transition; undefined transitions do not remove tokens. FIFO breadth-first search through at most 2048 subset masks determines the minimum and rejects automata with no careful reset. An independent replay of the source rows found 119, whereas incorrectly discarding undefined states would return 9. The table's optimality within the construction family is not global optimality; the 2036 opposite bound is elementary, not claimed best.

## Witness and verification

JSON object with keys a and b, each a length-11 list. Entry i is the image of state i (0 through 10), or null if the letter is undefined there.

The normalized baseline SHA-256 is `e4826941fa0ac8eac8c7b053ae24db50023a0ae90ee0909b8490c2d0a9560e39`.

```sh
python3 -I -O papers/careful-automaton-reset-length-n11-k2/verify.py --self-test
python3 scripts/check_witness.py careful-automaton-reset-length-n11-k2 candidate.json
```

No new record or optimality proof is claimed. The checked fixture verifies the baseline only.

## Sources

- [Cambie, de Bondt and Don, §2 and §9](https://arxiv.org/abs/2108.13927v3)
- [de Bondt, Don and Zantema, §4 (prior 116 witness)](https://arxiv.org/abs/1801.10436v3)
