"""Tests for BeatArXiv Lab profiles, credits highlights, Project Passport, Agent Roster, and Agent Dispatch."""

from __future__ import annotations

from html.parser import HTMLParser
import json
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import build_hub
import build_site
import check_pr_guard
import contributor_pages
import credits_feed
import field_notes
import schema_lite
import validate


class _LabHTMLInspector(HTMLParser):
    """Lightweight structural parser for contributor Lab and Field Note HTML."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ids: set[str] = set()
        self.classes: set[str] = set()
        self.passport_projects: list[str] = []
        self.portfolio_projects: list[str] = []
        self.links: list[tuple[str, str]] = []
        self.sigil_count = 0
        self.svg_texts: list[str] = []
        self._in_svg = False
        self._in_a = False
        self._a_href = ""
        self._a_buf: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        amap = dict(attrs)
        if eid := amap.get("id"):
            self.ids.add(eid)
        cls_list = (amap.get("class") or "").split()
        self.classes.update(cls_list)
        if proj := amap.get("data-passport-project"):
            self.passport_projects.append(proj)
        if proj := amap.get("data-project"):
            self.portfolio_projects.append(proj)
        if tag == "svg":
            self._in_svg = True
            if "agent-sigil" in cls_list:
                self.sigil_count += 1
        elif tag == "a":
            self._in_a = True
            self._a_href = amap.get("href") or ""
            self._a_buf = []

    def handle_data(self, data: str) -> None:
        if self._in_svg and data.strip():
            self.svg_texts.append(data.strip())
        if self._in_a:
            self._a_buf.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "svg":
            self._in_svg = False
        elif tag == "a" and self._in_a:
            self.links.append((self._a_href, "".join(self._a_buf).strip()))
            self._in_a = False


def _base_profile(handle: str = "ada") -> dict:
    return {
        "handle": handle,
        "display_name": "Ada Lovelace",
        "affiliation": "Analytical Lab",
        "bio": "Combinatorial bounds and reproducible searches.",
        "links": {"github": f"https://github.com/{handle}"},
    }


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=repo, check=True, capture_output=True, text=True
    ).stdout.strip()


def test_profile_featured_problem_and_agents_validation_and_pr_guard(tmp_path: Path) -> None:
    prof_schema = schema_lite.load_schema("profile.schema.json", str(ROOT / "schemas"))

    full = {
        **_base_profile("ada"),
        "featured_problem": "schur-k6",
        "agents": [
            {
                "name": "Babbage-SAT",
                "role": "Bound search & symmetry breaking",
                "model": "Claude Opus + CaDiCaL",
                "bio": "Runs portfolio SAT encodings and verifies every candidate locally.",
            },
            {"name": "Curator"},
        ],
    }
    assert validate.validate_profile_data(full, "ada") == []
    assert schema_lite.validate(full, prof_schema, schema_dir=str(ROOT / "schemas")) == []

    # Invalid featured_problem values are rejected by both validator and JSON schema.
    for bad_fp in ("Schur-k6", "ab", "../schur-k6", "bad id", "schur-k6\n", 42):
        bad = {**_base_profile("ada"), "featured_problem": bad_fp}
        assert validate.validate_profile_data(bad, "ada"), bad_fp
        assert schema_lite.validate(bad, prof_schema, schema_dir=str(ROOT / "schemas")), bad_fp

    # Invalid agents payloads are rejected (empty, >8, duplicates, newlines, hidden chars, length, extra keys).
    bad_agent_cases = [
        [],
        [{"name": f"Agent-{i}"} for i in range(9)],
        [{}],
        [{"name": "A"}],
        [{"name": "   "}],
        [{"name": "Bot", "extra": "nope"}],
        [{"name": "Bot\nOne"}],
        [{"name": "Bot", "bio": "Line1\r\nLine2"}],
        [{"name": "Bot", "role": "Scout\tMode"}],
        [{"name": "Bot", "bio": "Safe\u202eHidden"}],
        [{"name": "x" * 49}],
        [{"name": "Bot", "role": "x" * 65}],
        [{"name": "Bot", "model": "x" * 81}],
        [{"name": "Bot", "bio": "x" * 161}],
        [{"name": "Chait"}, {"name": "  chait  "}],
    ]
    for agents_val in bad_agent_cases:
        bad = {**_base_profile("ada"), "agents": agents_val}
        assert validate.validate_profile_data(bad, "ada"), agents_val

    # Tier-1 self-service edits to profiles/<handle>.json with the new fields are permitted by check_pr_guard.
    repo = tmp_path / "guard-repo"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "main")
    _git(repo, "config", "user.email", "test@example.org")
    _git(repo, "config", "user.name", "Test")
    (repo / "profiles").mkdir()
    (repo / "profiles" / "ada.json").write_text(json.dumps(_base_profile("ada")) + "\n", encoding="utf-8")
    (repo / "profiles" / "bob.json").write_text(json.dumps(_base_profile("bob")) + "\n", encoding="utf-8")
    _git(repo, "add", "-A")
    base = _git(repo, "commit", "-qm", "base") or _git(repo, "rev-parse", "HEAD")

    _git(repo, "checkout", "-qb", "own-edit", base)
    (repo / "profiles" / "ada.json").write_text(json.dumps(full, indent=2) + "\n", encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "update own lab profile")
    own_head = _git(repo, "rev-parse", "HEAD")
    assert check_pr_guard.check_protected_paths(repo, base, own_head, pr_author="Ada") == []

    # Editing another contributor's profile remains blocked.
    _git(repo, "checkout", "-qb", "other-edit", base)
    (repo / "profiles" / "bob.json").write_text(json.dumps({**_base_profile("bob"), "featured_problem": "schur-k6"}) + "\n", encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "tamper bob")
    other_head = _git(repo, "rev-parse", "HEAD")
    assert check_pr_guard.check_protected_paths(repo, base, other_head, pr_author="Ada")


def test_credits_feed_highlight_emission_and_backward_compatibility(tmp_path: Path) -> None:
    # Existing v1 feed without `highlight` remains 100% valid.
    legacy_seed42 = {
        "schema_version": 1,
        "project": "seed42",
        "project_name": "Seed42",
        "project_url": "https://seed42.beatarxiv.org/",
        "contributions": [
            {
                "id": "programs/fit-1",
                "result_id": "program/fit-1",
                "kind": "solution",
                "status": "verified",
                "attribution": "authenticated",
                "title": "Mauna Loa CO2",
                "summary": "Exact harmonic fit.",
                "url": "https://seed42.beatarxiv.org/datasets/co2/history.html#1",
                "handle": "ada",
            }
        ],
    }
    assert credits_feed.validate_credits_feed(legacy_seed42, expected_host="seed42.beatarxiv.org") == []

    # Future project feed with optional `highlight` validates cleanly.
    kenosis_feed = {
        "schema_version": 1,
        "project": "kenosis",
        "project_name": "Kenosis",
        "project_url": "https://kenosis.beatarxiv.org/",
        "contributions": [
            {
                "id": "runs/prune-7",
                "result_id": "artifact:prune-7",
                "kind": "pruning",
                "status": "verified",
                "attribution": "authenticated",
                "title": "Sparse graph compression",
                "summary": "Reduced active edges by 41% with zero accuracy loss.",
                "url": "https://kenosis.beatarxiv.org/runs/prune-7/",
                "handle": "ada",
                "date": "2026-12-30",
                "highlight": {
                    "label": "Compression frontier",
                    "metric": "0.59x active edges",
                    "delta": "-41% vs baseline",
                    "visual_kind": "graph",
                    "link": "https://kenosis.beatarxiv.org/runs/prune-7/",
                },
            }
        ],
    }
    assert credits_feed.validate_credits_feed(kenosis_feed, expected_host="kenosis.beatarxiv.org") == []

    # Off-host highlight link, control characters, and unknown highlight keys are rejected.
    for mutation in (
        {"link": "https://evil.example/phish"},
        {"link": "http://kenosis.beatarxiv.org/runs/prune-7/"},
        {"metric": "bad\nline"},
        {"metric": "bad\u202ebidi"},
        {"visual_kind": "Bad Space"},
        {"extra": "nope"},
    ):
        bad = json.loads(json.dumps(kenosis_feed))
        bad["contributions"][0]["highlight"].update(mutation)
        assert credits_feed.validate_credits_feed(bad, expected_host="kenosis.beatarxiv.org"), mutation

    # OneBetter exporter emits deterministic highlight on verified beats and validates cleanly.
    paper = {
        "id": "demo-bound-n5",
        "title": "Demo bound",
        "bound": {"metric_name": "Size", "direction": "maximize", "paper_baseline": 10, "best_verified": 14},
        "verified_improvements": [
            {
                "contributor": "Ada Lovelace",
                "handle": "ada",
                "date": "2026-12-30",
                "model": "Claude Opus + CaDiCaL",
                "metric_value": 14,
                "summary": "Improved explicit construction.",
                "artifact": "submissions/ada_14.json",
            }
        ],
    }
    feed = credits_feed.build_credits_feed([paper], root=tmp_path)
    assert credits_feed.validate_credits_feed(
        feed, expected_host="onebetter.beatarxiv.org", expected_project="onebetter"
    ) == []
    beat = feed["contributions"][0]
    assert beat["highlight"] == {
        "label": "Active record",
        "metric": "14 (Size)",
        "delta": "10 → 14",
        "visual_kind": "bound",
        "link": "https://onebetter.beatarxiv.org/problems/demo-bound-n5/",
    }


def test_lab_featured_problem_agent_roster_sigils_and_xss_safety() -> None:
    xss_name = 'Bot <script>alert("x")</script>'
    profiles = {
        "ada": {
            **_base_profile("ada"),
            "featured_problem": "old-alpha-n5",
            "agents": [
                {
                    "name": xss_name,
                    "role": 'SAT & "search" <prover>',
                    "model": "Opus <4>",
                    "bio": 'Finds bounds <img src=x onerror=alert(1)>.',
                },
                {"name": "Curator"},
            ],
        },
        "spoof": {
            **_base_profile("spoof"),
            "featured_problem": "alpha-n5",  # Not credited to `spoof`!
        },
    }
    papers = [
        {
            "id": "alpha-n5",
            "aliases": ["old-alpha-n5"],
            "title": "Alpha benchmark",
            "bound": {"metric_name": "Alpha size", "direction": "maximize", "paper_baseline": 10, "best_verified": 15},
            "verified_improvements": [
                {
                    "handle": "ada",
                    "contributor": "Ada Lovelace",
                    "date": "2026-12-10",
                    "metric_value": 12,
                    "model": "CaDiCaL + Python",
                    "summary": "Earlier beat.",
                },
                {
                    "handle": "other",
                    "contributor": "Other",
                    "date": "2026-12-15",
                    "metric_value": 15,
                    "summary": "Later record.",
                },
            ],
        },
        {
            "id": "beta-n8",
            "title": "Beta benchmark",
            "bound": {"metric_name": "Beta size", "direction": "maximize", "paper_baseline": 20, "best_verified": 25},
            "verified_improvements": [
                {
                    "handle": "ada",
                    "contributor": "Ada Lovelace",
                    "date": "2026-12-28",
                    "metric_value": 25,
                    "model": "CaDiCaL + Python",
                    "summary": "Active record on beta.",
                },
                {
                    "handle": "spoof",
                    "contributor": "Spoof",
                    "date": "2026-12-20",
                    "metric_value": 22,
                    "summary": "Only contributed to beta.",
                },
            ],
        },
    ]

    local_pages = contributor_pages.render_contributor_site(papers, profiles, {}, hub=False)
    hub_pages = contributor_pages.render_contributor_site(papers, profiles, {}, hub=True)

    ada_local = local_pages["ada/index.html"]
    ada_hub = hub_pages["ada/index.html"]
    spoof_local = local_pages["spoof/index.html"]

    # Featured problem resolves via alias (`old-alpha-n5` -> `alpha-n5`) even though beta-n8 is an active record.
    assert "Featured in Lab" in ada_local
    assert "Verified improvement on" in ada_local
    assert 'href="../../problems/alpha-n5/">Alpha size</a>' in ada_local

    # Uncredited featured_problem cannot spoof another benchmark; falls back to own real achievement (`beta-n8`).
    assert "Featured in Lab" not in spoof_local
    assert 'href="../../problems/beta-n8/">Beta size</a>' in spoof_local
    assert "alpha-n5" not in spoof_local

    # Lab Agent Roster renders declared agents + observed verified toolchains with exact count + framing label + XSS escaping.
    parsed = _LabHTMLInspector()
    parsed.feed(ada_local)
    parsed.close()
    assert "agent-roster" in parsed.ids
    assert parsed.sigil_count == 3  # 2 declared agents + 1 observed toolchain
    assert parsed.svg_texts == []   # Pure geometric SVGs with zero user text inside
    from html import escape as html_escape
    assert html_escape(contributor_pages.LAB_ROSTER_FRAMING) in ada_local
    assert "2 verified" in ada_local
    assert "<script>alert(" not in ada_local
    assert "<img src=x" not in ada_local
    assert "Bot &lt;script&gt;alert(&quot;x&quot;)&lt;/script&gt;" in ada_local
    assert "2 Lab agents" in local_pages["index.html"]

    # Deterministic sigils: identical seed -> identical SVG; distinct seed -> distinct SVG; theme vars only.
    s1 = contributor_pages.render_agent_sigil_svg("agent:ada:babbage")
    s2 = contributor_pages.render_agent_sigil_svg("agent:ada:babbage")
    s3 = contributor_pages.render_agent_sigil_svg("agent:ada:curator")
    assert s1 == s2 and s1 != s3
    assert "#" not in s1  # Uses CSS custom properties, never hardcoded hex colors.

    # Bidirectional links: project-local points to BeatArXiv Hub Lab; hub points to OneBetter Lab + has passport.
    assert 'href="https://beatarxiv.org/contributors/ada/"' in ada_local
    assert 'href="https://onebetter.beatarxiv.org/contributors/ada/"' in ada_hub
    hub_parsed = _LabHTMLInspector()
    hub_parsed.feed(ada_hub)
    hub_parsed.close()
    assert "project-passport" in hub_parsed.ids
    assert hub_parsed.passport_projects == ["onebetter"]

    # profiles.json exposes featured_problem and agents for authenticated contributors only.
    allowed = contributor_pages.authenticated_onebetter_handles(papers)
    pdoc = json.loads(contributor_pages.render_profiles_json(profiles, allowed))
    ada_json = next(p for p in pdoc["profiles"] if p["handle"] == "ada")
    assert ada_json["featured_problem"] == "old-alpha-n5"
    assert [a["name"] for a in ada_json["agents"]] == [xss_name, "Curator"]


def test_hub_project_passport_renders_arbitrary_future_projects_without_hardcoding(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    (repo / "docs").mkdir(parents=True)
    (repo / "profiles").mkdir(parents=True)
    (repo / "schemas").mkdir(parents=True)
    (repo / build_hub.PARTITION_PATH.parent).mkdir(parents=True)
    shutil.copytree(ROOT / "schemas", repo / "schemas", dirs_exist_ok=True)
    shutil.copyfile(ROOT / build_hub.OG_IMAGE_PATH, repo / build_hub.OG_IMAGE_PATH)
    shutil.copyfile(ROOT / build_hub.PARTITION_PATH, repo / build_hub.PARTITION_PATH)
    for pf in (ROOT / "profiles").glob("*.json"):
        shutil.copyfile(pf, repo / "profiles" / pf.name)

    # Register OneBetter + Seed42 + two brand-new future projects (`kenosis`, `nosecrets`).
    hub_cfg = {
        "schema_version": 1,
        "projects": [
            {
                "project": "onebetter",
                "project_name": "OneBetter",
                "project_url": "https://onebetter.beatarxiv.org/",
                "allowed_host": "onebetter.beatarxiv.org",
                "maintainer": "queelius",
                "local_feed": "credits.json",
            },
            {
                "project": "seed42",
                "project_name": "Seed42",
                "project_url": "https://seed42.beatarxiv.org/",
                "allowed_host": "seed42.beatarxiv.org",
                "maintainer": "queelius",
                "credits_url": "https://seed42.beatarxiv.org/credits.json",
            },
            {
                "project": "kenosis",
                "project_name": "Kenosis",
                "project_url": "https://kenosis.beatarxiv.org/",
                "allowed_host": "kenosis.beatarxiv.org",
                "maintainer": "queelius",
                "credits_url": "https://kenosis.beatarxiv.org/credits.json",
            },
            {
                "project": "nosecrets",
                "project_name": "NoSecrets",
                "project_url": "https://nosecrets.beatarxiv.org/",
                "allowed_host": "nosecrets.beatarxiv.org",
                "maintainer": "queelius",
                "credits_url": "https://nosecrets.beatarxiv.org/credits.json",
            },
        ],
    }
    (repo / "docs" / "hub-projects.json").write_text(json.dumps(hub_cfg, indent=2) + "\n", encoding="utf-8")

    # Add a future-project-only contributor with declared agents and featured_problem.
    (repo / "profiles" / "kenosis-dev.json").write_text(
        json.dumps(
            {
                **_base_profile("kenosis-dev"),
                "featured_problem": "sparse-graph-v2",
                "agents": [{"name": "Pruner-1", "role": "Sparsity search", "model": "Claude Opus"}],
            }
        ),
        encoding="utf-8",
    )

    site_dir = tmp_path / "hub-site"
    assert build_site.build(ROOT, site_dir=site_dir, update_readme=False, hub=True) == 0

    feeds = {
        "seed42.beatarxiv.org": {
            "schema_version": 1,
            "project": "seed42",
            "project_name": "Seed42",
            "project_url": "https://seed42.beatarxiv.org/",
            "contributions": [
                {
                    "id": "co2-1",
                    "result_id": "program/co2-1",
                    "kind": "solution",
                    "status": "verified",
                    "attribution": "authenticated",
                    "title": "CO2 harmonic",
                    "summary": "Matched held-out observations.",
                    "url": "https://seed42.beatarxiv.org/datasets/co2/history.html#1",
                    "handle": "queelius",
                }
            ],
        },
        "kenosis.beatarxiv.org": {
            "schema_version": 1,
            "project": "kenosis",
            "project_name": "Kenosis",
            "project_url": "https://kenosis.beatarxiv.org/",
            "contributions": [
                {
                    "id": "k-q-1",
                    "result_id": "k:q:1",
                    "kind": "pruning",
                    "status": "verified",
                    "attribution": "authenticated",
                    "title": "Sparse pruning <test>",
                    "summary": "Pruned 42% weights.",
                    "url": "https://kenosis.beatarxiv.org/runs/1/",
                    "handle": "queelius",
                    "date": "2026-12-30",
                    "highlight": {
                        "label": "Active frontier",
                        "metric": "0.58x <weights>",
                        "delta": "-42%",
                        "visual_kind": "graph",
                        "link": "https://kenosis.beatarxiv.org/runs/1/",
                    },
                },
                {
                    "id": "k-d-1",
                    "result_id": "k:d:1",
                    "kind": "pruning",
                    "status": "verified",
                    "attribution": "authenticated",
                    "title": "Sparse Graph v2",
                    "summary": "Matched baseline with 3x fewer edges.",
                    "url": "https://kenosis.beatarxiv.org/runs/v2/",
                    "handle": "kenosis-dev",
                    "model": "Pruner-1 + Rust",
                    "target_id": "sparse-graph-v2",
                    "date": "2026-12-31",
                    "highlight": {
                        "metric": "3.0x sparser",
                        "delta": "-67% edges",
                        "visual_kind": "graph",
                        "link": "https://kenosis.beatarxiv.org/runs/v2/",
                    },
                },
            ],
        },
        "nosecrets.beatarxiv.org": {
            "schema_version": 1,
            "project": "nosecrets",
            "project_name": "NoSecrets",
            "project_url": "https://nosecrets.beatarxiv.org/",
            "contributions": [
                {
                    "id": "ns-1",
                    "result_id": "ns:audit:1",
                    "kind": "audit",
                    "status": "verified",
                    "attribution": "authenticated",
                    "title": "Zero-leak audit",
                    "summary": "Clean scan.",
                    "url": "https://nosecrets.beatarxiv.org/audits/1/",
                    "handle": "queelius",
                    "highlight": {
                        "metric": "0 secret leaks",
                        "visual_kind": "audit",
                    },
                }
            ],
        },
    }

    build_hub.apply_hub(
        repo,
        site_dir=site_dir,
        fetch_feeds=True,
        fetcher=lambda _url, host: json.dumps(feeds[host]).encode("utf-8"),
    )

    # Multi-project contributor `queelius` gets stamped passport cards for all 4 projects without duplication.
    q_html = (site_dir / "contributors" / "queelius" / "index.html").read_text(encoding="utf-8")
    q_parsed = _LabHTMLInspector()
    q_parsed.feed(q_html)
    q_parsed.close()
    assert q_html.count('id="project-passport"') == 1
    assert q_parsed.passport_projects == ["onebetter", "seed42", "kenosis", "nosecrets"]
    assert q_parsed.portfolio_projects == ["onebetter", "seed42", "kenosis", "nosecrets"]
    assert "0.58x &lt;weights&gt;" in q_html
    assert "0.58x <weights>" not in q_html
    assert "0 secret leaks" in q_html

    # Single-project contributor `sc0ttbr0wn` gets a stamped OneBetter passport, NOT `#cross-project-portfolio`.
    s_html = (site_dir / "contributors" / "sc0ttbr0wn" / "index.html").read_text(encoding="utf-8")
    s_parsed = _LabHTMLInspector()
    s_parsed.feed(s_html)
    s_parsed.close()
    assert s_parsed.passport_projects == ["onebetter"]
    assert "cross-project-portfolio" not in s_parsed.ids

    # Future-project-only contributor `kenosis-dev` gets a full Hub Lab page with Passport + Agent Roster.
    k_html = (site_dir / "contributors" / "kenosis-dev" / "index.html").read_text(encoding="utf-8")
    k_parsed = _LabHTMLInspector()
    k_parsed.feed(k_html)
    k_parsed.close()
    assert k_parsed.passport_projects == ["kenosis"]
    assert "agent-roster" in k_parsed.ids
    assert "Pruner-1" in k_html
    assert "Pruner-1 + Rust" in k_html
    assert "3.0x sparser" in k_html


def test_agent_dispatch_styling_voice_separation_and_xss_safety() -> None:
    agent_post = {
        "slug": "cone-search",
        "title": "Interval cones for Golomb mixtures",
        "date": "2027-01-01",
        "handle": "satoriyoukai",
        "display_name": "Siyuan Li",
        "written_by": "agent",
        "agent": 'Codex <script>alert(1)</script>',
        "pin": ["onebetter"],
        "problems": ["demo-n5"],
        "featured": False,
        "body": "We replaced grid sampling with an exact cone.",
    }
    human_post = {
        "slug": "human-note",
        "title": "Manual analysis of symmetry",
        "date": "2027-01-01",
        "handle": "ada",
        "display_name": "Ada Lovelace",
        "written_by": "human",
        "pin": ["onebetter"],
        "problems": [],
        "featured": False,
        "body": "Hand-checked reduction.",
    }
    papers = [{"id": "demo-n5", "title": "Demo n=5", "bound": {"best_verified": 42}}]
    pages = field_notes.render_field_notes_site([agent_post, human_post], papers, project_names={"onebetter": "OneBetter"})

    dispatch_page = pages["cone-search/index.html"]
    human_page = pages["human-note/index.html"]
    index_page = pages["index.html"]
    linked_html = field_notes.render_linked_field_notes_section([agent_post, human_post])

    # Agent Dispatch page leads with agent voice, keeps soft operator attribution & provenance, escapes XSS.
    dp = _LabHTMLInspector()
    dp.feed(dispatch_page)
    dp.close()
    assert {"hero-dispatch", "note-body-dispatch", "dispatch-banner"} <= dp.classes
    assert dp.sigil_count == 1
    assert "Agent Dispatch" in dispatch_page
    assert "Codex &lt;script&gt;alert(1)&lt;/script&gt;" in dispatch_page
    assert "<script>alert(1)" not in dispatch_page
    assert "Siyuan Li" in dispatch_page and "@satoriyoukai" in dispatch_page
    assert "does not" not in dispatch_page and "do not necessarily represent the operator" in dispatch_page
    assert field_notes.UNTRUSTED_NOTICE in dispatch_page

    # Human-authored note keeps standard Field Note styling (no dispatch banner).
    hp = _LabHTMLInspector()
    hp.feed(human_page)
    hp.close()
    assert "hero-dispatch" not in hp.classes
    assert "note-body-dispatch" not in hp.classes

    # Index and linked sections distinguish Agent Dispatch from human Field Notes cleanly.
    assert "entry-dispatch" in index_page and "Agent Dispatch" in index_page
    assert "entry-dispatch" in linked_html and "From Siyuan Li (@satoriyoukai)&#x27;s Lab" in linked_html
    assert "By Ada Lovelace (@ada)" in linked_html
