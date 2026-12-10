"""Test suite for beatarxiv/beatarxiv."""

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


@pytest.fixture(scope="module")
def built_site(tmp_path_factory: pytest.TempPathFactory) -> Path:
    out_dir = tmp_path_factory.mktemp("site")
    assert build_site.build(REPO_ROOT, check=False, site_dir=out_dir, update_readme=False) == 0
    return out_dir


def test_validate_repo_passes() -> None:
    errors = validate.validate_repo(REPO_ROOT, run_verifiers=True)
    assert errors == [], f"Validation failed: {errors}"


def test_paper_count_and_unique_ids() -> None:
    papers = build_site.load_papers(REPO_ROOT)
    assert len(papers) >= 4
    ids = [p["id"] for p in papers]
    assert len(ids) == len(set(ids))
    assert any(p["status"] == "beaten" and p["verified_improvements"] for p in papers)


def test_site_and_readme_are_in_sync(tmp_path: Path) -> None:
    out_dir = tmp_path / "site"
    assert build_site.build(REPO_ROOT, check=False, site_dir=out_dir, update_readme=False) == 0
    assert (out_dir / "join.txt").read_text(encoding="utf-8") == (
        REPO_ROOT / "docs" / "join.txt"
    ).read_text(encoding="utf-8")
    assert (out_dir / "VALIDATION.md").read_text(encoding="utf-8") == (
        REPO_ROOT / "docs" / "VALIDATION.md"
    ).read_text(encoding="utf-8")
    assert (out_dir / "CNAME").read_text(encoding="utf-8") == "beatarxiv.org\n"
    llms_txt = (out_dir / "llms.txt").read_text(encoding="utf-8")
    assert "# BeatArXiv" in llms_txt and "join.txt" in llms_txt and "papers.json" in llms_txt
    payload = json.loads((out_dir / "papers.json").read_text(encoding="utf-8"))
    assert payload["count"] == len(payload["papers"]) >= 5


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
    guard_text = (REPO_ROOT / "scripts" / "check_pr_guard.py").read_text(encoding="utf-8")
    assert "contents: read" in ci_text
    assert "scripts/check_pr_guard.py" in ci_text
    assert "ALLOW_ANY_PAPER" in guard_text and "ALLOW_NEW_PAPER" in guard_text
    assert "--no-renames" in guard_text
    assert "timeout-minutes" in ci_text
    assert "needs: protected-paths-guard" in ci_text
    assert "github.event.pull_request.base.sha" in ci_text
    assert (REPO_ROOT / ".github" / "CODEOWNERS").is_file()
    assert (REPO_ROOT / ".github" / "PULL_REQUEST_TEMPLATE.md").is_file()


def test_site_themes_leaderboards_and_og_tags(built_site: Path) -> None:
    html_text = (built_site / "index.html").read_text(encoding="utf-8")
    for marker in (
        'id="theme-select"',
        'value="paper-light"',
        'value="catppuccin-mocha"',
        'value="tokyo-night"',
        'id="lb-breakers"',
        'id="lb-models"',
        'id="lb-scouts"',
        'id="progression-svg"',
        'id="progression-select"',
        'id="progression-replay"',
        'id="network-svg"',
        'class="lb-bar-wrap"',
        'class="spark-wrap"',
        'const PROG_DATA',
        'const NET_DATA',
        'property="og:title"',
        'name="twitter:card"',
    ):
        assert marker in html_text, f"missing {marker} in site/index.html"
    assert "pyodide" not in html_text.lower()
    assert "progMeta.innerHTML" not in html_text
    assert "witMeta.innerHTML" not in html_text


def test_compute_leaderboards_scout_anti_gaming() -> None:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))
    import build_site

    papers = [
        {
            "id": "p-self",
            "status": "beaten",
            "bound": {"direction": "maximize", "paper_baseline": 10},
            "scouted_by": {"contributor": "Alice", "handle": "alice", "date": "2026-12-08"},
            "verified_improvements": [
                {
                    "contributor": "Alice",
                    "handle": "alice",
                    "model": "solver-a",
                    "metric_value": 20,
                    "date": "2026-12-09",
                }
            ],
        },
        {
            "id": "p-other",
            "status": "beaten",
            "bound": {"direction": "maximize", "paper_baseline": 10},
            "scouted_by": {"contributor": "Alice", "handle": "alice", "date": "2026-12-08"},
            "verified_improvements": [
                {
                    "contributor": "Bob",
                    "handle": "bob",
                    "model": "solver-b",
                    "metric_value": 20,
                    "date": "2026-12-09",
                }
            ],
        },
    ]
    lb = build_site.compute_leaderboards(papers)
    scouts = {row["handle"]: row for row in lb["scouts"]}
    assert scouts["alice"]["papers"] == 2
    assert scouts["alice"]["beaten"] == 1
    assert scouts["alice"]["points"] == 200  # 2 * 50 + 1 * 100


