"""Tests for credits.json v1 export, Field Notes (Tier 2), and per-result social cards."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import build_site
import check_pr_guard
import credits_feed
import field_notes
import result_cards


def _sample_paper(pid: str = "demo-bound-n5", *, artifact: str | None = "submissions/alice_12.json") -> dict:
    beat: dict = {
        "contributor": "Alice Researcher",
        "handle": "Alice-Dev",
        "date": "2026-12-20",
        "model": "Antigravity + C++20",
        "metric_value": 12,
        "summary": "Improved explicit construction.",
    }
    if artifact is not None:
        beat["artifact"] = artifact
    return {
        "id": pid,
        "arxiv_id": "2505.00001",
        "arxiv_url": "https://arxiv.org/abs/2505.00001",
        "title": "Demo explicit bound for n = 5",
        "authors": ["A. Baseline"],
        "published_date": "2025-05-01",
        "category": "math.CO",
        "status": "beaten",
        "difficulty": "stretch",
        "summary": "Beat baseline 10.",
        "bound": {
            "metric_name": "Demo size",
            "direction": "maximize",
            "paper_baseline": 10,
            "best_verified": 12,
            "next_target": 13,
            "baseline_label": "Table 1",
            "target_description": "Find a construction of size at least 13.",
        },
        "verification": {
            "kind": "executable-verifier",
            "verifier": "verify.py",
            "pins": "data/pins.json",
            "witness_format": "JSON",
            "witness_example": "data/baseline.json",
        },
        "tags": ["demo"],
        "source_attribution": {
            "origin": "Demo baseline",
            "license": "CC-BY-4.0",
            "url": "https://arxiv.org/abs/2505.00001",
        },
        "scouted_by": {
            "contributor": "Shannon (agy)",
            "handle": "Shannon (agy)",
            "date": "2026-12-10",
        },
        "verified_improvements": [beat],
        "literature_records": [
            {
                "author": "Earlier Author",
                "date": "2024-01-01",
                "metric_value": 11,
                "summary": "Earlier published bound.",
                "artifact": "submissions/earlier_11.json",
                "reported_by": {
                    "contributor": "Bob Historian",
                    "handle": "bob_hist",
                    "date": "2026-12-15",
                },
            }
        ],
    }


def test_credits_feed_v1_determinism_schema_dedup_attribution_and_sha256(tmp_path: Path) -> None:
    pdir = tmp_path / "papers" / "demo-bound-n5" / "submissions"
    pdir.mkdir(parents=True)
    witness_bytes = b'{"size": 12}\n'
    (pdir / "alice_12.json").write_bytes(witness_bytes)
    expected_sha = hashlib.sha256(witness_bytes).hexdigest()

    paper_a = _sample_paper("demo-bound-n5")
    # Add a coauthored beat pointing to the same artifact: distinct credit id, shared result_id.
    paper_a["verified_improvements"].append({
        "contributor": "Carol Coauthor",
        "handle": "carol",
        "date": "2026-12-20",
        "metric_value": 12,
        "summary": "Coauthored construction.",
        "artifact": "submissions/alice_12.json",
    })
    paper_b = _sample_paper("alpha-bound-n3", artifact=None)
    paper_b["verified_improvements"][0].pop("date")
    paper_b["verified_improvements"][0].pop("model")

    raw_ab = credits_feed.render_credits_json([paper_a, paper_b], root=tmp_path)
    raw_ba = credits_feed.render_credits_json([paper_b, paper_a], root=tmp_path)
    assert raw_ab == raw_ba

    feed = json.loads(raw_ab)
    assert "generated_at" not in feed
    assert feed["schema_version"] == 1
    assert feed["project"] == "onebetter"
    assert feed["project_name"] == "OneBetter"
    assert feed["project_url"] == "https://onebetter.beatarxiv.org/"
    assert credits_feed.validate_credits_feed(
        feed, expected_host="onebetter.beatarxiv.org", expected_project="onebetter"
    ) == []

    # Deterministic ordering: (date desc, id asc), undated entries last.
    entries = feed["contributions"]
    dates_and_ids = [(e.get("date", ""), e["id"]) for e in entries]
    expected_order = sorted(dates_and_ids, key=lambda x: x[1])
    expected_order.sort(key=lambda x: x[0], reverse=True)
    assert dates_and_ids == expected_order

    # Coauthored beats share result_id but have unique credit IDs.
    demo_beats = [e for e in entries if e["kind"] == "beat" and e["target_id"] == "demo-bound-n5"]
    assert len(demo_beats) == 2
    assert len({e["id"] for e in demo_beats}) == 2
    assert {e["result_id"] for e in demo_beats} == {"artifact:demo-bound-n5:alice_12"}

    alice_beat = next(e for e in demo_beats if e.get("handle") == "alice-dev")
    assert alice_beat["status"] == "verified"
    assert alice_beat["attribution"] == "authenticated"
    assert alice_beat["active_record"] is True
    assert alice_beat["artifact_sha256"] == expected_sha
    assert alice_beat["url"] == "https://onebetter.beatarxiv.org/problems/demo-bound-n5/"

    # Free-form handle ("Shannon (agy)") omits `handle` completely and sets attribution="claimed".
    scout = next(e for e in entries if e["kind"] == "scout" and e["target_id"] == "demo-bound-n5")
    assert "handle" not in scout
    assert scout["attribution"] == "claimed"
    assert scout["status"] == "reported"
    assert "result_id" not in scout

    # Unknown optional fields are omitted cleanly.
    undated_beat = next(e for e in entries if e["kind"] == "beat" and e["target_id"] == "alpha-bound-n3")
    assert "date" not in undated_beat
    assert "model" not in undated_beat
    assert "artifact_sha256" not in undated_beat

    # Schema rules: conditional result_id required for verified/scored, optional for reported/withdrawn;
    # open kind slugs (like Seed42's "solution") and optional github_user_id accepted.
    seed42_sample = {
        "schema_version": 1,
        "project": "seed42",
        "project_name": "Seed42",
        "project_url": "https://seed42.beatarxiv.org/",
        "contributions": [
            {
                "id": "challenges/submissions/open-1.json",
                "result_id": "program/abc123",
                "kind": "solution",
                "status": "verified",
                "attribution": "authenticated",
                "title": "open-1",
                "summary": "Matched all values.",
                "url": "https://seed42.beatarxiv.org/datasets/abc/history.html",
                "handle": "queelius",
                "github_user_id": 1896674,
            }
        ],
    }
    assert credits_feed.validate_credits_feed(seed42_sample, expected_host="seed42.beatarxiv.org") == []

    missing_result_id = json.loads(json.dumps(seed42_sample))
    del missing_result_id["contributions"][0]["result_id"]
    assert credits_feed.validate_credits_feed(missing_result_id)


def test_field_notes_validation_rejects_bad_inputs_and_escapes_html() -> None:
    valid_note = {
        "slug": "tabu-search-notes",
        "title": "What failed in torus tabu search",
        "date": "2026-12-29",
        "handle": "sc0ttbr0wn",
        "display_name": "Scott Brown",
        "declared_authorship": "human+agent",
        "discussion_url": "https://github.com/beatarxiv/beatarxiv/discussions/99",
        "papers": ["demo-bound-n5"],
        "paragraphs": [
            "We tried <b>raw HTML</b> & <script>alert(1)</script> heuristics.",
            "Next step: symmetry-breaking moves.",
        ],
        "links": [
            {"label": "Solver notes", "url": "https://presencis.dev/torus"},
        ],
    }
    doc = {"schema_version": 1, "notes": [valid_note]}
    assert field_notes.validate_field_notes_data(doc, valid_paper_ids={"demo-bound-n5"}) == []

    # Rejects >600 words.
    too_long = json.loads(json.dumps(doc))
    too_long["notes"][0]["paragraphs"] = ["word " * 601]
    assert any("600 words" in err for err in field_notes.validate_field_notes_data(too_long))

    # Rejects unknown paper IDs.
    assert any(
        "unknown benchmark ID" in err
        for err in field_notes.validate_field_notes_data(doc, valid_paper_ids={"other-paper"})
    )

    # Rejects non-GitHub-Discussions URLs and placeholder link hosts.
    bad_urls = json.loads(json.dumps(doc))
    bad_urls["notes"][0]["discussion_url"] = "https://example.org/discussions/1"
    bad_urls["notes"][0]["links"] = [{"label": "Bad", "url": "https://example.com/nope"}]
    errs = field_notes.validate_field_notes_data(bad_urls)
    assert len(errs) >= 2

    # Escapes raw HTML strictly (no Markdown/HTML parsing) and shows untrusted notice.
    pages = field_notes.render_field_notes_site([valid_note], [_sample_paper("demo-bound-n5")])
    assert set(pages.keys()) == {"index.html", "tabu-search-notes/index.html"}
    detail = pages["tabu-search-notes/index.html"]
    assert field_notes.UNTRUSTED_NOTICE in detail
    assert "<script>alert(1)</script>" not in detail
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in detail
    assert "&lt;b&gt;raw HTML&lt;/b&gt;" in detail
    assert "../../problems/demo-bound-n5/" in detail
    assert "../../contributors/sc0ttbr0wn/" in detail
    assert "https://github.com/beatarxiv/beatarxiv/discussions/99" in detail

    # Clean empty state when notes == [].
    empty_pages = field_notes.render_field_notes_site([], [])
    assert set(empty_pages.keys()) == {"index.html"}
    assert "No curated Field Notes published yet" in empty_pages["index.html"]
    assert "Write a Field Note (GitHub Discussions)" in empty_pages["index.html"]


def test_field_notes_excluded_from_agent_surfaces_and_cross_linked(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    (repo / "docs").mkdir(parents=True)
    (repo / "families").mkdir(parents=True)
    (repo / "profiles").mkdir(parents=True)
    pdir = repo / "papers" / "demo-bound-n5"
    (pdir / "data").mkdir(parents=True)
    (pdir / "submissions").mkdir(parents=True)
    (pdir / "verify.py").write_text("print('METRIC 12')\n", encoding="utf-8")
    (pdir / "submissions" / "alice_12.json").write_text("{}\n", encoding="utf-8")
    (pdir / "paper.json").write_text(json.dumps(_sample_paper("demo-bound-n5")), encoding="utf-8")

    (repo / "docs" / "join.txt").write_text("JOIN BODY\n", encoding="utf-8")
    (repo / "docs" / "verify.txt").write_text("VERIFY BODY\n", encoding="utf-8")
    (repo / "docs" / "VALIDATION.md").write_text("VALIDATION BODY\n", encoding="utf-8")
    (repo / "docs" / "research-threads.json").write_text("{}\n", encoding="utf-8")

    canary = "CANARY-UNTRUSTED-FIELD-NOTE-PROSE-991"
    note = {
        "slug": "canary-field-note",
        "title": "Search geometry dead ends",
        "date": "2026-12-29",
        "handle": "alice-dev",
        "display_name": "Alice Researcher",
        "declared_authorship": "human",
        "discussion_url": "https://github.com/beatarxiv/beatarxiv/discussions/42",
        "papers": ["demo-bound-n5"],
        "paragraphs": [f"Tried greedy flips: {canary} failed on symmetry."],
    }
    (repo / "docs" / "field-notes.json").write_text(
        json.dumps({"schema_version": 1, "notes": [note]}),
        encoding="utf-8",
    )

    out = tmp_path / "site"
    assert build_site.build(repo, site_dir=out, update_readme=False) == 0

    # Rendered on /notes/<slug>/ and cross-linked on contributor & problem pages.
    note_page = (out / "notes" / "canary-field-note" / "index.html").read_text(encoding="utf-8")
    assert canary in note_page
    assert field_notes.UNTRUSTED_NOTICE in note_page

    contrib_page = (out / "contributors" / "alice-dev" / "index.html").read_text(encoding="utf-8")
    assert "../../notes/canary-field-note/" in contrib_page
    assert "https://github.com/beatarxiv/beatarxiv/discussions/new?category=general" in contrib_page
    assert "Write a Field Note</a> with your agent or on your own." in contrib_page

    prob_page = (out / "problems" / "demo-bound-n5" / "index.html").read_text(encoding="utf-8")
    assert "../../notes/canary-field-note/" in prob_page
    assert "https://github.com/beatarxiv/beatarxiv/discussions/new?category=general" in prob_page
    assert "Write a Field Note</a> with your agent or on your own." in prob_page

    # Strictly excluded from join.txt, llms.txt, papers.json, and credits.json!
    for agent_file in ("join.txt", "llms.txt", "papers.json", "credits.json"):
        text = (out / agent_file).read_text(encoding="utf-8")
        assert canary not in text
        assert "canary-field-note" not in text


def test_field_notes_tier2_only_rejected_from_pr_guard_and_auto_merge(tmp_path: Path) -> None:
    repo = tmp_path / "gitrepo"
    repo.mkdir()
    git = lambda *args: subprocess.run(
        ["git", *args], cwd=repo, check=True, capture_output=True, text=True
    )
    git("init", "-b", "main")
    git("config", "user.name", "Test")
    git("config", "user.email", "test@example.com")
    (repo / "docs").mkdir()
    (repo / "docs" / "field-notes.json").write_text('{"schema_version": 1, "notes": []}\n')
    git("add", "docs/field-notes.json")
    git("commit", "-m", "base")
    base_sha = git("rev-parse", "HEAD").stdout.strip()

    (repo / "docs" / "field-notes.json").write_text('{"schema_version": 1, "notes": [{"slug": "x"}]}\n')
    git("add", "docs/field-notes.json")
    git("commit", "-m", "outside edit field notes")
    head_sha = git("rev-parse", "HEAD").stdout.strip()

    errors = check_pr_guard.check_protected_paths(
        repo, base_sha, head_sha, is_owner_internal=False, pr_author="outsider"
    )
    assert any("docs/field-notes.json" in err for err in errors)

    # Confirm auto-merge.yml does not allow docs/field-notes.json in Tier 1.
    am_text = (ROOT / ".github" / "workflows" / "auto-merge.yml").read_text(encoding="utf-8")
    assert "field-notes" not in am_text


def test_result_cards_svg_and_png_generation(monkeypatch: pytest.MonkeyPatch) -> None:
    unbeaten = _sample_paper("unbeaten-demo")
    unbeaten["verified_improvements"] = []
    assert result_cards.render_result_card_svg(unbeaten) is None

    beaten = _sample_paper("demo-bound-n5")
    beaten["title"] = 'Tighter bound for <n=5> & "symmetric" graphs'
    svg = result_cards.render_result_card_svg(beaten)
    assert svg is not None
    assert 'width="1200" height="630"' in svg
    assert "#f7f4ec" in svg
    assert "#1b1b18" in svg
    assert "#1e468a" in svg
    assert "@alice-dev" in svg
    assert "Alice Researcher" in svg
    assert "2026-12-20" in svg
    assert "Antigravity + C++20" in svg
    assert "onebetter.beatarxiv.org/problems/demo-bound-n5/" in svg
    assert "&lt;n=5&gt;" in svg
    assert "<n=5>" not in svg

    if shutil.which("rsvg-convert") is not None:
        png = result_cards.render_svg_to_png(svg)
        assert png is not None
        assert png.startswith(result_cards.PNG_SIGNATURE)
        # PNG IHDR chunk starts at byte 16 with big-endian (width, height).
        width, height = struct.unpack(">II", png[16:24])
        assert (width, height) == (1200, 630)

    # Gracefully skips PNG conversion when rsvg-convert is absent.
    monkeypatch.setattr(result_cards.shutil, "which", lambda _name: None)
    assert result_cards.render_svg_to_png(svg) is None


def test_field_notes_featured_separation_multi_project_credits_and_layout() -> None:
    featured_note = {
        "slug": "featured-math-note",
        "title": "Featured subgroup discovery",
        "date": "2026-12-30",
        "handle": "queelius",
        "display_name": "Alexander Richard Towell",
        "declared_authorship": "human+agent",
        "featured": True,
        "discussion_url": "https://github.com/beatarxiv/beatarxiv/discussions/219",
        "papers": ["demo-bound-n5"],
        "paragraphs": ["First paragraph of the featured math story."],
    }
    seed42_personal_note = {
        "slug": "seed42-co2-story",
        "title": "Finding linear interpolation in Mauna Loa CO2",
        "date": "2026-12-29",
        "handle": "seed42-author",
        "display_name": "Seed42 Author",
        "declared_authorship": "human",
        "featured": False,
        "discussion_url": "https://github.com/beatarxiv/beatarxiv/discussions/230",
        "credits": [
            {
                "project": "seed42",
                "id": "programs/mauna-loa-1",
                "title": "Mauna Loa CO2 harmonic model",
                "url": "https://seed42.beatarxiv.org/datasets/co2/history.html#p1",
            }
        ],
        "paragraphs": ["First paragraph of the Seed42 personal story."],
    }

    doc = {"schema_version": 1, "notes": [featured_note, seed42_personal_note]}
    assert field_notes.validate_field_notes_data(
        doc,
        valid_paper_ids={"demo-bound-n5"},
        hub_projects={"onebetter": "onebetter.beatarxiv.org", "seed42": "seed42.beatarxiv.org"},
    ) == []

    # Rejects non-boolean featured.
    bad_featured = json.loads(json.dumps(doc))
    bad_featured["notes"][0]["featured"] = "yes"
    assert any("featured" in err for err in field_notes.validate_field_notes_data(bad_featured))

    # Rejects note with neither papers nor credits.
    empty_refs = json.loads(json.dumps(doc))
    empty_refs["notes"][1].pop("credits")
    empty_refs["notes"][1]["papers"] = []
    assert any("papers or project credit" in err for err in field_notes.validate_field_notes_data(empty_refs))

    # Rejects unknown hub project or mismatched host on credits.
    bad_project = json.loads(json.dumps(doc))
    bad_project["notes"][1]["credits"][0]["project"] = "unknown-proj"
    assert any("configured hub project" in err for err in field_notes.validate_field_notes_data(bad_project))

    for bad_url in (
        "https://evil.example/datasets/co2",
        "https://onebetter.beatarxiv.org/datasets/co2",
        "http://seed42.beatarxiv.org/datasets/co2",
    ):
        bad_host = json.loads(json.dumps(doc))
        bad_host["notes"][1]["credits"][0]["url"] = bad_url
        assert any(
            "seed42.beatarxiv.org" in err
            for err in field_notes.validate_field_notes_data(bad_host)
        ), f"expected host rejection for {bad_url!r}"

    # /notes/ separates Featured at top from Personal Field Notes below, with updated CTA copy.
    pages = field_notes.render_field_notes_site(
        [featured_note, seed42_personal_note],
        [_sample_paper("demo-bound-n5")],
    )
    index_html = pages["index.html"]
    assert 'id="featured-notes"' in index_html
    assert 'id="personal-notes"' in index_html
    assert index_html.index('id="featured-notes"') < index_html.index('id="personal-notes"')
    featured_sec, personal_sec = index_html.split('id="personal-notes"', 1)
    assert "Featured subgroup discovery" in featured_sec
    assert '<span class="featured-badge">Featured</span>' in featured_sec
    assert "Finding linear interpolation in Mauna Loa CO2" not in featured_sec
    assert "Finding linear interpolation in Mauna Loa CO2" in personal_sec
    assert '<span class="featured-badge">Featured</span>' not in personal_sec
    assert "Seed42: Mauna Loa CO2 harmonic model" in personal_sec
    assert "https://github.com/beatarxiv/beatarxiv/discussions/new?category=general" in index_html
    assert "best notes promoted" not in index_html
    assert "Write a Field Note</a> with your agent or on your own." in index_html
    assert "Share a story about your work in up to 600 words." in index_html
    assert "Reviewed posts appear on your profile and in Field Notes." in index_html

    # On /notes/<slug>/, linked contributions render BELOW the article paragraphs.
    detail_html = pages["seed42-co2-story/index.html"]
    assert detail_html.index("First paragraph of the Seed42 personal story.") < detail_html.index(
        "Seed42: Mauna Loa CO2 harmonic model"
    )
    assert '<span class="featured-badge">Featured</span>' not in detail_html
    assert '<span class="featured-badge">Featured</span>' in pages["featured-math-note/index.html"]
    assert pages["featured-math-note/index.html"].index(
        "First paragraph of the featured math story."
    ) < pages["featured-math-note/index.html"].index("../../problems/demo-bound-n5/")
