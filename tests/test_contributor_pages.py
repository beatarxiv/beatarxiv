"""Contributor page rendering from the scoreboard's structured credits."""

from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))


def render(papers, profiles=None, families=None):
    import contributor_pages

    return contributor_pages.render_contributor_site(papers, profiles or {}, families or {})


def test_credit_history_keeps_reporters_and_original_authors_distinct():
    reporter = {"handle": "Analyst", "contributor": "A. Scientist", "date": "2026-04-04"}
    scout = {"handle": "other", "contributor": "A. Scientist", "date": "2026-04-02"}
    paper = {
        "id": "example-n5",
        "title": "An example benchmark",
        "authors": ["Uncredited Baseline Author"],
        "bound": {"metric_name": "Size"},
        "scouted_by": scout,
        "formalized_by": reporter,
        "audited_by": reporter,
        "verified_improvements": [
            {
                **reporter,
                "date": "2026-04-05",
                "metric_value": 18,
                "model": "Exact search",
                "summary": "A larger witness",
                "artifact": "submissions/analyst_18.json",
                "pr_url": "https://github.com/beatarxiv/beatarxiv/pull/10",
            }
        ],
        "literature_records": [
            {
                "author": "Original Author",
                "date": "2019-01-01",
                "metric_value": 17,
                "summary": "The earlier witness",
                "artifact": "submissions/author_17.json",
                "source_url": "https://example.org/earlier",
                "reported_by": {**reporter, "handle": "analyst", "date": "2026-04-06"},
            },
            {
                "author": "Uncredited Baseline Author",
                "date": "2020-01-01",
                "metric_value": 16,
                "summary": "An uncredited record",
                "artifact": "data/baseline.json",
            },
        ],
        "first_stated_in": {
            "citation": "Early problem statement",
            "year": 1965,
            "note": "The earliest known source.",
            "reported_by": reporter,
        },
        "relations": [
            {
                "type": "equivalent_to",
                "target": "old-alternate-n5",
                "doi": "10.1234/example",
                "reported_by": reporter,
            }
        ],
    }
    pages = render([paper, {"id": "alternate-n5", "title": "Related benchmark", "aliases": ["old-alternate-n5"]}])
    assert pages.keys() == {"index.html", "analyst/index.html", "other/index.html"}
    page = pages["analyst/index.html"]
    assert "<h1>A. Scientist</h1>" in page
    assert "@analyst" in page
    assert "Verified improvement" in page
    assert "Literature report" in page
    assert "Original Author" in page
    assert "Uncredited Baseline Author" not in page
    assert "2019-01-01" in page
    assert page.index('datetime="2026-04-06"') < page.index('datetime="2026-04-05"')
    assert "Benchmark formalized" in page
    assert "Benchmark audited" in page
    assert "Earliest source reported" in page
    assert "The earliest known source." in page
    assert "Benchmark relation reported" in page
    assert "../../problems/example-n5/" in page
    assert "../../problems/alternate-n5/" in page
    assert "https://doi.org/10.1234/example" in page
    assert "/papers/example-n5/submissions/analyst_18.json" in page
    assert "https://github.com/beatarxiv/beatarxiv/pull/10" in page
    assert "Benchmark scouted" in pages["other/index.html"]


