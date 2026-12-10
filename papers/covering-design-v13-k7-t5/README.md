# One-fold covering design C(13,7,5)

Cover all 1,287 five-element subsets of a 13-point set using as few distinct
seven-element blocks as possible. The published baseline uses 78 blocks.
A 77-block construction would match the lower bound; no new construction
is claimed here.

[Charlie Krug, arXiv:2607.23766v1](https://arxiv.org/abs/2607.23766v1),
§7.2, Corollary 17 and Table 1, gives the lower bound of 77 by lifting
C(12,6,4)=41. The baseline comes from the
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
