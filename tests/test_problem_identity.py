"""Tests for the RFC 0002 problem-identity prototype (scripts/problem_id.py)."""

from __future__ import annotations

import copy
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import problem_id as pid  # noqa: E402

LEGACY_IDS = {
    "2502-08424-covering-sequences": "binary-cyclic-covering-sequence-n9-r1",
    "2511-10786-structured-matmul": "upper-lower-matmul-rank-n5-f2",
    "2610-24025-constant-weight-codes": "binary-constant-weight-code-n28-d10-w12",
    "2610-31362-schur-s6": "schur-k6",
    "2611-22205-hales-jewett": "hales-jewett-t8-r3",
}
CWC = "binary-constant-weight-code-n28-d10-w12"


# ---------------------------------------------------------------- helpers

@pytest.fixture()
def tree(tmp_path: Path) -> Path:
    """A private copy of the registry: families, problems, and each benchmark's paper.json."""
    shutil.copytree(REPO_ROOT / "families", tmp_path / "families")
    shutil.copytree(REPO_ROOT / "problems", tmp_path / "problems")
    for paper in (REPO_ROOT / "papers").glob("*/paper.json"):
        dest = tmp_path / "papers" / paper.parent.name
        dest.mkdir(parents=True)
        shutil.copy(paper, dest / "paper.json")
    return tmp_path


def read(root: Path, rel: str) -> dict[str, Any]:
    return json.loads((root / rel).read_text(encoding="utf-8"))


def write(root: Path, rel: str, doc: dict[str, Any]) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")


def edit(root: Path, rel: str, change: Callable[[dict[str, Any]], None]) -> None:
    doc = read(root, rel)
    change(doc)
    write(root, rel, doc)


def errors_of(root: Path) -> list[str]:
    return pid.load_registry(pid.FsTree(root)).errors


def assert_error(root: Path, fragment: str) -> None:
    errors = errors_of(root)
    assert any(fragment in e for e in errors), f"expected an error containing {fragment!r}, got {errors}"


def family(name: str) -> dict[str, Any]:
    return read(REPO_ROOT, f"families/{name}/family.json")


def git(root: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-C", str(root), "-c", "user.name=test", "-c", "user.email=test@example.invalid",
         "-c", "commit.gpgsign=false", *args],
        check=True, capture_output=True,
    )


# ---------------------------------------------------------------- the repository as it stands

def test_registry_in_repo_is_clean() -> None:
    reg = pid.load_registry(pid.FsTree(REPO_ROOT))
    assert reg.errors == []
    assert len(reg.problems) == 7
    assert reg.aliases == LEGACY_IDS


def test_every_old_benchmark_id_resolves() -> None:
    reg = pid.load_registry(pid.FsTree(REPO_ROOT))
    on_disk = {p.parent.name for p in (REPO_ROOT / "papers").glob("*/paper.json")}
    assert on_disk == set(LEGACY_IDS)
    for old, new in LEGACY_IDS.items():
        assert reg.resolve(old) == new
        assert reg.resolve(new) == new


def test_every_stored_id_is_recomputed_from_family_and_params() -> None:
    reg = pid.load_registry(pid.FsTree(REPO_ROOT))
    for problem_id, doc in reg.problems.items():
        fam = reg.families[(doc["family"], doc["family_version"])]
        assert pid.derive_id(fam, doc["params"]) == problem_id


def test_ids_carry_no_bound_value_and_no_paper_number() -> None:
    reg = pid.load_registry(pid.FsTree(REPO_ROOT))
    for problem_id in reg.problems:
        assert not problem_id[:4].isdigit(), problem_id
        for value in ("537", "538", "390", "365", "62402", "73328", "47", "90", "93"):
            assert value not in problem_id.split("-"), problem_id


# ---------------------------------------------------------------- normalization