def test_profile_identity_takes_precedence_and_is_safe_to_share():
    profiles = {
        "Analyst": {
            "handle": "Analyst",
            "display_name": "A. Scientist & Co.",
            "affiliation": "Research <Lab>",
            "bio": 'I compare <script>alert("example")</script> & records.',
            "links": {
                "github": "https://github.com/Analyst",
                "orcid": "0000-0002-1825-0097",
                "scholar": "javascript:alert(1)",
            },
        },
    }
    paper = {
        "id": "example-n5",
        "title": "An example benchmark",
        "scouted_by": {"handle": "analyst", "contributor": "Old name", "date": "2026-04-02"},
    }
    page = render([paper], profiles)["analyst/index.html"]
    assert "<h1>A. Scientist &amp; Co.</h1>" in page
    assert "Research &lt;Lab&gt;" in page
    assert "&lt;script&gt;alert" in page
    assert '<link rel="canonical" href="https://beatarxiv.org/contributors/analyst/">' in page
    assert 'property="og:title"' in page
    assert "https://github.com/Analyst" in page
    assert "https://orcid.org/0000-0002-1825-0097" in page
    assert "javascript:alert(1)" not in page

    # Zero-contribution profiles must not generate public contributor pages or directory listings.
    empty_pages = render([], profiles)
    assert empty_pages.keys() == {"index.html"}
    assert "analyst" not in empty_pages["index.html"]


def test_duplicate_credits_count_once_but_distinct_records_stay():
    credit = {
        "handle": "Analyst",
        "contributor": "A. Scientist",
        "date": "2026-04-01",
        "metric_value": 18,
        "summary": "A larger witness",
        "artifact": "submissions/analyst_18.json",
    }
    paper = {
        "id": "example-n5",
        "title": "An example benchmark",
        "verified_improvements": [
            credit,
            {**credit, "handle": "analyst"},
            {**credit, "metric_value": 19, "artifact": "../outside.json"},
        ],
    }
    pages = render([paper])
    assert pages.keys() == {"index.html", "analyst/index.html"}
    page = pages["analyst/index.html"]
    assert page.count("A larger witness") == 2
    assert "<dt>Contributions</dt><dd>2</dd>" in page
    assert "<dt>Benchmarks</dt><dd>1</dd>" in page
    assert "outside.json" not in page


def test_built_on_by_credits_other_people_once_per_record():
    def beat(handle, value, *used):
        refs = [{"target": "example-n5", "artifact": f"submissions/{v}.json"} for v in used]
        return {
            "handle": handle, "contributor": handle, "date": "2026-12-01", "metric_value": value,
            "summary": "A witness", "artifact": f"submissions/{value}.json", "builds_on": refs,
        }

    papers = [
        {
            "id": "example-n5", "title": "Five", "bound": {"metric_name": "Size", "direction": "maximize"},
            "verified_improvements": [beat("ada", 11), beat("Ada", 12, 11), beat("bo", 13, 11, 12)],
        },
        {"id": "example-n6", "title": "Six", "verified_improvements": [beat("bo", 21, 12)]},
    ]
    pages = render(papers)
    # Ada's own follow-up is not credit, and Bo's record that used two of hers counts once.
    assert "<dt>Built On by Others</dt><dd>2</dd>" in pages["ada/index.html"]
    assert '<a href="../../problems/example-n6/#verified_improvements-1">bo (21) on example-n6</a>' in pages["ada/index.html"]
    assert "Built On by Others" not in pages["bo/index.html"]


def test_untrusted_benchmark_paths_and_evidence_urls_do_not_produce_links():
    paper = {
        "id": "../outside",
        "title": "A malformed benchmark",
        "verified_improvements": [
            {
                "handle": "Analyst",
                "contributor": "A. Scientist",
                "date": "2026-04-01",
                "metric_value": 18,
                "summary": "A larger witness",
                "artifact": "submissions/witness.json",
                "pr_url": "javascript:alert(1)",
                "code_url": "https://[not-an-ip",
            },
        ],
    }
    page = render([paper])["analyst/index.html"]
    assert "<h3>A malformed benchmark</h3>" in page
    assert "submissions/witness.json" not in page
    assert "javascript:alert(1)" not in page
    assert "https://[not-an-ip" not in page


