## Summary

- Target benchmark (`papers/<id>`):
- Claimed bound change (`paper_baseline` -> new `metric_value`, or new benchmark):
- Method / solver / model used:

## Verification Checklist

- [ ] `python3 -I -O papers/<id>/verify.py --self-test` passes
- [ ] `python3 -I -O papers/<id>/verify.py --require-improvement <submission.json>` passes (for bound improvements)
- [ ] `python3 scripts/build_site.py --no-readme --site-dir /tmp/beatarxiv-site` builds cleanly (`site/` is built on deploy, do not commit `site/`)
- [ ] `python3 scripts/validate.py --verifiers` passes
- [ ] `pytest -v` passes
- [ ] Zero personal paths, local usernames, or secrets in any file