def test_constant_weight_parameters_normalize_to_one_id() -> None:
    fam = family("binary-constant-weight-code")
    same = [
        {"n": 28, "d": 10, "w": 12},
        {"n": 28, "d": 10, "w": 16},  # complement: A(n, d, w) = A(n, d, n - w)
        {"n": 28, "d": 9, "w": 12},   # odd distance rounds up
        {"n": 28, "d": 9, "w": 16},
    ]
    assert {pid.derive_id(fam, p) for p in same} == {CWC}
    assert pid.derive_id(fam, {"n": 29, "d": 5, "w": 5}) == "binary-constant-weight-code-n29-d6-w5"
    assert pid.derive_id(fam, {"n": 36, "d": 4, "w": 5}) == "binary-constant-weight-code-n36-d4-w5"
    assert pid.derive_id(fam, {"n": 28, "d": 10, "w": 14}) != CWC


def test_normalization_is_idempotent_and_validates() -> None:
    fam = family("binary-constant-weight-code")
    canon = pid.normalize_params(fam, {"n": 28, "d": 9, "w": 16})
    assert canon == {"n": 28, "d": 10, "w": 12}
    assert pid.normalize_params(fam, canon) == canon
    for bad in ({"n": 28, "d": 10}, {"n": 28, "d": 10, "w": 29}, {"n": 28, "d": 10, "w": True},
                {"n": 28, "d": 10, "w": 12, "q": 2}, {"n": "28", "d": 10, "w": 12}):
        with pytest.raises(pid.IdentityError):
            pid.derive_id(fam, bad)


def test_unordered_parameters_are_sorted_and_ordered_ones_are_not() -> None:
    ramsey = {
        "family": "ramsey", "version": 1,
        "params": [
            {"name": "s", "id_key": "s", "type": "int", "min": 1},
            {"name": "t", "id_key": "t", "type": "int", "min": 1},
        ],
        "normalize": [{"op": "sort_group", "params": ["s", "t"], "reason": "R(s, t) = R(t, s) by swapping the colours."}],
    }
    assert pid.derive_id(ramsey, {"s": 8, "t": 6}) == pid.derive_id(ramsey, {"s": 6, "t": 8}) == "ramsey-s6-t8"
    hj = family("hales-jewett")
    assert pid.derive_id(hj, {"t": 8, "r": 3}) != pid.derive_id(hj, {"t": 3, "r": 8})
    covseq = family("binary-cyclic-covering-sequence")
    assert pid.derive_id(covseq, {"n": 10, "r": 1}) == "binary-cyclic-covering-sequence-n10-r1"


def test_enum_parameters_and_family_versions_shape_the_id() -> None:
    mm = family("upper-lower-matmul-rank")
    assert pid.derive_id(mm, {"n": 5, "ring": "f2"}) == "upper-lower-matmul-rank-n5-f2"
    assert pid.derive_id(mm, {"n": 5, "ring": "z"}) == "upper-lower-matmul-rank-n5-z"
    with pytest.raises(pid.IdentityError):
        pid.derive_id(mm, {"n": 5, "ring": "q"})
    schur = family("schur")
    assert pid.derive_id(schur, {"k": 6}) == "schur-k6"
    assert pid.derive_id({**schur, "version": 2}, {"k": 6}) == "schur-v2-k6"
    one_off = {"family": "no-three-in-line-52", "version": 1, "params": []}
    assert pid.derive_id(one_off, {}) == "no-three-in-line-52"


def test_over_long_ids_are_rejected() -> None:
    fam = {"family": "a" * 48, "version": 1,
           "params": [{"name": "n", "id_key": "nnnnnnnn", "type": "int", "min": 0}]}
    with pytest.raises(pid.IdentityError):
        pid.derive_id(fam, {"n": 10 ** 9})


# ---------------------------------------------------------------- id, duplicates, aliases

def test_params_not_in_normal_form_are_rejected(tree: Path) -> None:
    edit(tree, f"problems/{CWC}/problem.json", lambda d: d["params"].update(w=16))
    assert_error(tree, "params are not in normal form")


def test_id_that_does_not_match_its_params_is_rejected(tree: Path) -> None:
    edit(tree, "problems/schur-k6/problem.json", lambda d: d["params"].update(k=7))
    assert_error(tree, "id must be schur-k7")


