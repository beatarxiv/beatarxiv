"""Family versions: a change of meaning gets a new family <base>-v<N>, never a silent edit."""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import validate  # noqa: E402


def _schur() -> dict:
    return json.loads((REPO_ROOT / "families" / "schur.json").read_text(encoding="utf-8"))


def _root(tmp_path: Path, families: list[dict]) -> Path:
    """A throwaway repo root holding the real schemas and the given family files."""
    root = tmp_path / "repo"
    if root.exists():
        shutil.rmtree(root)
    (root / "families").mkdir(parents=True)
    shutil.copytree(REPO_ROOT / "schemas", root / "schemas")
    for fam in families:
        (root / "families" / f"{fam['family']}.json").write_text(json.dumps(fam), encoding="utf-8")
    return root


def _version(n: int, supersedes: str | None) -> dict:
    fam = {**_schur(), "family": f"schur-v{n}"}
    if supersedes is not None:
        fam["supersedes"] = supersedes
    return fam


def test_repo_families_have_no_version_errors() -> None:
    families, errors = validate.load_families(REPO_ROOT)
    assert errors == []
    assert validate.check_family_versions(families) == []


def test_a_new_version_gets_its_own_ids_and_the_old_ids_stay(tmp_path: Path) -> None:
    root = _root(tmp_path, [_schur(), _version(2, "schur"), _version(3, "schur-v2")])
    families, errors = validate.load_families(root)
    assert errors == []
    old = {"family": "schur", "params": {"k": 6}}
    new = {"family": "schur-v2", "params": {"k": 6}}
    assert validate.derive_problem_id(old, families["schur"]) == "schur-k6"
    assert validate.derive_problem_id(new, families["schur-v2"]) == "schur-v2-k6"
    papers = {"schur-k6": {"id": "schur-k6", "problem": old}, "schur-v2-k6": {"id": "schur-v2-k6", "problem": new}}
    assert validate.check_identity(papers, families) == []


def test_a_versioned_family_must_supersede_the_previous_version(tmp_path: Path) -> None:
    errs = validate.load_families(_root(tmp_path, [_schur(), _version(2, None)]))[1]
    assert any("version 2 of 'schur' must set supersedes to 'schur'" in e for e in errs), errs

    # Version 3 cannot skip version 2.
    errs = validate.load_families(_root(tmp_path, [_schur(), _version(3, "schur")]))[1]
    assert any("must set supersedes to 'schur-v2'" in e for e in errs), errs

    # The superseded family has to exist.
    errs = validate.load_families(_root(tmp_path, [_version(2, "schur")]))[1]
    assert any("not a family in families/" in e for e in errs), errs


def test_version_numbers_start_at_two(tmp_path: Path) -> None:
    for name in ("schur-v1", "schur-v0", "schur-v02"):
        fam = {**_schur(), "family": name, "supersedes": "schur"}
        errs = validate.load_families(_root(tmp_path, [_schur(), fam]))[1]
        assert any("start at -v2" in e for e in errs), (name, errs)


def test_supersedes_is_only_for_versioned_families(tmp_path: Path) -> None:
    other = {**_schur(), "family": "schur-threshold", "supersedes": "schur"}
    errs = validate.load_families(_root(tmp_path, [_schur(), other]))[1]
    assert any("supersedes is only allowed on a versioned family" in e for e in errs), errs


def test_parameter_name_v_is_reserved(tmp_path: Path) -> None:
    fam = _schur()
    fam["params"] = [{"name": "v", "description": "would read as a version", "minimum": 1}]
    errs = validate.load_families(_root(tmp_path, [fam]))[1]
    assert any("parameter name 'v' is reserved" in e for e in errs), errs
