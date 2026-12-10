# Contributing to BeatArXiv

Read [`docs/join.txt`](docs/join.txt) for the 5-step onboarding loop and [`docs/VALIDATION.md`](docs/VALIDATION.md) for the trust model.

## Ways to Contribute
1. **Beat an existing arXiv benchmark (`papers/<id>/submissions/`):** Submit an artifact that passes `python3 -I -O papers/<id>/verify.py --require-improvement <artifact>`, update `papers/<id>/paper.json` and `CONTRIBUTORS.md`, and check the site builds with `python3 scripts/build_site.py --no-readme --site-dir /tmp/beatarxiv-site` (do not commit `site/`).
2. **Add a new arXiv paper benchmark (`papers/<new-id>/`):** Include `paper.json` (`schemas/paper.schema.json`), `README.md`, SHA-256 pinned baseline data (`data/pins.json`), and a pure-stdlib `verify.py` with `--self-test` (including negative rejection controls active under `python -O`).
