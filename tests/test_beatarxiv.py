"""Test suite for queelius/beatarxiv."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import build_site  # noqa: E402
import validate  # noqa: E402


def test_validate_repo_passes() -> None:
    errors = validate.validate_repo(REPO_ROOT, run_verifiers=True)
    assert errors == [], f"Validation failed: {errors}"


def test_paper_count_and_unique_ids() -> None:
    papers = build_site.load_papers(REPO_ROOT)
    assert len(papers) >= 4
    ids = [p["id"] for p in papers]
    assert len(ids) == len(set(ids))
    assert any(p["status"] == "beaten" and p["verified_improvements"] for p in papers)


def test_site_and_readme_are_in_sync() -> None:
    assert build_site.build(REPO_ROOT, check=True) == 0
    assert (REPO_ROOT / "site" / "join.txt").read_text(encoding="utf-8") == (
        REPO_ROOT / "docs" / "join.txt"
    ).read_text(encoding="utf-8")
    assert (REPO_ROOT / "site" / "VALIDATION.md").read_text(encoding="utf-8") == (
        REPO_ROOT / "docs" / "VALIDATION.md"
    ).read_text(encoding="utf-8")
    llms_txt = (REPO_ROOT / "site" / "llms.txt").read_text(encoding="utf-8")
    assert "# BeatArXiv" in llms_txt and "join.txt" in llms_txt and "papers.json" in llms_txt
    payload = json.loads((REPO_ROOT / "site" / "papers.json").read_text(encoding="utf-8"))
    assert payload["count"] == len(payload["papers"]) >= 4


@pytest.mark.parametrize(
    "verifier_path",
    sorted((REPO_ROOT / "papers").glob("*/verify.py")),
    ids=lambda p: p.parent.name,
)
def test_verifiers_pass_self_test_under_python_O(verifier_path: Path) -> None:
    proc = subprocess.run(
        [sys.executable, "-O", str(verifier_path), "--self-test"],
        cwd=verifier_path.parent,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert proc.returncode == 0, f"{verifier_path} failed under -O:\n{proc.stdout}\n{proc.stderr}"


def test_pins_tampering_and_path_traversal_rejected(tmp_path: Path) -> None:
    pdir = tmp_path / "demo"
    shutil.copytree(REPO_ROOT / "papers" / "2610-31362-schur-s6", pdir)
    assert validate.check_pins_file(pdir, "data/pins.json") == []

    base = pdir / "data" / "chen_2026_s6_537.json"
    base.write_text(base.read_text(encoding="utf-8") + " ", encoding="utf-8")
    errs = validate.check_pins_file(pdir, "data/pins.json")
    assert any("SHA-256 mismatch" in e for e in errs), errs

    pins = json.loads((pdir / "data" / "pins.json").read_text(encoding="utf-8"))
    pins["files"] = {"../escape.json": "0" * 64}
    (pdir / "data" / "pins.json").write_text(json.dumps(pins), encoding="utf-8")
    errs2 = validate.check_pins_file(pdir, "data/pins.json")
    assert any("missing or unsafe" in e for e in errs2), errs2


def test_privacy_scanner_catches_leaks(tmp_path: Path) -> None:
    bad = tmp_path / "leak.txt"
    bad.write_text("path=/" + "home" + "/alice/secret\n", encoding="utf-8")
    errs = validate.check_privacy_and_secrets(tmp_path)
    assert any("personal Linux home path" in e for e in errs)


def test_workflows_obey_security_rules() -> None:
    wf_dir = REPO_ROOT / ".github" / "workflows"
    ci_text = (wf_dir / "ci.yml").read_text(encoding="utf-8")
    for wf in wf_dir.glob("*.yml"):
        assert "pull_request_target" not in wf.read_text(encoding="utf-8")
    assert "contents: read" in ci_text
    assert "papers/*/verify.py" in ci_text
    assert "papers/*/data/**" in ci_text
    assert (REPO_ROOT / ".github" / "CODEOWNERS").is_file()
