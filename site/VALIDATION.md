# Verification & Trust Model (`beatarxiv/beatarxiv`)

Every benchmark in `beatarxiv` pairs a cited arXiv preprint with a maintainer-owned, zero-dependency
Python 3.10+ verifier (`papers/<id>/verify.py`).

## Rules for Accepted Bound Improvements

1. **Exact arithmetic / deterministic checks only:** Solver timeouts, unverified heuristics, or
   floating-point approximations without rigorous enclosures never count as verified bounds.
2. **Active under `python -O`:** Neither `verify.py` nor its `--self-test` rejection controls may
   rely on `assert` statements for validation.
3. **SHA-256 pinned baselines (`data/pins.json`):** Reference tables and prior-record witnesses
   are checksum-pinned and verified by `scripts/validate.py`.
4. **Protected contracts in external PRs:** CI rejects external PRs modifying `.github/**`,
   `AGENTS.md`, `docs/**`, `scripts/**`, `schemas/**`, `LICENSE`, `LICENSING.md`, `NOTICE`,
   existing `papers/*/verify.py`, existing `papers/*/data/**`, or existing `arxiv_id`, `arxiv_url`,
   `verification`, and `non_claims` fields.
5. **Advisory external CI:** Because running PR code is untrusted, maintainers re-run `verify.py`
   against the verifier and pinned data on `main` inside a credential-free sandbox before merging.
6. **Epistemic honesty:** Improvements are scoped strictly against the pinned arXiv baseline and
   published table; verified finite certificates do not claim journal peer review.