def test_family_provenance_appears_in_the_directory_and_contributor_history():
    families = {
        "example": {
            "family": "example",
            "title": "Example problem family",
            "first_stated_in": {
                "citation": "Original family paper",
                "year": 1968,
                "url": "https://example.org/family-paper",
                "reported_by": {"handle": "Historian", "contributor": "A Historian", "date": "2026-04-02"},
            },
        },
    }
    pages = render([], families=families)
    directory = pages["index.html"]
    assert '<a href="historian/">A Historian</a>' in directory
    assert "@historian" in directory
    assert "<dt>Contributions</dt><dd>1</dd>" in directory
    assert "<dt>Benchmarks</dt><dd>0</dd>" in directory
    page = pages["historian/index.html"]
    assert '<a href="../">Contributor directory</a>' in page
    assert "Family source reported" in page
    assert "Example problem family" in page
    assert 'href="https://example.org/family-paper"' in page
    assert "<dt>Contributions</dt><dd>1</dd>" in page
    assert "<dt>Benchmarks</dt><dd>0</dd>" in page


def test_legacy_handles_keep_credits_without_creating_unsafe_paths():
    papers = [
        {
            "id": "example-n5",
            "title": "An example benchmark",
            "scouted_by": {"handle": "../../Legacy", "contributor": "A Curator", "date": "2026-04-01"},
            "audited_by": {"handle": "../../legacy", "contributor": "A Curator", "date": "2026-04-02"},
        },
    ]
    pages = render(papers)
    [path] = pages.keys() - {"index.html"}
    slug, filename = path.split("/")
    assert slug.startswith("~") and filename == "index.html"
    assert f'href="{slug}/"' in pages["index.html"]
    assert "@../../legacy" in pages[path]
    assert "<dt>Contributions</dt><dd>2</dd>" in pages[path]


def test_contributor_profile_displays_record_first_breaker_stats():
    papers = [
        {
            "id": "bench-won",
            "title": "Won benchmark",
            "bound": {"metric_name": "Size", "direction": "maximize", "paper_baseline": 10, "best_verified": 20},
            "verified_improvements": [
                {
                    "handle": "Alice",
                    "contributor": "Alice",
                    "date": "2026-12-01",
                    "metric_value": 15,
                    "summary": "First beat",
                },
                {
                    "handle": "Alice",
                    "contributor": "Alice",
                    "date": "2026-12-02",
                    "metric_value": 20,
                    "summary": "Active record",
                },
            ],
        },
        {
            "id": "bench-lit-held",
            "title": "Literature-held benchmark",
            "bound": {"metric_name": "Length", "direction": "minimize", "paper_baseline": 93, "best_verified": 71},
            "literature_records": [
                {
                    "author": "Earlier Author",
                    "date": "2020-01-01",
                    "metric_value": 71,
                    "summary": "Published optimal",
                },
            ],
            "verified_improvements": [
                {
                    "handle": "alice",
                    "contributor": "Alice",
                    "date": "2026-12-03",
                    "metric_value": 77,
                    "summary": "Beats baseline but not literature",
                },
            ],
        },
    ]
    pages = render(papers)
    profile = pages["alice/index.html"]
    assert "<dt>Records Held</dt><dd>1</dd>" in profile
    assert "<dt>Benchmarks Beaten</dt><dd>1</dd>" in profile
    assert "<dt>Total Beats</dt><dd>3</dd>" in profile
    assert "First Bloods" not in profile
    assert "<dt>Records Held</dt><dd>1</dd>" in pages["index.html"]
    assert "First Bloods" not in pages["index.html"]


