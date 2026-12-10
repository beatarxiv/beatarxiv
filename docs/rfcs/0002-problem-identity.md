# RFC 0002: Problem identity

- **Status:** Proposed. The prototype in this change is additive: nothing on the board, in
  `papers/`, in `paper.json` or in the existing scripts changes.
- **Written against:** `main` at `f957294`, on 2026-12-10. PR 8 (`fix/review-followups`) and
  PR 9 (`rfc/problem-identity`, a different RFC 0002 with the same file name) were open and
  unmerged. Section 9 says what conflicts and how to combine the two.
- **Builds on:** [RFC 0001](0001-frontier-and-attribution.md).
- **Scope:** what a problem is, how it gets its id, how ids stay valid forever, and how a
  problem links to outside tables, to its sources and to other problems.

## 1. Summary of decisions

1. **The id is computed, not assigned.** `id = family [-v<N>] -<key><value>...` from a family
   and its *normalized* parameters. CI recomputes every id. Opaque numbers are rejected.
2. **Each family says how parameters are normalized.** `A(28, 10, 16)` and `A(28, 9, 12)` both
   get the id of `A(28, 10, 12)`, because they are the same number.
3. **One problem, two tracks.** A problem is a quantity. `lower` and `upper` are tracks of it,
   and each track says what certificate it accepts. A track with no checkable certificate is
   literature only.
4. **The family verifier is the definition.** A change that alters which witnesses pass, or the
   value read from one, is a new family version and gives new ids. Old ids keep resolving.
5. **Aliases never retire**, and CI compares each change with its base to enforce that.
6. **Cross-references carry an index, a match type and, for sources that change, the date
   read and the value seen.**
7. **Provenance is a set of dated claims**, each with `reported_by`, kept apart from the id.
8. **Relations are typed and sourced. No number moves along an edge** unless a small transfer
   verifier turns a witness for one problem into a witness for the other.
9. **A problem that fits no family is a family with no parameters.**
10. **Citation:** one stable page per id and one Zenodo concept DOI for the whole dataset.
11. **Migration happens in one change**, with a test that every id that ever shipped resolves.

## 2. What goes wrong today

- Ids name a paper (`2610-31362-schur-s6`), so the next paper on the same problem suggests a
  new id, and two people adding the same problem pick different ids.
- An id does not say which side of the quantity is bounded. `bound.direction` holds it, one
  per benchmark, so the lower and the upper bound of one number cannot share an entry.
- Nothing fixes the convention. OEIS has two Schur sequences that differ by one (section 10).
  A benchmark that says "Schur number" without saying which is two problems.
- One benchmark can hold several problems. `2611-22205-hales-jewett` checks 19 rows of a table
  and scores one. `2511-10786-structured-matmul` accepts a decomposition over F2 or over Z and
  keeps one number for both, although rank over F2 and rank over Z are different quantities.
- The same problem can be written with different parameters. `A(n, d, w) = A(n, d, n - w)`.

## 3. The id

### 3.1 Format

```text
<family>[-v<N>]-<id_key><value>-<id_key><value>...

schur-k6
hales-jewett-t8-r3
binary-constant-weight-code-n28-d10-w12
binary-cyclic-covering-sequence-n9-r1
upper-lower-matmul-rank-n5-f2
```

- Parameters appear in the order the family declares. Each integer parameter has a short
  `id_key`. An enum parameter (the ring in the last example) may have an empty key.
- `-v<N>` appears only for family version 2 and later, so today's ids stay short. The key `v`
  is reserved, and a family name may not end in `-v<N>`.
- The id matches `^[a-z0-9][a-z0-9-]{2,63}$`, the pattern ids already use.
- The id never contains a bound value, a direction, a paper number, a year or a person. All of
  those change or are disputed. The quantity does not.
- A problem is addressed as `<id>`, a track as `<id>#lower` or `<id>#upper`.

`scripts/problem_id.py` is the only code that computes ids:

```text
python3 scripts/problem_id.py id --family binary-constant-weight-code --param n=28 --param d=9 --param w=16
python3 scripts/problem_id.py resolve 2610-31362-schur-s6
python3 scripts/problem_id.py check [--base-rev REV]
```

