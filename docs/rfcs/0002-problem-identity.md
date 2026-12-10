# RFC 0002: Problem Identity, Provenance, and Relations

- **Status:** Active (prototype implemented for all five benchmarks)
- **Scope:** how benchmarks are named, how they link to outside registries, how we record
  where a problem first appeared, how problems relate to each other, and how they are classified.
- **Builds on:** [RFC 0001](0001-frontier-and-attribution.md), which made benchmarks problem-first.

## 1. The problem

Benchmark ids used to start with an arXiv number, for example `2610-31362-schur-s6`.
That names a paper, not a problem. The sixth Schur number has been studied in papers from
2000 to 2026, and each new paper would suggest a new id. The same problem also lived under a
different name in a sister repo (`schur-number-s6` in `queelius/computational-frontier`),
and nothing said the two were the same.

We want an id that:

1. names the mathematical object, not the paper that last improved it;
2. is the same no matter who adds the problem, so duplicates are caught by CI;
3. never breaks old links;
4. is readable, so the id itself tells a reader what the problem is.

## 2. Decision

Identity has four layers. Each layer is structured data, and only the first one is part of
the id.

### 2.1 Id derived from structure

Every benchmark names a **family** and **parameters** (integers or small lowercase enums such as `ring` in `["f2", "z"]`):

```json
"problem": { "family": "schur", "params": { "k": 6 } }
```

The id is derived from that, in the family's declared parameter order (integer parameters use `<name><value>`, enum string parameters use `<value>`):

```text
<family>-<name><int>-<enum>...
schur-k6
hales-jewett-t8-r3
constant-weight-code-n28-d10-w12
binary-cyclic-covering-sequence-n9-r1
upper-lower-matmul-rank-n5-f2
```

- Families live in `families/<family>.json` (`schemas/family.schema.json`). A family holds the
  definition, the ordered parameter list (with minimum values, optional `parity`, or `enum`),
  optional declarative normalization `constraints` (such as `w <= n // 2` and even `d` for
  `constant-weight-code`, since $A(n, d, w) = A(n, d, n - w)$ and odd $d$ rounds up; `s <= t`
  for `ramsey`, since $R(s, t) = R(t, s)$; `m <= n <= p` for `matmul-rank-z`; and `m <= n`,
  with `s <= t` as the tie-break when `m = n`, for `zarankiewicz`, written with `when_equal`),
  MSC2020 codes, outside identifiers, and the earliest known source.
- Distinct rings or regimes that have different mathematical bounds (such as $\mathbb{F}_2$ vs
  $\mathbb{Z}$ tensor rank) are separated by an enum parameter (`upper-lower-matmul-rank-n5-f2`
  vs `upper-lower-matmul-rank-n5-z`), never conflated in one benchmark.
- `scripts/validate.py` checks parameter types, parity, and constraints, recomputes every id
  (`derive_problem_id`), and rejects a mismatch. Two people who add the same problem therefore
  arrive at the same id and collide in CI.
- A one-off problem is a family with no parameters, so its id is just the family name.
- We chose readable ids over opaque numbers (like OEIS A-numbers). The parameters are
  informative to people and to agents, and the id is recomputed, not looked up. Opaque numbers
  only help for problems that resist a family, and those can still use a parameterless family.

### 2.2 Aliases: ids never die

A renamed or merged benchmark keeps its former ids in `aliases`. All five original arXiv-based
ids are aliases now. `scripts/check_witness.py` and `scripts/sync_frontier.py` accept former ids,
and the site keeps an anchor for each alias, so old `#paper-<old-id>` links still land.
CI requires ids and aliases to be unique across the board, and `scripts/check_pr_guard.py`
checks alias immutability against `base_sha` so no existing paper id or alias can ever stop
resolving in a PR, or be moved to a different benchmark. A rename or a merge is fine: the name
still resolves to whatever its former benchmark's id resolves to.

### 2.3 Cross-references to outside registries