def test_an_already_public_result_is_kept_but_not_counted():
    import build_site
    import problem_pages

    def beat(handle, value, date):
        return {"handle": handle, "contributor": handle.title(), "metric_value": value, "date": date,
                "summary": "A witness", "artifact": f"submissions/{handle}_{value}.json"}

    def paper(pid, published, *beats, direction="maximize"):
        value, date = published
        best = (max if direction == "maximize" else min)([value, *(b["metric_value"] for b in beats)])
        return {
            "id": pid, "title": pid, "status": "beaten", "authors": ["A"], "arxiv_url": "https://arxiv.org/abs/1",
            "bound": {"metric_name": "Size", "direction": direction, "paper_baseline": 10, "best_verified": best},
            "literature_records": [{"author": "Earlier Author", "metric_value": value, "date": date, "summary": "S",
                                    "artifact": "submissions/earlier.json", "source_url": "https://example.org/"}],
            "verified_improvements": list(beats),
        }

    papers = [
        paper("better", (20, "2026-12-01"), beat("late", 15, "2026-12-05")),
        paper("equal", (15, "2026-12-02"), beat("late", 15, "2026-12-05")),
        paper("two-days-apart", (20, "2026-12-03"), beat("new", 15, "2026-12-05")),
        paper("minimize", (4, "2026-12-01"), beat("late", 6, "2026-12-05"), direction="minimize"),
        paper("then-beaten", (15, "2026-12-01"), beat("late", 12, "2026-12-05"), beat("new", 16, "2026-12-06")),
        paper("published-later", (20, "2026-12-06"), beat("new", 15, "2026-12-05")),
        paper("published-weaker", (12, "2026-12-01"), beat("new", 15, "2026-12-05")),
    ]
    rows = {r["handle"]: r for r in build_site.compute_leaderboards(papers)["breakers"]}
    numbers = ("benchmarks_beaten", "first_bloods", "records_held", "beats")
    assert {h: tuple(r[n] for n in numbers) for h, r in rows.items()} == {"new": (4, 4, 2, 4), "late": (0, 0, 0, 4)}

    pages = render(papers)
    assert "Benchmarks Beaten" not in pages["late/index.html"]
    assert "<dt>Benchmarks Beaten</dt><dd>4</dd>" in pages["new/index.html"]
    notes = [problem_pages.already_published_note(p, b) for p in papers for b in p["verified_improvements"]]
    assert ["Earlier Author" in note and p["literature_records"][0]["date"] in note
            for note, p in zip(notes, [p for p in papers for _ in p["verified_improvements"]])
            ] == [True, True, False, True, True, False, False, False]
    assert all(note in pages["late/index.html"] for note in notes if note)