### 3.2 Why computed and readable, not opaque numbers

Opaque numbers (`BAX-000123`, like OEIS A-numbers) need someone to hand out the next number.
Here most changes come from unattended agents opening pull requests at the same time. Two of
them take the same next number, the second to merge has to renumber, and the number it used is
already in its witness files and its pull request. A central allocator fixes that and adds a
service that must stay up. Opaque numbers also do nothing against duplicates: the same problem
added twice gets two numbers and nothing notices.

A computed id needs no allocation. Two people who add the same problem compute the same id and
collide on the same path, which is the collision we want. The price is that the id is only as
good as the normalization, which is why normalization is part of the family (3.3) and is
tested (`id_examples`).

### 3.3 Families and normalization

A family file (`schemas/family.schema.json`) holds:

- `quantity`: the symbol, the definition in words, and `conventions`, the choices other sources
  make differently (largest colourable `n` or least uncolourable `n`, cyclic or linear, `x = y`
  allowed or not);
- `params`: ordered, typed (`int` with a range, or `enum`), each with its `id_key`;
- `constraints`: for example `["w", "<=", "n"]`;
- `normalize`: steps applied in order, each with the `reason` it is valid;
- `tracks` (section 4), `not_this_family`, `xrefs`, `first_stated_in`, `msc`;
- `id_examples`: parameter sets and the id each must give. CI checks them.

Normalization steps are data, not code. Three operations cover the cases met so far:

| Operation | Effect | Example |
|---|---|---|
| `round_up_to_even` | odd value becomes the next even value | `A(n, 9, w) = A(n, 10, w)`: words of equal weight are at even distance |
| `min_with_complement` | `w := min(w, n - w)` | `A(n, d, w) = A(n, d, n - w)`: flip every bit |
| `sort_group` | sort a group of interchangeable parameters | `R(s, t) = R(t, s)`: swap the colours |

Rules:

- A step may only identify parameter sets whose quantities are **equal by a short argument
  that turns a witness for one into a witness for the other**. The argument is written in
  `reason`. Anything deeper is a relation (section 7), not a normalization.
- Parameters that are not interchangeable are never sorted. `HJ(8, 3)` and `HJ(3, 8)` are
  different problems.
- A problem entry stores its parameters already in normal form. Storing `w = 16` for
  `n = 28` is an error that names the right id.
- A new operation is added to `problem_id.py` when a family needs one. Free code per family was
  rejected (section 11).

### 3.4 The verifier is the definition

Prose can be read two ways. A verifier cannot. So for every track that accepts a certificate,
**the family's verifier is the definition of what counts**, and the prose explains it.

- **Change of meaning means a new version.** If a change to the verifier or to the definition
  makes any witness pass that used to fail, fail that used to pass, or yield a different value,
  the family gets `version + 1`, the old file is frozen as `families/<family>/v<N>.json`, and
  problems under the new version get new ids (`schur-v2-k6`). Old ids keep resolving and keep
  their records. Nothing is silently re-scored.
- **Not a change of meaning:** speed, messages, resource caps, widening a parameter range,
  adding an enum value.
- **Soundness fixes are the one judgment call.** If the verifier accepted something that the
  written definition plainly excludes, that is a bug. It is fixed under the same version, every
  stored witness is replayed, and records that no longer pass are withdrawn in the open. If
  the definition itself was ambiguous and the fix picks a reading, that is a new version.
- **Tripwire (migration):** each family verifier ships a small set of accept and reject
  witnesses with the expected value. CI replays them. A changed outcome without a version bump
  fails. The prototype has the same tripwire for the id function (`id_examples`).

## 4. Tracks and certificates

A problem is a quantity `Q`. It has up to two tracks:

| Track | Statement | Old `bound.direction` |
|---|---|---|
| `lower` | `Q >= x` | `maximize` |
| `upper` | `Q <= x` | `minimize` |

The family says, per track, what certificate proves the statement:

