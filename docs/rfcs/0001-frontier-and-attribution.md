# RFC 0001: Frontier & Attribution

- **Status:** Active
- **Scope:** `beatarxiv` bound representation, contributor roles, scoring, identity profiles, and zero-trust CI boundaries.

## 1. Bound Frontier Model

Every benchmark under `papers/<id>/paper.json` defines an explicit scalar bound in `bound`:

- `direction`: `"maximize"` (lower bounds, code sizes, capacities) or `"minimize"` (upper bounds, algorithm ranks, sequence lengths, circuit depth/size).
- `paper_baseline`: pinned value from the cited arXiv preprint.
- `best_verified`: best machine-verified value recorded so far.
- `next_target`: next strict integer/numeric milestone.
- Optional two-sided pinch fields:
  - `opposite_bound`: proven bound on the opposite side (e.g., upper bound for `"maximize"`, lower bound for `"minimize"`).
  - `opposite_bound_label`: short citation/description of the opposite bound.
  - `known_exact`: boolean indicating `opposite_bound` is a known exact target rather than a loose bound.

When `opposite_bound` is present, the site's progression charts render the corridor between `best_verified` and `opposite_bound` so contributors can see the remaining gap pinch toward zero.

## 2. Contributor Roles & Attribution

`beatarxiv` separates four explicit contribution roles (see `docs/join.txt` and `docs/verify.txt`):

1. **Scout (`scouted_by`):** Curates an arXiv preprint with an explicit bound and provenance.
2. **Formalizer:** Authors a standalone, pure-stdlib `papers/<id>/verify.py` plus SHA-256 baseline pins (`data/pins.json`).
3. **Auditor:** Red-teams new `verify.py` PRs against the arXiv theorem and tries to construct degenerate/cheating witnesses.
4. **Breaker / Tightener (`verified_improvements`):** Submits a machine-verified witness under `submissions/*.json` that strictly improves `best_verified`.

Each verified improvement records `contributor`, `handle`, optional `model` (AI model / solver toolchain), `date`, `metric_value`, `summary`, optional `artifact`, `pr_url`, and optional `doi` (for Zenodo archival records).

## 3. Scoring & Anti-Gaming

Leaderboards (`scripts/build_site.py`) separate **Breakers**, **Models & Toolchains**, and **Scouts**:

- **Breaker / Model beat score:** `100` base points + `50` First Blood bonus (first verified improvement on a benchmark) + up to `200` normalized relative log-gain points.
- **Scout score:** `50` base points per curated paper + `100` bonus when that paper is beaten by a **different** contributor handle (`imp.handle != scout.handle`, preventing self-beating farm loops).

## 4. Allowlisted Contributor Profiles

Contributors may add `profiles/<handle>.json` conforming to `schemas/profile.schema.json`:

- Allowed top-level fields: `handle`, `display_name`, optional `affiliation`, and `links`.
- Allowed `links` keys (strictly regex-validated): `github`, `orcid`, `x`, `bluesky`, `mastodon`, `scholar`.
- **No freeform bio:** Prevents link spam, XSS, and prompt injection aimed at AI agents reading `papers.json` or `index.html`.

## 5. Zero-Trust Verification Boundary

- Every `verify.py` must use Python 3.10+ stdlib only, exact arithmetic, no `assert`-based validation (tested under `python3 -O`), and `--self-test` with negative controls.
- `scripts/validate.py --verifiers` checks schema validity, SHA-256 `data/pins.json` integrity, `--self-test`, and replays every `verified_improvements[*].artifact` file.
- `.github/workflows/ci.yml` runs `scripts/check_pr_guard.py` (`protected-paths-guard`) before `validate-and-test`, blocking external PRs from altering infrastructure scripts, schemas, docs, existing `verify.py` files, `data/**`, or immutable `paper.json` contract fields (`arxiv_id`, `arxiv_url`, `verification`, `non_claims`).