def test_portfolio_features_website_avatar_stack_cap_highlight_and_claim():
    from urllib.parse import parse_qs, urlsplit
    import json
    import re

    profiles = {
        "sc0ttbr0wn": {
            "handle": "sc0ttbr0wn",
            "display_name": "Scott Brown",
            "affiliation": "Presencis Ltd.",
            "bio": "Combinatorial optimization & formal verification.",
            "links": {
                "github": "https://github.com/sc0ttbr0wn",
                "website": "https://presencis.dev",
                "orcid": "0000-0002-1825-0097",
            },
        },
        "badlinks": {
            "handle": "badlinks",
            "display_name": "Bad Links",
            "links": {
                "github": "https://github.com/someone-else",
                "website": "https://example.org",
                "orcid": "0000-0000-0000-0000",
            },
        },
        "zero-contrib": {
            "handle": "zero-contrib",
            "display_name": "Spam Profile",
            "links": {"github": "https://github.com/zero-contrib", "website": "https://spam.invalid"},
        },
    }
    papers = [
        {
            "id": "bench-one",
            "title": "Benchmark One",
            "bound": {"metric_name": "Size", "direction": "maximize", "paper_baseline": 10, "best_verified": 18},
            "verified_improvements": [
                {
                    "handle": "sc0ttbr0wn",
                    "contributor": "Scott Brown",
                    "date": f"2026-12-2{i}",
                    "metric_value": 11 + i,
                    "model": f"Solver-{i}",
                    "summary": f"Improvement {i}",
                }
                for i in range(7)
            ] + [
                {
                    "handle": "sc0ttbr0wn",
                    "contributor": "Scott Brown",
                    "date": "2026-12-28",
                    "metric_value": 18,
                    "model": "Solver-0",
                    "summary": "Top record",
                },
                {
                    "handle": "unclaimed-dev",
                    "contributor": "Unclaimed Dev",
                    "date": "2026-12-26",
                    "metric_value": 11,
                    "model": "CUDA <tabu> search",
                    "summary": "Another attempt",
                },
                {
                    "handle": "badlinks",
                    "contributor": "Bad Links",
                    "date": "2026-12-20",
                    "metric_value": 11,
                    "summary": "Attempt with invalid profile links",
                },
            ],
        },
    ]
    pages = render(papers, profiles)

    # Zero-contribution profile is never rendered or listed.
    assert "zero-contrib/index.html" not in pages
    assert "zero-contrib" not in pages["index.html"]

    claimed = pages["sc0ttbr0wn/index.html"]
    assert 'src="https://github.com/sc0ttbr0wn.png?size=96" width="64" height="64" loading="lazy" alt=""' in claimed
    assert 'href="https://presencis.dev" rel="me noopener noreferrer">Website · presencis.dev</a>' in claimed
    assert "https://orcid.org/0000-0002-1825-0097" in claimed
    assert "Holds the verified record on" in claimed
    assert "10 &rarr; <strong>18</strong>" in claimed
    assert 'id="agent-roster"' in claimed
    assert "Lab Agent Roster" in claimed
    assert 'class="stack"' not in claimed
    # 7 distinct models capped at 5 inline + "+2 more verified toolchains" disclosure.
    inline_roster = claimed.split('<details class="roster-more">', 1)[0]
    assert inline_roster.count('<li class="observed-tool">') == 5
    assert "<summary>+2 more verified toolchains</summary>" in claimed
    assert 'href="https://github.com/beatarxiv/beatarxiv/edit/main/profiles/sc0ttbr0wn.json"' in claimed
    assert "Edit profile card" in claimed
    assert "Copy BibTeX" not in claimed
    assert "Zenodo" not in claimed

    unclaimed = pages["unclaimed-dev/index.html"]
    assert "Claim your bio &amp; links" in unclaimed
    assert "Verified improvement on" in unclaimed
    assert '<span class="observed-name">CUDA &lt;tabu&gt; search</span>' in unclaimed
    assert "Zenodo" not in unclaimed
    # Verify claim URL prefill contains ONLY handle, display_name, and links.github.
    m = re.search(r'href="(https://github\.com/beatarxiv/beatarxiv/new/main\?[^"]+)"', unclaimed)
    assert m is not None
    qs = parse_qs(urlsplit(m.group(1).replace("&amp;", "&")).query)
    assert qs["filename"] == ["profiles/unclaimed-dev.json"]
    prefill = json.loads(qs["value"][0])
    assert prefill == {
        "handle": "unclaimed-dev",
        "display_name": "Unclaimed Dev",
        "links": {"github": "https://github.com/unclaimed-dev"},
    }

    # Invalid ORCID checksum, mismatched GitHub link, and placeholder website must not render.
    bad_page = pages["badlinks/index.html"]
    assert "someone-else" not in bad_page
    assert "example.org" not in bad_page
    assert "0000-0000-0000-0000" not in bad_page

    directory = pages["index.html"]
    assert 'src="https://github.com/sc0ttbr0wn.png?size=96" width="40" height="40" loading="lazy" alt=""' in directory
    assert "Presencis Ltd." in directory
    assert "Combinatorial optimization &amp; formal verification." in directory
    assert "Zenodo" not in directory
    assert "https://seed42.beatarxiv.org/" in directory
    assert "https://beatarxiv.org/" in directory

    # Legacy handles must never render a GitHub avatar or profile claim link.
    legacy_pages = render([
        {
            "id": "bench-legacy",
            "title": "Legacy",
            "scouted_by": {"handle": "../../Legacy", "contributor": "Legacy", "date": "2026-04-01"},
        }
    ])
    [legacy_path] = legacy_pages.keys() - {"index.html"}
    assert "github.com/" not in legacy_pages[legacy_path]
    assert "Claim your bio" not in legacy_pages[legacy_path]