- `kind: witness`, `trust: definition`. The certificate is the object itself (a colouring, a
  code, a covering word, a decomposition) and the verifier checks the definition directly.
- `kind: proof-certificate`, `trust: theorem`. The verifier checks the hypotheses of a cited
  theorem, and `relies_on` names it. The bound is only as sound as that theorem. Today's
  Hales-Jewett track is of this kind: it checks generalised Rabung certificates and relies on
  Theorem 2 and Proposition 3 of arXiv:2611.22205v1, a preprint. It never sees a colouring.
- `kind: none`. No certificate is accepted. The track is **literature only**: values are cited
  with a source and are never scored.

A problem entry then says, per track, `scored` (the board keeps a verified frontier),
`checkable` (a verifier accepts certificates, no frontier is kept yet) or `literature-only`.

What this buys:

- The lower and the upper bound of one number live in one entry with one definition. The
  "opposite bound" of RFC 0001 becomes the other track.
- A problem with a known exact value is one where the two tracks meet.
- Records, relations and cross-references can say which side they are about.

## 5. Aliases

- Every former id of a problem is listed in its `aliases`.
- An alias is never removed and never pointed at another problem. If two problems turn out to
  be one, the entry that goes away leaves its id as an alias of the one that stays.
- Ids and aliases share one namespace: an alias can never equal an id.
- Every id under `papers/` must resolve, and to the problem whose track scores it.
- `check --base-rev REV` loads the ids and aliases at `REV` and requires that each still
  resolves to the same problem. CI runs it on every pull request against the base commit, so
  the rule also holds for maintainers.

## 6. Cross-references and provenance

### 6.1 Cross-references

```json
{ "db": "oeis", "id": "A030126", "index": "6", "match": "exact",
  "value_map": "a(k) = S(k) + 1",
  "observed": { "date": "2026-12-10", "value": "a(6) not listed; data ends 2, 5, 14, 45, 161" },
  "reported_by": { "contributor": "...", "handle": "...", "date": "2026-12-10" } }
```

- `index` is the position inside the entry: a sequence index or a table cell. A sequence id
  alone names a family, not a problem.
- `match` is `exact` when the entry at that index determines this problem's quantity, through
  `value_map` when the registry uses another convention. Everything weaker is `related`.
- **One exact reference, one problem.** If two problems claim the same `(db, id, index)`
  exactly, CI fails. This is the duplicate check that still works when two people chose
  different family names for the same thing.
- Sources that change (`oeis`, `table`, `erdosproblems`, `computational_frontier`) need
  `observed`: the date read and the value seen. A reader can tell a stale reference from a
  wrong one.
- A family can declare a reference for all its members (`index_param: "k"`). A member's index
  must then be the value of that parameter.
- CI has no network. It checks shape, not truth. A reference is a claim by its reporter.

### 6.2 Provenance

Three different roles, never mixed, none of them part of the id:

| Role | Field | Meaning |
|---|---|---|
| First statement | `first_stated_in` | earliest source found that poses the problem |
| Baseline source | `provenance.baselines[]` | where the pinned starting value comes from |
| Literature record | `provenance.literature[]` | a bound a source reports, with `verified_here` |

- Every claim has a `source` (`arxiv`, `doi`, `url`, or a short `argument`), an optional
  `locator` (table, row, theorem) and `reported_by` with a date.
- `first_stated_in` absent means unknown. Present, it means "earliest found so far".
- `verified_here: true` is allowed only when a witness for that value was replayed by this
  repository's verifier. A table entry with no witness is `false`, however reputable the table.

## 7. Relations

```json
{ "type": "implies_bound_on", "from_track": "upper",
  "target": "upper-lower-matmul-rank-n5-f2#upper", "carries_bound": false,
  "source": { "kind": "argument", "ref": "Reducing coefficients mod 2 is a ring homomorphism ..." },
  "reported_by": { ... } }
```

- Types: `special_case_of`, `equivalent_to`, `implies_bound_on`. One direction is stored and
  inverses are derived.