def test_second_entry_for_the_same_parameters_is_caught(tree: Path) -> None:
    doc = read(tree, "problems/schur-k6/problem.json")
    doc.update(id="schur-six", aliases=[], xrefs=[])
    doc["tracks"] = {"upper": {"scoring": "literature-only"}}
    write(tree, "problems/schur-six/problem.json", doc)
    assert_error(tree, "id must be schur-k6")
    assert_error(tree, "same family, version and params as")


def test_duplicate_under_another_family_name_is_caught_by_its_xref(tree: Path) -> None:
    fam = read(tree, "families/schur/family.json")
    fam.update(family="sum-free-partition", id_examples=[])
    write(tree, "families/sum-free-partition/family.json", fam)
    doc = read(tree, "problems/schur-k6/problem.json")
    doc.update(id="sum-free-partition-k6", family="sum-free-partition", aliases=[])
    doc["tracks"] = {"upper": {"scoring": "literature-only"}}
    write(tree, "problems/sum-free-partition-k6/problem.json", doc)
    assert_error(tree, "exact xref oeis:A045652:6 is also claimed by")


def test_folder_name_must_be_the_id(tree: Path) -> None:
    shutil.move(str(tree / "problems/schur-k6"), str(tree / "problems/schur-number-6"))
    assert_error(tree, "id is 'schur-k6' but the folder is 'schur-number-6'")


def test_alias_cannot_shadow_an_id_or_another_alias(tree: Path) -> None:
    edit(tree, "problems/schur-k6/problem.json", lambda d: d["aliases"].append("hales-jewett-t8-r3"))
    assert_error(tree, "alias 'hales-jewett-t8-r3' is the id of another problem")
    edit(tree, "problems/schur-k6/problem.json", lambda d: d.update(aliases=["2610-31362-schur-s6"]))
    edit(tree, "problems/hales-jewett-t11-r2/problem.json", lambda d: d.update(aliases=["2610-31362-schur-s6"]))
    assert_error(tree, "is already an alias of")


def test_dropping_an_old_benchmark_id_is_caught(tree: Path) -> None:
    edit(tree, "problems/schur-k6/problem.json", lambda d: d.update(aliases=[]))
    assert_error(tree, "papers/2610-31362-schur-s6: this benchmark id is not an id or alias of any problem")


def test_alias_must_point_at_the_problem_that_scores_the_benchmark(tree: Path) -> None:
    edit(tree, "problems/hales-jewett-t8-r3/problem.json", lambda d: d.update(aliases=[]))
    edit(tree, "problems/hales-jewett-t11-r2/problem.json", lambda d: d.update(aliases=["2611-22205-hales-jewett"]))
    assert_error(tree, "papers/2611-22205-hales-jewett: resolves to hales-jewett-t11-r2, which has no track scored by it")


# ---------------------------------------------------------------- history: ids and aliases never retire

@pytest.fixture()
def committed(tree: Path) -> Path:
    git(tree, "init", "-q")
    git(tree, "add", "-A")
    git(tree, "commit", "-q", "-m", "base")
    return tree


def history_errors(root: Path) -> list[str]:
    base = pid.load_identities(pid.GitTree(root, "HEAD"))
    return pid.check_history(base, pid.load_registry(pid.FsTree(root)))


def test_history_is_clean_when_nothing_was_retired(committed: Path) -> None:
    assert history_errors(committed) == []
    base = pid.load_identities(pid.GitTree(committed, "HEAD"))
    assert set(base.problems) == set(LEGACY_IDS.values()) | {"hales-jewett-t11-r2", "upper-lower-matmul-rank-n5-z"}
    assert base.aliases == LEGACY_IDS


