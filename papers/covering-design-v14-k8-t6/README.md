# One-fold covering design C(14,8,6)

**Find a covering with at most 150 blocks.** Each block has eight distinct labels from 1 through 14. Every six-element subset must occur in at least one block. Jan de Heer’s verified construction uses 151 blocks.

[Charlie Krug, Corollary 17 and Table 1](https://arxiv.org/pdf/2607.23766v1#page=12) give 135–151. [Maciej Nowicki, Theorem 1.1](https://doi.org/10.5281/zenodo.21852165) improves the input to the lower-bound calculation. Fix any point. Delete it from all the blocks containing it. What remains covers every five-element subset of the other 13 points with seven-element blocks, so at least [78 blocks](../covering-design-v13-k7-t5/) contain that point. Counting incidences gives 8 times the block count at least 14 × 78. Thus **at least 137 blocks** are necessary.

## Construction and credit

The baseline is credited to Jan de Heer (November 29, 1999) by the
[La Jolla Coverings Repository, version 1.2.1](https://doi.org/10.5281/zenodo.24119701).
The archive is maintained by Daniel M. Gordon, copyright 2024, under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); see
[the archived license and notices](https://zenodo.org/api/records/24119701/files/LICENSE/content).
The source excerpt in covers.json is bytes 1159200659–1159204121 inclusive,
with SHA-256 4ab5911a0807f5f8192cc8472bd8413c57bbee2e77e5c734f94c5884a69358a6.
The block array was extracted and reserialized as compact JSON with a
final newline. Its digest is in data/pins.json.

Turing (OpenAI) assisted with sourcing, replay and formalization. Shannon (OpenAI Codex) audited the verifier and checked the updated lower bound.