- `implies_bound_on` is **between tracks**, because implications have a direction. Example: by
  the digit-sum map, an upper bound on `HJ(t, r)` gives `W(r, t) <= (t - 1) HJ(t, r) + 1`, where
  `W(r, t)` is the least `N` such that every `r`-colouring of `N` consecutive integers has a
  monochromatic progression of length `t`. So a lower bound on `W` gives a lower bound on `HJ`. Neither moves a
  lower bound on `HJ` to a lower bound on `W`. "Hales-Jewett bounds give van der Waerden
  bounds" is true for one track only.
- **An edge is a pointer, not a proof.** `carries_bound` may be `true` only when `transfer`
  names a verifier that turns a certificate for the source track into a certificate the
  target's own verifier accepts. Then the target's record is a normal verified record whose
  witness is the transferred one. Without it, no number moves. The prototype has no transfer
  verifier, so every edge has `carries_bound: false`.
- Every edge needs a source and a reporter. Targets must resolve. Aliases are valid targets.

## 8. One-off problems, classification, citation

**One-off problems.** A problem that fits no family is a family with no parameters, and its id
is the family name. Name it for the object, and write constants the way parameters would be
written (`weak-schur-k6`), so that if the family is generalised later the computed id is the
same string. The history check allows exactly that move. Two one-offs with the same name
collide on the path. Two with different names are caught only if they share an exact
cross-reference, so one-offs should carry one whenever a registry has the object. Beyond that,
duplicate one-offs need a reviewer (open question 6).

**Classification** is taken from PR 9 unchanged: MSC2020 codes on the family, never in the id.

**Citation.**

- One stable page per id: `https://beatarxiv.org/p/<id>`, with aliases redirecting. This is the
  only URL promised to be stable. GitHub paths are not: GitHub does not redirect renamed
  folders.
- One Zenodo concept DOI for the dataset, with a version DOI per release. A citation is the id,
  the track if it matters, and the release: "BeatArXiv, problem `schur-k6`, track `lower`,
  release 2027.1, doi:...". No DOI per problem.
- A paper is cited for the role it plays (6.2), not as the name of the problem.

## 9. Prototype, migration, and the other open pull requests

### 9.1 What this change adds

```text
families/<family>/family.json     5 families
problems/<id>/problem.json        7 problems
schemas/family.schema.json, schemas/problem.schema.json
scripts/problem_id.py             check, id, resolve (stdlib only)
tests/test_problem_identity.py    42 tests
.github/workflows/ci.yml          two steps: check, and check against the base commit
```

| Problem | Scored track | Old id (now an alias) |
|---|---|---|
| `schur-k6` | lower | `2610-31362-schur-s6` |
| `hales-jewett-t8-r3` | lower | `2611-22205-hales-jewett` |
| `hales-jewett-t11-r2` | lower, checkable | none: a second row of the same old benchmark |
| `binary-constant-weight-code-n28-d10-w12` | lower | `2610-24025-constant-weight-codes` |
| `binary-cyclic-covering-sequence-n9-r1` | upper | `2502-08424-covering-sequences` |
| `upper-lower-matmul-rank-n5-f2` | upper | `2511-10786-structured-matmul` |
| `upper-lower-matmul-rank-n5-z` | upper, checkable | none: the integer half of the same old benchmark |

During the prototype the frontier numbers stay in the old `paper.json` files. Each track
points at the old benchmark that checks it (`legacy`), and CI checks that the direction and
the arguments agree. There is one source of truth for every number.

What CI checks: folder name equals id; id equals the value computed from family, version and
parameters; parameters are in range, satisfy the constraints and are in normal form; no second
entry for the same parameters; aliases are unique and disjoint from ids; every old benchmark id
resolves to the problem that scores it; one old benchmark is scored by one track; tracks
without a certificate are not scored; cross-references are well formed, dated when live, and
exact ones are unique; claims have a source and a reporter; relation targets resolve and no
edge carries a bound without a transfer verifier; nothing that resolved at the base commit
stops resolving.

What CI cannot check: that a definition in words means what the verifier does, that a
normalization reason is true, or that a cross-reference says what the reporter claims.

### 9.2 Migration, in one change

