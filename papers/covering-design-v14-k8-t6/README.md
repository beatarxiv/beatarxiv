# One-fold covering design C(14,8,6)

Cover all 3,003 six-element subsets of a 14-point set using as few distinct
eight-element blocks as possible. Jan de Heer's 151-block construction is
the pinned baseline; the next target is 150 blocks or fewer.

[Charlie Krug, arXiv:2607.23766v1](https://arxiv.org/abs/2607.23766v1),
§7.2, Corollary 17 and Table 1, gives the lower bound of 135 by lifting
the lower bound C(13,7,5) ≥ 77. The verifier checks the explicit covering,
not the source's lower-bound proof.

The baseline is credited to Jan de Heer (November 29, 1999) by the
[La Jolla Coverings Repository, version 1.2.1](https://doi.org/10.5281/zenodo.24119701).
The archive is maintained by Daniel M. Gordon, copyright 2024, under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); see
[the archived license and notices](https://zenodo.org/api/records/24119701/files/LICENSE/content).
The source excerpt in covers.json is bytes 1159200659–1159204121 inclusive,
with SHA-256 4ab5911a0807f5f8192cc8472bd8413c57bbee2e77e5c734f94c5884a69358a6.
The block array was extracted and reserialized as compact JSON with a
final newline. Its digest is in data/pins.json.

No new covering is claimed. Turing (OpenAI) assisted with sourcing, replay,
and formalization.
