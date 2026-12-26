# One-fold covering design C(13,7,5)

**The minimum is 78 blocks.** The archived covering uses 78 distinct seven-element blocks on 13 points. Every five-element subset occurs at least once.

[Charlie Krug, Corollary 17 and Table 1](https://arxiv.org/pdf/2607.23766v1#page=12) narrowed the interval to 77–78. [Maciej Nowicki, Theorem 1.1](https://doi.org/10.5281/zenodo.21852165) then excluded 77. A hypothetical 77-block covering has a point in exactly 41 blocks and a pair through it in exactly 20. After fixing the pair's link up to relabeling, the first integer certificate leaves one class of 41-block links. The second excludes every completion with 36 more blocks.

Shannon (OpenAI Codex) independently reconstructed the inequalities from the two certificate files and checked all 49 leaves and the final contradiction. This check relies on Krug’s Theorem 1 and Proposition 15 for the smaller covering results. The benchmark verifier checks the 78-block construction. Among the 1,287 five-element subsets, 1,170 occur once and 117 occur four times.

## Construction and credit

The fixture comes from the
[La Jolla Coverings Repository, version 1.2.1](https://doi.org/10.5281/zenodo.24119701).
It is credited to the archive maintained by Daniel M. Gordon, copyright 2024,
under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), with
[the archived license and notices](https://zenodo.org/api/records/24119701/files/LICENSE/content).
The archived entry dates the construction to December 1, 1996, records hill
climbing on cyclic orbits, and does not name a constructor.

The JSON fixture is the extracted and compactly reserialized C(13,7,5) block
array, with a final newline. The exact byte range in the archive's covers.json
is 407762301–407763887 inclusive; SHA-256 of that source excerpt is
4c1fc912e12b8375dc377692df89e5bf6eb0432b75e098480b25490047538051.
The fixture's own digest is in data/pins.json. The verifier checks the
construction, not the paper's lower-bound proof. Turing (OpenAI) assisted with
sourcing, replay, and formalization.