def test_aliases_person_json_ld_and_profiles_json_gating():
    import json
    import re
    import contributor_pages

    profiles = {
        "Alice-Dev": {
            "handle": "Alice-Dev",
            "display_name": "Alice Researcher",
            "affiliation": "Math & </script> Lab",
            "aliases": ["Alex Andru", "A. Researcher </script>"],
            "bio": "Combinatorial bounds.",
            "links": {
                "github": "https://github.com/Alice-Dev",
                "website": "https://alice-research.org",
                "orcid": "0000-0002-1825-0097",
                "scholar": "javascript:alert(1)",
            },
        },
        "zero-credit": {
            "handle": "zero-credit",
            "display_name": "Zero Credit",
            "aliases": ["Ghost"],
            "links": {"github": "https://github.com/zero-credit"},
        },
        "claimed-only": {
            "handle": "claimed-only",
            "display_name": "Claimed Only",
            "links": {"github": "https://github.com/claimed-only"},
        },
    }
    papers = [
        {
            "id": "bench-one",
            "title": "Benchmark One",
            "scouted_by": {"handle": "alice-dev", "contributor": "Alice", "date": "2026-12-20"},
            "verified_improvements": [
                {
                    "handle": "claimed-only",
                    "contributor": "Claimed Only",
                    "attribution": "claimed",
                    "date": "2026-12-21",
                    "metric_value": 12,
                    "summary": "Unauthenticated claim.",
                }
            ],
        },
    ]
    pages = render(papers, profiles)
    page = pages["alice-dev/index.html"]
    directory = pages["index.html"]

    # Aliases render cleanly and HTML-escaped on both profile page and directory card.
    assert "Also known as: Alex Andru, A. Researcher &lt;/script&gt;" in page
    assert "Also known as: Alex Andru, A. Researcher &lt;/script&gt;" in directory

    # Safe Person JSON-LD embedded in <head> with escaped script tags and allowlisted sameAs only.
    m = re.search(r'<script type="application/ld\+json">(.*?)</script>', page, flags=re.DOTALL)
    assert m is not None
    raw_json_ld = m.group(1)
    assert "</script>" not in raw_json_ld
    assert "<" not in raw_json_ld
    ld = json.loads(raw_json_ld)
    assert ld["@context"] == "https://schema.org"
    assert ld["@type"] == "Person"
    assert ld["name"] == "Alice Researcher"
    assert ld["url"] == "https://beatarxiv.org/contributors/alice-dev/"
    assert ld["alternateName"] == ["Alex Andru", "A. Researcher </script>"]
    assert ld["affiliation"] == {"@type": "Organization", "name": "Math & </script> Lab"}
    assert ld["sameAs"] == [
        "https://github.com/Alice-Dev",
        "https://alice-research.org",
        "https://orcid.org/0000-0002-1825-0097",
    ]

    # profiles.json v1 is deterministic, includes profile_url + aliases, omits generated_at,
    # and excludes zero-credit and claimed-only handles.
    allowed = contributor_pages.authenticated_onebetter_handles(papers)
    assert allowed == {"alice-dev"}
    raw_profiles = contributor_pages.render_profiles_json(profiles, allowed)
    doc = json.loads(raw_profiles)
    assert doc["schema_version"] == 1
    assert "generated_at" not in doc
    assert doc["count"] == 1
    assert [p["handle"] for p in doc["profiles"]] == ["Alice-Dev"]
    alice_entry = doc["profiles"][0]
    assert alice_entry["profile_url"] == "https://beatarxiv.org/contributors/alice-dev/"
    assert alice_entry["aliases"] == ["Alex Andru", "A. Researcher </script>"]
