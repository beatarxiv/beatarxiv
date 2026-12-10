"""Symmetric parameter orderings must collapse to one problem id (RFC 0002, section 2.1)."""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import validate  # noqa: E402


def _families() -> dict[str, dict]:
    families, errors = validate.load_families(REPO_ROOT)
    assert errors == []
    return families


def _errors(family: str, params: dict[str, int]) -> list[str]:
    """Identity errors for one synthetic benchmark whose id is derived correctly."""
    families = _families()
    problem = {"family": family, "params": params}
    pid = validate.derive_problem_id(problem, families[family])
    return validate.check_identity({pid: {"id": pid, "problem": problem}}, families)


def test_repo_benchmarks_already_satisfy_the_symmetry_constraints() -> None:
    papers = {
        p.name: json.loads((p / "paper.json").read_text(encoding="utf-8"))
        for p in sorted((REPO_ROOT / "papers").iterdir()) if p.is_dir()
    }
    assert validate.check_identity(papers, _families()) == []


def test_ramsey_is_normalized_to_s_at_most_t() -> None:
    assert _errors("ramsey", {"s": 4, "t": 6}) == []
    assert _errors("ramsey", {"s": 5, "t": 5}) == []
    errs = _errors("ramsey", {"s": 6, "t": 4})
    assert any("param s=6 violates constraint lte t=4" in e and "R(s, t) = R(t, s)" in e for e in errs), errs


def test_matmul_rank_is_normalized_to_sorted_dimensions() -> None:
    assert _errors("matmul-rank-z", {"m": 3, "n": 3, "p": 3}) == []
    assert _errors("matmul-rank-z", {"m": 4, "n": 4, "p": 5}) == []
    for params in ({"m": 5, "n": 4, "p": 4}, {"m": 4, "n": 5, "p": 4}, {"m": 3, "n": 5, "p": 4}):
        errs = _errors("matmul-rank-z", params)
        assert any("violates constraint lte" in e for e in errs), (params, errs)


def test_zarankiewicz_is_normalized_up_to_transposition() -> None:
    assert _errors("zarankiewicz", {"m": 13, "n": 19, "s": 3, "t": 3}) == []
    # m < n: the forbidden shape is free, because transposing would break m <= n.
    assert _errors("zarankiewicz", {"m": 13, "n": 19, "s": 4, "t": 3}) == []
    assert _errors("zarankiewicz", {"m": 10, "n": 10, "s": 3, "t": 4}) == []

    errs = _errors("zarankiewicz", {"m": 19, "n": 13, "s": 3, "t": 3})
    assert any("param m=19 violates constraint lte n=13" in e for e in errs), errs
    # m = n: only the tie-break s <= t separates z(n, n; s, t) from z(n, n; t, s).
    errs = _errors("zarankiewicz", {"m": 10, "n": 10, "s": 4, "t": 3})
    assert any("param s=4 violates constraint lte t=3" in e for e in errs), errs


def test_when_equal_must_name_integer_params(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    (root / "families").mkdir(parents=True)
    shutil.copytree(REPO_ROOT / "schemas", root / "schemas")
    fam = json.loads((REPO_ROOT / "families" / "zarankiewicz.json").read_text(encoding="utf-8"))

    (root / "families" / "zarankiewicz.json").write_text(json.dumps(fam), encoding="utf-8")
    assert validate.load_families(root)[1] == []

    fam["constraints"][1]["when_equal"] = ["m", "q"]
    (root / "families" / "zarankiewicz.json").write_text(json.dumps(fam), encoding="utf-8")
    errs = validate.load_families(root)[1]
    assert any("must reference integer params" in e for e in errs), errs

    fam["constraints"][1]["when_equal"] = ["m"]
    (root / "families" / "zarankiewicz.json").write_text(json.dumps(fam), encoding="utf-8")
    assert validate.load_families(root)[1], "when_equal needs exactly two parameter names"
