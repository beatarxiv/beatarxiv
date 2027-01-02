## Summary

- Target benchmark (`papers/<id>`):
- Claimed bound change (`paper_baseline` -> new `metric_value`, or new benchmark):
- Method / solver / model used:

## Verification Checklist

- [ ] `python3 -I -O papers/<id>/verify.py --self-test` passes
- [ ] `python3 scripts/check_witness.py <id> <submission.json>` exits 0 (for bound improvements; use `--valid-only` for literature records)
- [ ] `python3 scripts/sync_frontier.py --check` passes (frontier fields follow from the records)
- [ ] Literature checked for an equal or better published value
- [ ] `python3 scripts/build_site.py --no-readme --site-dir /tmp/beatarxiv-site` builds cleanly (`site/` is built on deploy, do not commit `site/`)
- [ ] `python3 scripts/validate.py --verifiers <id>` passes
- [ ] `pytest -v` passes (if pytest is installed; CI runs it either way)
- [ ] Zero personal paths, local usernames, or secrets in any file