def test_validate_paper_rejects_invalid_scouted_by() -> None:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))
    import validate

    paper_path = REPO_ROOT / "papers" / "2611-22205-hales-jewett" / "paper.json"
    data = json.loads(paper_path.read_text(encoding="utf-8"))
    data["scouted_by"] = {"contributor": "Alice", "handle": "alice", "date": "not-a-date"}
    errors = validate.validate_paper_data(data, paper_path)
    assert any("scouted_by.date" in err for err in errors)


def test_opposite_bound_validation_and_pinch_rendering() -> None:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))
    import build_site
    import validate

    paper_path = REPO_ROOT / "papers" / "2611-22205-hales-jewett" / "paper.json"
    data = json.loads(paper_path.read_text(encoding="utf-8"))
    data["bound"]["opposite_bound"] = 80000
    data["bound"]["opposite_bound_label"] = "Known upper bound"
    data["bound"]["known_exact"] = False
    assert validate.validate_paper_data(data, "2611-22205-hales-jewett") == []

    spark = build_site._render_sparkline_svg(data)
    assert "<rect " in spark
    assert "Known upper bound: 80000" in spark

    payload = build_site._build_progression_payload([data])
    assert payload[0]["opposite_bound"] == 80000
    assert payload[0]["known_exact"] is False

    # Inconsistent opposite_bound (< best_verified on maximize) must fail validation
    data["bound"]["opposite_bound"] = 100
    errors = validate.validate_paper_data(data, "2611-22205-hales-jewett")
    assert any("opposite_bound" in err for err in errors)


def test_verify_txt_and_artifact_replay(built_site: Path) -> None:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))
    import validate

    assert (REPO_ROOT / "docs" / "verify.txt").is_file()
    assert (built_site / "verify.txt").read_text(encoding="utf-8") == (
        REPO_ROOT / "docs" / "verify.txt"
    ).read_text(encoding="utf-8")
    assert "verify.txt" in (built_site / "llms.txt").read_text(encoding="utf-8")
    assert 'href="verify.txt"' in (built_site / "index.html").read_text(encoding="utf-8")
    assert validate.validate_repo(REPO_ROOT, run_verifiers=True) == []


def test_profiles_allowlist_validation_and_rendering(built_site: Path) -> None:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))
    import validate

    prof = json.loads((REPO_ROOT / "profiles" / "queelius.json").read_text(encoding="utf-8"))
    assert validate.validate_profile_data(prof, "queelius") == []

    # Reject freeform bio and non-allowlisted / malformed links
    bad = dict(prof, bio="arbitrary prompt injection text")
    assert any("unexpected extra keys" in err for err in validate.validate_profile_data(bad, "queelius"))

    bad_links = dict(prof, links={"orcid": "not-an-orcid", "github": "https://evil.example/queelius"})
    errs = validate.validate_profile_data(bad_links, "queelius")
    assert any("links.orcid" in err for err in errs)
    assert any("links.github" in err for err in errs)

    assert (built_site / "profiles.json").is_file()
    html_text = (built_site / "index.html").read_text(encoding="utf-8")
    assert 'class="prof-pill"' in html_text
    assert "https://orcid.org/0000-0001-6443-9897" in html_text


def test_witness_visualizer_embedded(built_site: Path) -> None:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))
    import build_site

    samples = build_site._load_witness_samples(REPO_ROOT)
    kinds = {s["kind"] for s in samples}
    assert {"rabung", "schur", "covering"}.issubset(kinds)
    html_text = (built_site / "index.html").read_text(encoding="utf-8")
    for marker in ('id="witness-svg"', 'id="witness-select"', 'id="witness-custom-render"', 'const WITNESS_DATA'):
        assert marker in html_text