def test_removed_alias_and_removed_problem_are_caught(committed: Path) -> None:
    edit(committed, "problems/schur-k6/problem.json", lambda d: d.update(aliases=[]))
    shutil.rmtree(committed / "problems/hales-jewett-t11-r2")
    errors = history_errors(committed)
    assert any("2610-31362-schur-s6: was an alias of schur-k6 and no longer resolves" in e for e in errors)
    assert any("hales-jewett-t11-r2: was a problem id and no longer resolves" in e for e in errors)


def test_repointed_alias_is_caught(committed: Path) -> None:
    edit(committed, "problems/schur-k6/problem.json", lambda d: d.update(aliases=[]))
    edit(committed, "problems/hales-jewett-t11-r2/problem.json", lambda d: d.update(aliases=["2610-31362-schur-s6"]))
    assert any("now points at hales-jewett-t11-r2" in e for e in history_errors(committed))


def test_change_of_meaning_under_the_same_id_is_caught(committed: Path) -> None:
    edit(committed, "problems/upper-lower-matmul-rank-n5-z/problem.json", lambda d: d["params"].update(ring="f2"))
    assert any("upper-lower-matmul-rank-n5-z: params changed" in e for e in history_errors(committed))


def test_merge_keeps_the_old_id_as_an_alias(committed: Path) -> None:
    shutil.rmtree(committed / "problems/hales-jewett-t11-r2")
    edit(committed, "problems/hales-jewett-t8-r3/problem.json", lambda d: d["aliases"].append("hales-jewett-t11-r2"))
    assert history_errors(committed) == []


def test_one_off_can_be_promoted_into_a_parametric_family_under_the_same_id(tree: Path) -> None:
    one_off = {
        "family": "weak-schur-k6", "version": 1, "title": "Sixth weak Schur number",
        "quantity": {"symbol": "WS(6)", "definition": "Placeholder one-off used only by this test of promotion."},
        "params": [],
        "tracks": {"upper": {"statement": "WS(6) <= n", "certificate": {"kind": "none", "description": "Literature only."}}},
    }
    entry = {"id": "weak-schur-k6", "family": "weak-schur-k6", "family_version": 1, "params": {},
             "title": "Sixth weak Schur number", "tracks": {"upper": {"scoring": "literature-only"}}}
    write(tree, "families/weak-schur-k6/family.json", one_off)
    write(tree, "problems/weak-schur-k6/problem.json", entry)
    assert errors_of(tree) == []
    git(tree, "init", "-q")
    git(tree, "add", "-A")
    git(tree, "commit", "-q", "-m", "one-off")
    shutil.rmtree(tree / "families/weak-schur-k6")
    family_doc = {**one_off, "family": "weak-schur", "title": "Weak Schur numbers",
                  "params": [{"name": "k", "id_key": "k", "type": "int", "min": 1, "description": "number of colours"}]}
    write(tree, "families/weak-schur/family.json", family_doc)
    write(tree, "problems/weak-schur-k6/problem.json", {**entry, "family": "weak-schur", "params": {"k": 6}})
    assert errors_of(tree) == []
    assert history_errors(tree) == []


def test_cli_check_with_base_rev(committed: Path) -> None:
    cmd = [sys.executable, str(REPO_ROOT / "scripts" / "problem_id.py"), "--root", str(committed), "check", "--base-rev", "HEAD"]
    assert subprocess.run(cmd, capture_output=True, text=True).returncode == 0
    edit(committed, "problems/schur-k6/problem.json", lambda d: d.update(aliases=[]))
    # The dropped alias already fails the plain check, so add a second alias and drop it instead.
    edit(committed, "problems/schur-k6/problem.json", lambda d: d.update(aliases=["2610-31362-schur-s6", "schur-s6"]))
    git(committed, "commit", "-q", "-am", "add alias")
    edit(committed, "problems/schur-k6/problem.json", lambda d: d.update(aliases=["2610-31362-schur-s6"]))
    plain = subprocess.run(cmd[:-2], capture_output=True, text=True)
    with_base = subprocess.run(cmd, capture_output=True, text=True)
    assert plain.returncode == 0
    assert with_base.returncode == 1
    assert "schur-s6: was an alias of schur-k6 and no longer resolves" in with_base.stderr
    bad_rev = subprocess.run([*cmd[:-1], "no-such-rev"], capture_output=True, text=True)
    assert bad_rev.returncode == 1