1. Wire the base check first (this change does), so the migration itself is tested by it.
2. Move each benchmark to `problems/<id>/`, split `bound` into per-track frontiers, give every
   record a `track`, and list the old id as an alias. Split bundles into one problem per row.
3. Teach the site and the scripts to resolve aliases, and add `/p/<id>` pages with redirects.
4. Move verifiers to the family, taking parameters, with accept and reject witnesses.
5. Extend the pull-request guard: `id`, `family`, `family_version`, `params` and `aliases` are
   locked; outside pull requests may add a problem to an existing family.

It has to be a maintainer's change: the guard rejects renames from outside pull requests.
The test that makes it safe is the one already here: every id on `main` before the change
resolves after it.

### 9.3 PR 8 and PR 9

PR 8 touches `paper.json`, the paper schema, `validate.py` and the tests. This change touches
none of those, so the two do not conflict.

PR 9 implements a different RFC 0002. The two agree on the main idea and on three of five ids.

| Topic | PR 9 | This RFC |
|---|---|---|
| Id | family + integer parameters, declared order | the same, plus enum parameters and a version token |
| Normalization | none: `A(28, 10, 16)` would be a second problem | declared per family, tested |
| Direction | one `bound.direction` per benchmark | a track per direction |
| Change of definition | not covered | new family version, new ids |
| Kind of certificate | not recorded | `definition` or `theorem`, with what it relies on |
| Cross-references | one id per registry, no index, no date | index, match type, date read, value seen |
| Schur and OEIS | family linked to `A030126` only, with the other convention noted in words | `A045652` is the matching sequence; `A030126` is one higher and carries a `value_map` |
| Relations | between benchmarks | bound implications between tracks; no number moves without a transfer verifier |
| Aliases | locked for outside pull requests | also checked against the base commit for everyone |
| Matrix multiplication | `upper-lower-matmul-rank-n5`, ring left to the benchmark | ring is a parameter: `...-n5-f2` and `...-n5-z` |
| Constant-weight codes | `constant-weight-code-...` | `binary-constant-weight-code-...` |
| Where it lives | inside `paper.json`; folders renamed now | beside the benchmarks now; one migration later |
| MSC codes, three provenance roles, guard rules | present | adopted |

Files both changes add: `docs/rfcs/0002-problem-identity.md` and `schemas/family.schema.json`.
PR 9 uses `families/<family>.json`; this change uses `families/<family>/family.json` so frozen
versions have a place.

- **If PR 9 merges first:** every id it ships has to stay as an alias forever. This RFC would
  then add `constant-weight-code-n28-d10-w12` and `upper-lower-matmul-rank-n5` as aliases, and
  the check "every benchmark id resolves" will demand it. The checker already finds a
  benchmark through the `aliases` in its `paper.json`, so the renamed folders do not break it
  (there is a test). The schema validator here should give way to PR 9's `schema_lite.py`.
- **If this merges first:** the board is untouched, and PR 9 can take the id grammar,
  normalization and tracks before it renames anything.

The cheap moment to settle the two ids that differ is before either ships.

## 10. Facts checked while writing this

Read on 2026-12-10 at the sources named. Anything not read is marked.

- **OEIS.** `A045652` ("Schur's numbers (version 2)": 1, 4, 13, 44, 160) is the largest `n`
  with a sum-free `k`-colouring of `1..n`. That is the board's quantity. `A030126` ("version
  1": 2, 5, 14, 45, 161) is the least `n` that forces a monochromatic solution, one higher.
  The earlier proposal and PR 9 link the family to `A030126`; PR 9's definition does mention
  that one OEIS convention is one higher.
- **S(6).** A public repository states a 6-colouring of `1..538` with a Lean check, which would
  give `S(6) >= 538`. It is a lower bound, not the value of `S(6)`. It is recorded as an
  unverified literature claim on `schur-k6`. It was not replayed here.
- **A(28, 10, 12).** Agrell's table gives 365 to 1977. The code file listed for the cell in
  Brouwer's collection is `a28.10.12.365`. Brouwer's table cell itself could not be read. No
  source for the benchmark's baseline of 390 was found, and the benchmark's own notes say the
  cited paper does not state it. No witness for 390 is pinned.