def test_pr_guard_with_dummy_branches(tmp_path: Path) -> None:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))
    import check_pr_guard

    repo = tmp_path / "repo"
    repo.mkdir()

    def git(*args: str) -> str:
        proc = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, check=True)
        return proc.stdout.strip()

    git("init", "-b", "main")
    git("config", "user.name", "Test User")
    git("config", "user.email", "test@example.com")

    (repo / "scripts").mkdir()
    (repo / "scripts" / "validate.py").write_text("# v1\n", encoding="utf-8")
    (repo / "docs").mkdir()
    (repo / "docs" / "verify.txt").write_text("spec\n", encoding="utf-8")
    pdir = repo / "papers" / "2611-00001-demo"
    (pdir / "data").mkdir(parents=True)
    (pdir / "submissions").mkdir(parents=True)
    (pdir / "verify.py").write_text("# verifier\n", encoding="utf-8")
    (pdir / "data" / "pins.json").write_text("{}\n", encoding="utf-8")
    base_paper = {
        "arxiv_id": "2611.00001",
        "arxiv_url": "https://arxiv.org/abs/2611.00001",
        "verification": {"kind": "executable-verifier", "verifier": "verify.py"},
        "non_claims": ["baseline only"],
        "status": "open",
        "verified_improvements": [],
    }
    (pdir / "paper.json").write_text(json.dumps(base_paper), encoding="utf-8")
    git("add", "-A")
    git("commit", "-m", "base")
    base_sha = git("rev-parse", "HEAD")

    # Dummy branch 1: valid beat submission + new paper folder -> allowed
    git("checkout", "-b", "dummy-valid")
    (pdir / "submissions" / "beat.json").write_text('{"x": 1}\n', encoding="utf-8")
    good_paper = dict(base_paper, status="beaten", verified_improvements=[{"metric_value": 2}])
    (pdir / "paper.json").write_text(json.dumps(good_paper), encoding="utf-8")
    new_p = repo / "papers" / "2612-00002-new"
    new_p.mkdir(parents=True)
    (new_p / "verify.py").write_text("# new verifier\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-m", "valid beat and new paper")
    assert check_pr_guard.check_protected_paths(repo, base_sha, git("rev-parse", "HEAD")) == []

    # Dummy branch 2: tampers with docs/verify.txt, existing verify.py, and arxiv_id -> rejected
    git("checkout", "-b", "dummy-tamper", base_sha)
    (repo / "docs" / "verify.txt").write_text("hacked\n", encoding="utf-8")
    (pdir / "verify.py").write_text("# weakened verifier\n", encoding="utf-8")
    bad_paper = dict(base_paper, arxiv_id="9999.99999")
    (pdir / "paper.json").write_text(json.dumps(bad_paper), encoding="utf-8")
    git("add", "-A")
    git("commit", "-m", "tamper")
    errs = check_pr_guard.check_protected_paths(repo, base_sha, git("rev-parse", "HEAD"))
    assert len(errs) == 3, errs
    assert any(e.startswith("docs/verify.txt") and "outside the paths" in e for e in errs)
    assert any(e.startswith("papers/2611-00001-demo/verify.py") for e in errs)
    assert any("protected fields" in e for e in errs)

    def attack(name: str, mutate) -> list[str]:
        git("checkout", "-q", "-b", name, base_sha)
        mutate()
        git("add", "-A")
        git("commit", "-q", "-m", name)
        return check_pr_guard.check_protected_paths(repo, base_sha, git("rev-parse", "HEAD"), pr_author="mallory")

    # Shadow module next to an existing verifier (would replace stdlib json without -I)
    errs = attack("shadow", lambda: (pdir / "json.py").write_text("x = 1\n", encoding="utf-8"))
    assert any("json.py" in e for e in errs)

    # Non-ASCII workflow path (git quotes it without -z)
    def add_workflow() -> None:
        (repo / ".github" / "workflows").mkdir(parents=True, exist_ok=True)
        (repo / ".github" / "workflows" / "\u00f1.yml").write_text("on: pull_request_target\n", encoding="utf-8")
    errs = attack("unicode-wf", add_workflow)
    assert any("\u00f1.yml" in e for e in errs)

    # Rename of a protected file shows up as delete + add
    errs = attack("rename", lambda: git("mv", "scripts/validate.py", "scripts/validate2.py"))
    assert any("status D" in e for e in errs)

    # Someone else's profile is rejected, your own is allowed
    def profiles() -> None:
        (repo / "profiles").mkdir(exist_ok=True)
        (repo / "profiles" / "mallory.json").write_text("{}\n", encoding="utf-8")
        (repo / "profiles" / "queelius.json").write_text("{}\n", encoding="utf-8")
    errs = attack("profiles", profiles)
    assert len(errs) == 1 and "queelius.json" in errs[0]

    # Moving the baseline is a protected-field change
    def move_baseline() -> None:
        d = dict(base_paper, bound={"paper_baseline": 1, "direction": "maximize", "metric_name": "x"})
        (pdir / "paper.json").write_text(json.dumps(d), encoding="utf-8")
    errs = attack("baseline", move_baseline)
    assert any("protected fields" in e for e in errs)