# ---------------------------------------------------------------- tracks

def test_track_without_a_certificate_cannot_be_scored(tree: Path) -> None:
    edit(tree, "problems/schur-k6/problem.json", lambda d: d["tracks"].update(
        upper={"scoring": "scored", "legacy": {"benchmark": "2610-31362-schur-s6", "scored_there": True}}))
    assert_error(tree, "track upper: the family accepts no certificate for it")


def test_scored_track_must_agree_with_the_benchmark(tree: Path) -> None:
    rel = "problems/hales-jewett-t8-r3/problem.json"
    edit(tree, rel, lambda d: d["tracks"]["lower"]["legacy"].update(metric_args=["--row", "7,3"]))
    assert_error(tree, "track lower: metric_args differ from benchmark 2611-22205-hales-jewett")
    edit(tree, rel, lambda d: d["tracks"]["lower"]["legacy"].update(metric_args=["--row", "8,3"], benchmark="2502-08424-covering-sequences"))
    assert_error(tree, "track lower: benchmark 2502-08424-covering-sequences scores direction 'minimize'")
    edit(tree, rel, lambda d: d["tracks"]["lower"]["legacy"].update(benchmark="no-such-benchmark"))
    assert_error(tree, "legacy benchmark 'no-such-benchmark' is not under papers/")


def test_one_benchmark_is_scored_by_one_track_only(tree: Path) -> None:
    def score_it(d: dict[str, Any]) -> None:
        d["tracks"]["lower"].update(scoring="scored")
        d["tracks"]["lower"]["legacy"].update(scored_there=True, metric_args=["--row", "8,3"])
    edit(tree, "problems/hales-jewett-t11-r2/problem.json", score_it)
    assert_error(tree, "benchmark 2611-22205-hales-jewett is already scored by")


def test_scoring_and_scored_there_must_agree(tree: Path) -> None:
    edit(tree, "problems/hales-jewett-t11-r2/problem.json", lambda d: d["tracks"]["lower"].update(scoring="scored"))
    assert_error(tree, "scoring 'scored' and legacy.scored_there must agree")
    edit(tree, "problems/schur-k6/problem.json", lambda d: d["tracks"]["lower"].pop("legacy"))
    assert_error(tree, "a scored track must say which verifier checks it")


def test_benchmark_is_found_through_an_alias_in_its_paper_json(tree: Path) -> None:
    """If the benchmark folders are renamed first (PR 9), old ids are still found via paper.json aliases."""
    old, new = "2610-31362-schur-s6", "schur-k6"
    shutil.move(str(tree / "papers" / old), str(tree / "papers" / new))
    edit(tree, f"papers/{new}/paper.json", lambda d: d.update(id=new, aliases=[old]))
    assert errors_of(tree) == []


# ---------------------------------------------------------------- xrefs, provenance, relations

def test_xref_rules(tree: Path) -> None:
    rel = "problems/schur-k6/problem.json"
    original = read(tree, rel)

    def with_xref(**changes: Any) -> None:
        doc = copy.deepcopy(original)
        doc["xrefs"][0].update(changes)
        for key in [k for k, v in changes.items() if v is None]:
            del doc["xrefs"][0][key]
        write(tree, rel, doc)

    with_xref(observed=None)
    assert_error(tree, "xref oeis:A045652: a live source needs observed.date and observed.value")
    with_xref(id="A45652")
    assert_error(tree, "xref oeis:A45652: id does not match")
    with_xref(db="scholarpedia")
    assert_error(tree, "xref scholarpedia:A045652: unknown db")
    with_xref(index="5")
    assert_error(tree, "xref oeis:A045652: index must be the value of parameter k")
    with_xref(track="sideways")
    assert_error(tree, "'sideways' is not one of ['lower', 'upper']")
    with_xref(db="table", id="some-table")
    assert_error(tree, "xref table:some-table: this db needs a url")
    with_xref(match="identical")
    assert_error(tree, "'identical' is not one of ['exact', 'related']")