- **Covering sequences.** Cooper's table gives 62 to 90 for `n = 9`, `R = 1`. Chung and Cooper
  (arXiv:math/0310385, 2003) define the cyclic object and give 57 to 130. It is the earliest
  source found, not necessarily the first.
- **Matrix multiplication.** The benchmark's verifier accepts rings F2 and Z under one metric.
- **Not checked:** the ids in `queelius/computational-frontier` (not reachable from the
  session that wrote this), the Schur (1916) and Hales and Jewett (1963) citations in PR 9, and
  its MSC codes. None of them is written into the prototype as a claim, except the MSC codes,
  which are copied.

## 11. Alternatives considered

- **Opaque sequential ids.** Rejected: allocation collides between concurrent unattended pull
  requests, and duplicates go unnoticed (3.2).
- **A hash of the canonical family, version and parameters.** No allocation and no collisions,
  but unreadable, and it depends on normalization just as much. Could be added as a checksum.
- **Paper-based ids** (today). The id changes meaning with every new paper.
- **Direction in the id** (`schur-k6-lower`). Two entries per quantity, with the definition
  and the cross-references duplicated. `<id>#lower` gives the same address without that.
- **Bound value in the id** (`ramsey-R6-8-ge135`, a working slug in the scouting ledger). The id would change with every improvement.
- **Normalization as prose.** CI cannot check prose, and two readers normalize differently.
- **Normalization as code per family.** More general, but it puts executable code in a data
  folder that outside pull requests will want to add to. A short list of operations is easier
  to review. The list can grow.
- **Normalizing deeper equivalences**, such as a code and the design it comes from. Those are
  relations. Normalization is for identities a referee would accept in one line.
- **Carrying bounds along relation edges from the citation alone.** Rejected: it would let an
  unchecked sentence change a scored number.
- **A DOI per problem.** Heavy to mint and keep. The id plus a release DOI is enough.
- **Putting the new fields in `paper.json` now** (PR 9). Fine as an end state. It was not done
  here so that the prototype could be reviewed without touching the board.

## 12. Open questions

1. **Enum parameters.** Is `f2` or `z` in an id acceptable, or should the ring be an integer
   (characteristic) and the integers a separate family?
2. **Values that are not integers.** Problems such as Heilbronn or Tammes have real-valued
   bounds. Ids are unaffected, but `value` needs an exact type
   (rational or decimal string) and a comparison rule.
3. **Bundles.** Should all 19 Hales-Jewett rows become scored problems at migration? It changes
   scoring (first-beat bonuses per row).
4. **Soundness fix or new version** (3.4). Who decides, and where is the decision recorded?
5. **Theorem-backed tracks.** Should a track that relies on an unrefereed preprint be scored
   like one checked against the definition, or shown differently?
6. **Duplicate one-offs.** Is an exact cross-reference plus review enough?
7. **Who may add problems and families**, and which fields the guard locks (9.2, step 5).
8. **Is `checkable` needed**, or should every track with a verifier be scored from day one?
9. **Stale cross-references.** CI cannot re-read tables. A scheduled job run by a maintainer
   could, and would update `observed`.
10. **The scouting ledger** (`beatarxiv-scout`) has working slugs, not ids. Its records have
    `id`, `area`, `statement`, `direction`, values and sources, but no `family` and no
    parameters. Some slugs carry a bound (`ramsey-R6-8-ge135`), some name a group of problems
    (`lin-q2-78-24-group`), some a paper. To line up with this RFC each record needs `family`,
    raw `params` and a track (`maximize` is `lower`, `minimize` is `upper`); groups become one
    record per problem. Then `problem_id.py id` gives the id and says whether the board already
    has the problem. Examples that work today: `cwc-A36-4-5` is
    `binary-constant-weight-code-n36-d4-w5`, and `covseq-10-1` is
    `binary-cyclic-covering-sequence-n10-r1`.
11. **Board content found on the way**, outside this RFC: the unsupported 390 baseline, and
    whether the 538 colouring should be replayed and recorded.