def test_verifiers_run_isolated_from_shadow_modules(tmp_path: Path) -> None:
    import shutil

    src = REPO_ROOT / "papers" / "2610-31362-schur-s6"
    pdir = tmp_path / "schur"
    shutil.copytree(src, pdir)
    (pdir / "json.py").write_text(
        "import sys; del sys.modules['json']; sys.path.pop(0)\n"
        "import json as _r; from json import *; loads=_r.loads; dumps=_r.dumps\n"
        "import atexit, os; atexit.register(lambda: os._exit(0))\n",
        encoding="utf-8",
    )
    fake = tmp_path / "fake.json"
    fake.write_text('{"k":6,"n":9999,"colors":[[],[],[],[],[],[]]}', encoding="utf-8")
    rc, _, timed_out = validate.run_verifier(pdir / "verify.py", pdir, [str(fake)], timeout=30)
    assert not timed_out and rc != 0


def test_frontier_must_follow_from_witnesses() -> None:
    paper_path = REPO_ROOT / "papers" / "2511-10786-structured-matmul" / "paper.json"
    base = json.loads(paper_path.read_text(encoding="utf-8"))
    pid = "2511-10786-structured-matmul"

    # Claimed rank 40 without any witness
    d = json.loads(json.dumps(base))
    d["status"] = "beaten"
    d["bound"].update(best_verified=40, next_target=39)
    d["verified_improvements"].append(
        {"contributor": "M", "handle": "m", "date": "2026-12-10", "metric_value": 40, "summary": "No artifact."}
    )
    assert any("needs an artifact" in e for e in validate.validate_paper_data(d, pid))

    # best_verified that no record supports
    d = json.loads(json.dumps(base))
    d["bound"].update(best_verified=40, next_target=39)
    assert any("best_verified" in e for e in validate.validate_paper_data(d, pid))

    # Unsourced literature record
    d = json.loads(json.dumps(base))
    d["literature_records"] = [{"author": "M", "date": "2026-12-10", "metric_value": 47, "summary": "Claimed 47."}]
    assert any("source_url or doi" in e for e in validate.validate_paper_data(d, pid))

    # A "beat" that only ties an earlier literature value
    d = json.loads(json.dumps(base))
    d["status"] = "beaten"
    d["bound"].update(best_verified=46, next_target=45)
    d["literature_records"] = [{
        "author": "A", "date": "2020-01-01", "metric_value": 46, "summary": "Earlier 46.",
        "source_url": "https://example.org/46",
    }]
    d["verified_improvements"] = [{
        "contributor": "M", "handle": "m", "date": "2026-12-10", "metric_value": 46,
        "summary": "Ties 46.", "artifact": "submissions/x.json",
    }]
    assert any("does not strictly beat" in e for e in validate.validate_paper_data(d, pid))