def test_claims_need_a_reporter_a_date_and_a_well_formed_source(tree: Path) -> None:
    rel = "problems/schur-k6/problem.json"
    edit(tree, rel, lambda d: d["provenance"]["baselines"][0].pop("reported_by"))
    assert_error(tree, "missing required key 'reported_by'")
    edit(tree, rel, lambda d: d["provenance"]["baselines"][0].update(
        reported_by={"contributor": "A", "handle": "a", "date": "10 Dec 2026"}))
    assert_error(tree, "'10 Dec 2026' does not match")
    edit(tree, rel, lambda d: d["provenance"]["baselines"][0].update(
        reported_by={"contributor": "A", "handle": "a", "date": "2026-12-10"},
        source={"kind": "arxiv", "ref": "arXiv 2610.31362"}))
    assert_error(tree, "'arXiv 2610.31362' is not a valid arxiv reference")
    edit(tree, rel, lambda d: d["provenance"]["baselines"][0].update(
        source={"kind": "url", "ref": "http://example.org/not-https"}))
    assert_error(tree, "is not a valid url reference")


def test_claim_on_a_track_the_problem_does_not_have(tree: Path) -> None:
    def drop_upper(d: dict[str, Any]) -> None:
        del d["tracks"]["upper"]
    edit(tree, f"problems/{CWC}/problem.json", drop_upper)
    assert_error(tree, "provenance.literature[1]: track 'upper' is not a track of this problem")


def test_relation_rules(tree: Path) -> None:
    rel = "problems/upper-lower-matmul-rank-n5-z/problem.json"
    edit(tree, rel, lambda d: d["relations"][0].update(carries_bound=True))
    assert_error(tree, "a bound is carried along an edge only when a transfer verifier file exists")
    transfer = "families/upper-lower-matmul-rank/transfer_z_to_f2.py"
    edit(tree, rel, lambda d: d["relations"][0].update(transfer=transfer))
    assert_error(tree, "a bound is carried along an edge only when a transfer verifier file exists")
    (tree / transfer).write_text("# placeholder transfer verifier\n", encoding="utf-8")
    assert_error(tree, "families/upper-lower-matmul-rank/transfer_z_to_f2.py: unexpected file")
    (tree / transfer).unlink()
    transfer = "problems/upper-lower-matmul-rank-n5-z/transfer_to_f2.py"
    (tree / transfer).write_text("# placeholder transfer verifier\n", encoding="utf-8")
    edit(tree, rel, lambda d: d["relations"][0].update(transfer=transfer))
    assert errors_of(tree) == [], "with a transfer verifier on disk the edge may carry the bound"
    edit(tree, rel, lambda d: d["relations"][0].update(carries_bound=False, target="upper-lower-matmul-rank-n5-f2"))
    assert_error(tree, "target must name a track")
    edit(tree, rel, lambda d: d["relations"][0].update(target="upper-lower-matmul-rank-n6-f2#upper"))
    assert_error(tree, "target 'upper-lower-matmul-rank-n6-f2' does not resolve")
    edit(tree, rel, lambda d: d["relations"][0].update(target="upper-lower-matmul-rank-n5-z#upper"))
    assert_error(tree, "points at the problem itself")
    edit(tree, rel, lambda d: d["relations"][0].update(target="2511-10786-structured-matmul#upper"))
    assert errors_of(tree) == [], "an alias is a valid relation target"
    edit(tree, rel, lambda d: d["relations"][0].update(type="special_case_of"))
    assert_error(tree, "only implies_bound_on edges name tracks or carry bounds")
    edit(tree, rel, lambda d: d["relations"][0].pop("source"))
    assert_error(tree, "missing required key 'source'")


# ---------------------------------------------------------------- family files

