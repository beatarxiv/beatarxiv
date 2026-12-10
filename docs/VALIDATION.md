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
4. **Allow-listed PR scope:** `scripts/check_pr_guard.py` runs from the trusted base commit.
   An outside PR may only add or modify `papers/<id>/paper.json`, `papers/<id>/README.md`,
   `papers/<id>/submissions/*.json`, `CONTRIBUTORS.md`, and the author's own
   `profiles/<login>.json`; a new paper folder may also add `verify.py` and `data/*.json`, and a
   PR may add (never modify) a `families/<family>.json`.
   Everything else is blocked, as are deletions, renames, and executable files. These fields of
   an existing `paper.json` are locked: `arxiv_id`, `arxiv_url`, `primary_doi`, `title`,
   `authors`, `published_date`, `verification`, `non_claims`, `bound.paper_baseline`,
   `bound.direction`, `bound.metric_name`, `problem`, and `aliases`.
5. **Advisory external CI:** Because running PR code is untrusted, maintainers re-run `verify.py`
   against the verifier and pinned data on `main` inside a credential-free sandbox before merging.
6. **Epistemic honesty:** Improvements are scoped strictly against the pinned arXiv baseline and
   published table; verified finite certificates do not claim journal peer review.
7. **Derived frontier:** `bound.best_verified`, `bound.next_target`, and `status` must equal the
   values derived from the paper baseline, `literature_records`, `verified_improvements`, and
   the optional `bound.target_step` (`scripts/sync_frontier.py` writes them). Every record's
   witness is replayed, and a verified improvement must strictly beat everything recorded on or
   before its date.
8. **Record-aware checks:** a verifier's `--require-improvement` flag compares with the pinned
   paper baseline only. `scripts/check_witness.py <id> <witness.json>` runs the verifier as CI
   does and compares the result with the live record.
9. **Documented witness formats:** `verification.witness_format` describes the JSON a verifier
   expects, and CI replays `verification.witness_example` to prove the example is accepted.
10. **Derived problem ids:** each benchmark names a family and integer parameters (`problem`),
    and CI recomputes its id from them (RFC 0002). Ids and aliases are unique, each outside
    identifier in `xrefs` names at most one benchmark, and every `relations` edge is sourced and
    points at an existing benchmark.
