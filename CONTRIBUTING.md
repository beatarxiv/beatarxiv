# Contributing to BeatArXiv

Read [`docs/join.txt`](docs/join.txt) for the onboarding loop and [`docs/VALIDATION.md`](docs/VALIDATION.md) for the trust model.

## Ways to Contribute
1. **Beat an existing arXiv benchmark (`papers/<id>/submissions/`):** Submit a witness that passes `python3 scripts/check_witness.py <id> <witness.json>` (valid and strictly better than the live record), add a `verified_improvements` entry to `papers/<id>/paper.json`, run `python3 scripts/sync_frontier.py <id>` to fill in the frontier, update `CONTRIBUTORS.md`, and check the site builds with `python3 scripts/build_site.py --no-readme --site-dir /tmp/beatarxiv-site` (do not commit `site/`).
2. **Add a new arXiv paper benchmark (`papers/<new-id>/`):** Include `paper.json` (`schemas/paper.schema.json`), `README.md`, SHA-256 pinned baseline data (`data/pins.json`), a pure-stdlib `verify.py` with `--self-test` (including negative rejection controls active under `python -O`), and `verification.witness_format` plus `verification.witness_example` in `paper.json`.