`xrefs` records the same object in other registries:
`oeis`, `wikidata`, `erdosproblems`, `mathworld`, `house_of_graphs`, `computational_frontier`,
`doi`, and `url`. The allowed keys and their patterns live in `paper.schema.json#/$defs/xrefs`;
the validator reads them from there.

- At benchmark level, one outside id may name only one benchmark. If two benchmarks share
  an outside id, they are duplicates, and CI says so.
- At family level, xrefs name the family (Schur numbers are OEIS `A045652`).
- An outside entry that covers every instance (a sequence indexed by the parameter, or an open
  question about all $n$ such as Erdős problem 86 for `hypercube-c4-free`) goes on the family
  only. CI rejects a benchmark that repeats its family's xref, because the next instance of the
  family could not carry it too.
- This is how outside parties can correlate BeatArXiv with other datasets without trusting our
  names.

### 2.4 Provenance: who stated it first

`first_stated_in` (on a family, or on a benchmark when the instance has its own history) holds
the earliest known source that poses the problem: a citation, a year, an optional URL or DOI,
and `reported_by`. It is a revisable claim. Someone may find an earlier source, so it is
**never part of the id**.

Provenance has three distinct roles, which we keep apart:

| Role | Field | Example |
|---|---|---|
| First statement of the problem | `first_stated_in` | Schur (1916) |
| Source of the pinned baseline | `bound.baseline_label`, `arxiv_id` / `primary_doi` / `sources` | Chen, Zhu and Long, arXiv:2610.31362 |
| History of the bound | `literature_records`, `verified_improvements` | dated, sourced records |

This answers the citation question: a paper is cited for the role it plays, and the problem is
cited by its own stable id (`BeatArXiv problem schur-k6`, with a commit or release).

### 2.5 Relations: a typed, sourced graph

`relations` are edges to other benchmarks:

```json
{ "type": "implies_bound_on", "target": "<id>", "source_url": "...", "reported_by": {...} }
```

- Types: `special_case_of`, `equivalent_to`, `implies_bound_on`. Store one direction only;
  inverses such as `generalizes` are derived when displayed.
- Every edge needs a source (`source_url` or `doi`) and a reporter, so people can add links
  without adding unchecked claims.
- CI checks that each target resolves (ids or aliases) and is not the benchmark itself.
- The site's network graph draws family and relation edges.

### 2.6 Classification: borrow the hierarchy, do not invent one

We do not maintain our own taxonomy, and the id carries no hierarchy. Classification changes
over time, and ids must not.

- **Subject area:** MSC2020 codes on each family (`"msc": ["05D10", "11B75"]`). MSC is already
  hierarchical, and the hierarchy is positional (`05D10` -> `05Dxx` -> `05-XX`), so parents are
  derived (`validate.msc_ancestors`) rather than stored.
- **Grouping by problem:** the family, which is flat.
- **Structure between problems:** the relations graph, which is a DAG, not a tree. A problem can
  belong to several areas at once.
- **Methods and other facets:** flat `tags` (`sat`, `local-search`), plus the source paper's
  arXiv `category`.

## 3. Trust boundaries

- `problem` and `aliases` are locked for outside PRs, like the other contract fields.
- `xrefs`, `first_stated_in`, and `relations` stay editable by outside PRs. Correlating problems
  and finding earlier sources is crowd work, and every entry needs a source and a reporter.
- New families may be added by outside PRs (`families/<family>.json`, additions only). Existing
  family files are locked.

## 4. Not done yet

- **Shared family verifiers.** Each benchmark still ships its own `verify.py` with parameters
  fixed. The next step is one verifier per family that takes the parameters. That also lets
  every Hales-Jewett row become its own benchmark (`hales-jewett-t11-r2`, ...).
- **Per-problem pages** at `beatarxiv.org/p/<id>`, including redirects for aliases.
- **Folder name.** `papers/` now holds problems. Renaming it to `problems/` is mechanical and
  can follow later.
- **MSC names.** The site shows codes only. Showing names needs a pinned copy of the official
  MSC2020 list.
- **Two-way sync with `computational-frontier`.** The xref now links the two repos; importing
  records across them is future work.