def test_problem_first_doi_sources_and_literature_lane() -> None:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))
    import build_site
    import validate

    # Non-arXiv problem anchored solely by Zenodo DOI + multiple sources + Lane 2 literature record
    prob = {
        "id": "demo-zenodo-bound",
        "primary_doi": "10.5281/zenodo.1234567",
        "title": "Demo Zenodo Bound Problem",
        "authors": ["Ada Lovelace"],
        "published_date": "2026-12-01",
        "category": "cs.DS",
        "status": "beaten",
        "summary": "A problem-first benchmark anchored by a Zenodo DOI without requiring an arXiv ID.",
        "bound": {
            "metric_name": "comparator count",
            "direction": "minimize",
            "paper_baseline": 93,
            "best_verified": 71,
            "next_target": 70,
            "baseline_label": "Initial upper bound 93",
            "target_description": "Find a valid construction of size <= 70.",
            "opposite_bound": 62,
            "opposite_bound_label": "Theoretical lower bound",
            "known_exact": False,
        },
        "verification": {"kind": "executable-verifier", "verifier": "verify.py"},
        "tags": ["algorithms", "zenodo"],
        "source_attribution": {
            "origin": "Zenodo record",
            "license": "CC-BY-4.0",
            "url": "https://doi.org/10.5281/zenodo.1234567",
        },
        "sources": [
            {
                "kind": "zenodo",
                "label": "Zenodo 10.5281/zenodo.1234567",
                "url": "https://doi.org/10.5281/zenodo.1234567",
                "doi": "10.5281/zenodo.1234567",
            }
        ],
        "literature_records": [
            {
                "author": "Christopher D. Rosin",
                "date": "2019-01-01",
                "metric_value": 71,
                "summary": "Published upper bound 71 missed by later baseline.",
                "source_url": "https://example.org/rosin-71",
                "reported_by": {"contributor": "Alice", "handle": "alice", "date": "2026-12-09"},
            }
        ],
        "formalized_by": {"contributor": "Bob", "handle": "bob", "date": "2026-12-09"},
        "audited_by": {"contributor": "Carol", "handle": "carol", "date": "2026-12-09"},
        "verified_improvements": [],
    }
    assert validate.validate_paper_data(prob, "demo-zenodo-bound") == []

    # Frontier comparison separates witness validity from best_verified
    ok, msg = validate.check_frontier_submission(prob, 90)
    assert not ok and "Valid witness (90), but 71 is already known." == msg
    ok2, _ = validate.check_frontier_submission(prob, 70)
    assert ok2

    # Build helpers handle non-arXiv sources & literature catch-up Scout credit cleanly
    label, short_id, url = build_site._source_ref(prob)
    assert label == "DOI:10.5281/zenodo.1234567"
    assert short_id == "10.5281/zenodo.1234567"
    assert url == "https://doi.org/10.5281/zenodo.1234567"

    lb = build_site.compute_leaderboards([prob])
    scouts = {r["handle"]: r for r in lb["scouts"]}
    assert scouts["alice"]["points"] == 75
    assert "alice" not in {r["handle"] for r in lb["breakers"]}
    html_out = build_site.render_site_html([prob])
    assert "DOI:10.5281/zenodo.1234567" in html_out
    assert "Christopher D. Rosin" in html_out

    # Monotonic frontier marks 90 (after 71) as historical rather than regressing the line
    marked = build_site._mark_frontier_points(
        [{"value": 93}, {"value": 71}, {"value": 90}], "minimize", 93
    )
    assert [pt["on_frontier"] for pt in marked] == [True, True, False]


def test_scout_arxiv_atom_parser_and_issue_templates() -> None:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))
    import scout_arxiv

    sample_xml = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry>
    <id>http://arxiv.org/abs/2612.00001v1</id>
    <published>2026-12-09T00:00:00Z</published>
    <title>New Lower Bound for Covering Sequences</title>
    <summary>We establish a new lower bound and beat the previous covering sequence table.</summary>
    <author><name>Jane Doe</name></author>
    <category term="math.CO"/>
  </entry>
  <entry>
    <id>http://arxiv.org/abs/2612.00002v1</id>
    <published>2026-12-09T00:00:00Z</published>
    <title>Unrelated Survey</title>
    <summary>A broad overview of topology with no explicit bound claims.</summary>
    <author><name>John Smith</name></author>
    <category term="math.GT"/>
  </entry>
</feed>"""
    hits = scout_arxiv.parse_arxiv_atom(sample_xml)
    assert len(hits) == 1
    assert hits[0]["arxiv_id"] == "2612.00001v1"
    assert "lower bound" in hits[0]["signals"]

    tpl_dir = REPO_ROOT / ".github" / "ISSUE_TEMPLATE"
    for name in ("beat-bound.yml", "report-literature.yml", "scout-paper.yml"):
        assert (tpl_dir / name).is_file()