def test_family_rules(tree: Path) -> None:
    rel = "families/schur/family.json"
    original = read(tree, rel)

    def with_family(change: Callable[[dict[str, Any]], None]) -> None:
        doc = copy.deepcopy(original)
        change(doc)
        write(tree, rel, doc)

    with_family(lambda d: d["params"][0].update(id_key="v"))
    assert_error(tree, "id_key 'v' is reserved for the family version")
    with_family(lambda d: d["params"][0].update(id_key=""))
    assert_error(tree, "an integer parameter needs a non-empty id_key")
    with_family(lambda d: d["params"][0].update(min=-3))
    assert_error(tree, "min must be >= 0")
    with_family(lambda d: d["id_examples"][0].update(id="schur-6"))
    assert_error(tree, "computed schur-k6, file says schur-6")
    with_family(lambda d: d["tracks"]["lower"]["certificate"].update(trust="theorem"))
    assert_error(tree, "a theorem-backed certificate must cite what it relies_on")
    with_family(lambda d: d["tracks"]["upper"]["certificate"].update(trust="definition"))
    assert_error(tree, "a track without a certificate has no trust level")
    with_family(lambda d: d.update(constraints=[["k", "=<", 9]]))
    assert_error(tree, "constraint comparator '=<'")
    with_family(lambda d: d.update(normalize=[{"op": "round_up_to_even", "param": "q", "reason": "not a parameter of this family"}]))
    assert_error(tree, "'q' is not an integer parameter")
    with_family(lambda d: d.update(colour="blue"))
    assert_error(tree, "unexpected key 'colour'")


def test_family_name_cannot_look_like_a_version(tree: Path) -> None:
    doc = read(tree, "families/schur/family.json")
    doc.update(family="schur-v2", id_examples=[])
    write(tree, "families/schur-v2/family.json", doc)
    assert_error(tree, "family name must not end in -v<N>")


def test_new_family_version_gives_new_ids_and_keeps_the_old_ones(tree: Path) -> None:
    v1 = read(tree, "families/schur/family.json")
    v2 = copy.deepcopy(v1)
    v2.update(version=2, changes="Hypothetical: x = y is no longer allowed, which changes which colourings are accepted.")
    v2["id_examples"] = [{"params": {"k": 6}, "id": "schur-v2-k6"}]
    write(tree, "families/schur/family.json", v2)
    assert_error(tree, "version 2 is current but v1.json is missing")
    write(tree, "families/schur/v1.json", v1)
    assert errors_of(tree) == []
    new = read(tree, "problems/schur-k6/problem.json")
    new.update(id="schur-v2-k6", family_version=2, aliases=[], xrefs=[])
    new["tracks"] = {"upper": {"scoring": "literature-only"}}
    new["provenance"] = {}
    write(tree, "problems/schur-v2-k6/problem.json", new)
    reg = pid.load_registry(pid.FsTree(tree))
    assert reg.errors == []
    assert reg.resolve("schur-k6") == "schur-k6" and reg.resolve("schur-v2-k6") == "schur-v2-k6"
    assert reg.problems["schur-k6"]["family_version"] == 1


# ---------------------------------------------------------------- the schema subset validator

def test_schema_validator_subset() -> None:
    schema = {
        "type": "object", "additionalProperties": False, "required": ["a"],
        "properties": {
            "a": {"type": "integer", "minimum": 1, "maximum": 3},
            "b": {"type": "array", "uniqueItems": True, "minItems": 1, "items": {"$ref": "#/$defs/word"}},
            "c": {"type": ["string", "integer"]},
        },
        "$defs": {"word": {"type": "string", "pattern": "^[a-z]+$", "maxLength": 3}},
    }
    ok = pid.validate_schema({"a": 2, "b": ["ab", "c"], "c": 5}, schema, schema)
    assert ok == []
    assert pid.validate_schema({"a": True}, schema, schema) == ["$.a: expected integer"]
    assert pid.validate_schema({"a": 4}, schema, schema) == ["$.a: above maximum 3"]
    assert pid.validate_schema({"b": []}, schema, schema)[0] == "$: missing required key 'a'"
    assert any("unique" in e for e in pid.validate_schema({"a": 1, "b": ["x", "x"]}, schema, schema))
    assert any("does not match" in e for e in pid.validate_schema({"a": 1, "b": ["X"]}, schema, schema))
    assert any("unexpected key 'z'" in e for e in pid.validate_schema({"a": 1, "z": 0}, schema, schema))
    assert pid.validate_schema({"a": 1, "c": 1.5}, schema, schema) == ["$.c: expected string or integer"]
    assert "unsupported keywords" in pid.validate_schema(1, {"oneOf": []}, {})[0]


def test_schema_files_use_only_supported_keywords() -> None:
    """A keyword the validator ignores would be a rule that looks enforced and is not."""
    def walk(node: Any, in_properties: bool = False) -> None:
        if isinstance(node, dict):
            if not in_properties:
                keys = {k for k in node if k not in ("x-xref-dbs",)}
                assert keys <= pid._SUPPORTED, sorted(keys - pid._SUPPORTED)
            for key, value in node.items():
                if key == "x-xref-dbs":
                    continue
                walk(value, in_properties=(key in ("properties", "$defs") and not in_properties))
        elif isinstance(node, list):
            for item in node:
                walk(item)

    for name in ("family.schema.json", "problem.schema.json"):
        walk(json.loads((REPO_ROOT / "schemas" / name).read_text(encoding="utf-8")))


# ---------------------------------------------------------------- command line

def run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-I", str(REPO_ROOT / "scripts" / "problem_id.py"), *args],
        capture_output=True, text=True,
    )


def test_cli_check_passes_on_the_repository() -> None:
    proc = run_cli("check")
    assert proc.returncode == 0, proc.stderr
    assert "5 families, 7 problems, 5 aliases" in proc.stdout


def test_cli_id_normalizes() -> None:
    proc = run_cli("id", "--family", "binary-constant-weight-code", "--param", "n=28", "--param", "d=9", "--param", "w=16")
    out = json.loads(proc.stdout)
    assert out["id"] == CWC and out["normalized"] is True and out["registered"] is True
    assert out["params"] == {"n": 28, "d": 10, "w": 12}
    fresh = json.loads(run_cli("id", "--family", "schur", "--param", "k=7").stdout)
    assert fresh == {"id": "schur-k7", "family": "schur", "family_version": 1, "params": {"k": 7},
                     "normalized": False, "registered": False}
    assert run_cli("id", "--family", "schur", "--param", "k=0").returncode == 1
    assert run_cli("id", "--family", "no-such-family").returncode == 1


def test_cli_resolve() -> None:
    by_alias = json.loads(run_cli("resolve", "2611-22205-hales-jewett").stdout)
    assert by_alias["id"] == "hales-jewett-t8-r3" and by_alias["via"] == "alias"
    assert by_alias["tracks"]["lower"]["legacy"]["metric_args"] == ["--row", "8,3"]
    by_track = json.loads(run_cli("resolve", "binary-cyclic-covering-sequence-n9-r1#upper").stdout)
    assert list(by_track["tracks"]) == ["upper"] and by_track["via"] == "id"
    assert run_cli("resolve", "schur-k9").returncode == 1
    assert run_cli("resolve", "schur-k6#sideways").returncode == 1


def test_checkable_tracks_point_at_a_verifier_that_accepts_their_row() -> None:
    """hales-jewett-t11-r2 is not scored by the old board, but its row replays through the same verifier."""
    reg = pid.load_registry(pid.FsTree(REPO_ROOT))
    legacy = reg.problems["hales-jewett-t11-r2"]["tracks"]["lower"]["legacy"]
    folder = REPO_ROOT / "papers" / legacy["benchmark"]
    proc = subprocess.run(
        [sys.executable, "-I", "-O", str(folder / "verify.py"), *legacy["metric_args"],
         str(folder / "submissions" / "queelius_2026_rabung_improvements.json")],
        capture_output=True, text=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert json.loads(proc.stdout)["metric_value"] == 40232
