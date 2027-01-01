"""Contributor posts: file rules, safe rendering, pins, front page places and page placement."""

from __future__ import annotations

import datetime
from html.parser import HTMLParser
import json
from pathlib import Path
import random
import shutil
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import build_hub
import build_site
import field_notes
import post_markdown

HEADER = {"title": "Why local search stalled", "date": "2026-12-30", "written_by": "human+agent"}
PROJECTS = {"onebetter", "seed42"}
ALLOWED_TAGS = {"p", "a", "code", "pre", "strong", "em", "h2", "h3", "ul", "ol", "li", "blockquote"}


def post_text(body: str = "We tried greedy flips.", **header: str) -> str:
    fields = {k: v for k, v in {**HEADER, **header}.items() if v is not None}
    return "---\n" + "".join(f"{k}: {v}\n" for k, v in fields.items()) + f"---\n\n{body}\n"


def problems_with(text: str, handle: str = "alice") -> str:
    _, errors = field_notes.parse_post(
        text, handle, "demo-post", projects=PROJECTS, paper_ids={"schur-k6"}, today=datetime.date(2026, 12, 31)
    )
    return "; ".join(errors)


def test_a_complete_post_is_accepted() -> None:
    text = post_text("See [the paper](https://arxiv.org/abs/2607.15270).", agent="Some Agent",
                     pin="[onebetter, seed42]", problems="[schur-k6]",
                     discussion="https://github.com/beatarxiv/beatarxiv/discussions/76")
    assert problems_with(text) == ""


@pytest.mark.parametrize(("text", "expected"), [
    ("no header", "must start with a header"),
    (post_text(title=None), "missing title"),
    (post_text(date="2026-13-01"), "real day"),
    (post_text(date="2027-06-01"), "in the future"),
    (post_text(written_by="robot"), "written_by must be"),
    (post_text(written_by=None), "missing written_by"),
    (post_text(author="queelius"), "not recognised"),
    (post_text(featured="[onebetter]"), "not recognised"),
    (post_text(pin="onebetter"), "must be a list"),
    (post_text(pin="[elsewhere]"), "unknown projects"),
    (post_text(problems="[schur-k99]"), "unknown benchmark"),
    (post_text(problems="[../../x]"), "unknown benchmark"),
    (post_text(discussion="https://example.org/1"), "discussion must be"),
    (post_text("word " * 1501), "over 1500 words"),
    (post_text("[x](https://arxiv.org/a) " * 11), "over 10 links"),
    (post_text("`a\nb` " + "[x](https://arxiv.org/a) " * 11 + "`c\nd`"), "over 10 links"),
    (post_text("x" * 40_001), "bytes"),
    (post_text("safe\u202etxt.exe"), "hidden control"),
    (post_text("[x](javascript:alert(1))"), "public https address"),
    (post_text("[x](http://arxiv.org)"), "public https address"),
    (post_text("[x](https://localhost/a)"), "public https address"),
    (post_text("[x](https://user@arxiv.org/a)"), "public https address"),
    (post_text(""), "no text"),
])
def test_bad_posts_are_refused(text: str, expected: str) -> None:
    assert expected in problems_with(text)


def test_the_editor_has_no_length_limit() -> None:
    assert problems_with(post_text("word " * 3000), handle=field_notes.EDITOR_HANDLE) == ""


class OnlyAllowedHTML(HTMLParser):
    def handle_starttag(self, tag, attrs):
        assert tag in ALLOWED_TAGS, tag
        assert {name for name, _ in attrs} == ({"href", "rel"} if tag == "a" else set())
        if tag == "a":
            assert dict(attrs)["href"].startswith("https://")


def test_markdown_never_emits_html_from_the_post() -> None:
    tokens = ["<", ">", '"', "'", "`", "```\n", "\n", "\n\n", "[", "](", ")", "https://arxiv.org/", "javascript:",
              "**", "*", "- ", "1. ", "> ", "## ", "<script>", "<img src=x onerror=alert(1)>", "&lt;", " ", "x"]
    rng = random.Random(42)
    for _ in range(20_000):
        source = "".join(rng.choices(tokens, k=rng.randint(2, 24)))
        parser = OnlyAllowedHTML()
        parser.feed(post_markdown.render(source))
        parser.close()


def test_markdown_formats_the_supported_subset() -> None:
    html = post_markdown.render(
        "## Setup\n\nSize 2 * 3 = 6 and `a*b`.\n\n- **one**\n- *two*\n\n1. first\n2. second\n\n> quoted\n\n"
        "```\n<b> **raw**\n```\n\n[paper](https://arxiv.org/abs/1)"
    )
    for piece in ("<h2>Setup</h2>", "<p>Size 2 * 3 = 6 and <code>a*b</code>.</p>", "<li><strong>one</strong></li>",
                  "<li><em>two</em></li>", "<ol><li>first</li><li>second</li></ol>", "<blockquote><p>quoted</p></blockquote>",
                  "<pre><code>&lt;b&gt; **raw**\n</code></pre>", 'href="https://arxiv.org/abs/1" rel="ugc nofollow'):
        assert piece in html


@pytest.fixture(scope="module")
def repo(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A small copy of the board with posts from a credited, a seed42 and an uncredited author."""
    repo = tmp_path_factory.mktemp("posts") / "repo"
    papers = ["cyclic-complete-3ap-free-m2303", "snake-in-the-box-n9", "sidon-ramsey-k10"]
    for name in ("docs", "families", "profiles", "schemas"):
        shutil.copytree(ROOT / name, repo / name)
    for pid in papers:
        shutil.copytree(ROOT / "papers" / pid, repo / "papers" / pid)
    (repo / "docs" / "research-threads.json").write_text("{}\n")
    posts = {
        "shg195/fifty-six-points": post_text("Mirror symmetry <script>alert(1)</script>.", pin="[onebetter]",
                                             problems="[cyclic-complete-3ap-free-m2303]", written_by="agent"),
        "shg195/only-on-my-page": post_text(title="Unpinned", problems="[cyclic-complete-3ap-free-m2303]"),
        "queelius/for-both": post_text(title="For both", pin="[onebetter, seed42]"),
        "newcomer/hello-there": post_text(title="Seed only", pin="[seed42]"),
    }
    for name, text in posts.items():
        path = repo / "posts" / f"{name}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    (repo / "docs" / "featured-posts.json").write_text(json.dumps({"onebetter": ["for-both"], "seed42": []}))
    return repo


@pytest.fixture(scope="module")
def sites(repo: Path) -> tuple[Path, Path]:
    hub, onebetter = repo.parent / "hub", repo.parent / "onebetter"
    assert build_site.build(repo, site_dir=hub, update_readme=False, hub=True) == 0
    build_hub.apply_cross_project_portfolios(repo, hub)
    assert build_site.build(repo, site_dir=onebetter, update_readme=False) == 0
    return hub, onebetter


def page(site: Path, path: str) -> str:
    return (site / path / "index.html").read_text(encoding="utf-8")


def test_a_post_is_always_on_its_authors_beatarxiv_page(sites) -> None:
    hub, _ = sites
    profile = page(hub, "contributors/shg195")
    assert "notes/fifty-six-points/" in profile and "notes/only-on-my-page/" in profile
    assert "notes/hello-there/" in page(hub, "contributors/newcomer")
    assert "contributors/newcomer" not in page(hub, "contributors") and "@newcomer" not in page(hub, "contributors")


def test_onebetter_shows_only_posts_pinned_to_it(sites) -> None:
    _, onebetter = sites
    assert sorted(p.name for p in (onebetter / "notes").iterdir() if p.is_dir()) == ["fifty-six-points", "for-both"]
    profile = page(onebetter, "contributors/shg195")
    assert "notes/fifty-six-points/" in profile and "only-on-my-page" not in profile
    assert not (onebetter / "contributors" / "newcomer").exists()
    assert not (onebetter / "posts.json").exists()


def test_problem_pages_and_post_pages(sites) -> None:
    hub, onebetter = sites
    problem = page(onebetter, "problems/cyclic-complete-3ap-free-m2303")
    assert "notes/fifty-six-points/" in problem and "only-on-my-page" not in problem
    post = page(hub, "notes/fifty-six-points")
    assert "<script>alert(1)" not in post and "&lt;script&gt;alert(1)" in post
    assert "board: 56" in post  # From paper.json, not from the post.
    assert field_notes.UNTRUSTED_NOTICE in post and ">Agent<" in post


def test_front_page_shows_a_contributors_post_before_the_editors(sites) -> None:
    for site in sites:
        front = (site / "index.html").read_text(encoding="utf-8")
        assert front.index('href="notes/fifty-six-points/"') < front.index('href="notes/for-both/"')
        assert "only-on-my-page" not in front and "hello-there" not in front


def test_front_page_shares_its_places_between_authors() -> None:
    def post(handle: str, day: int, *, featured: bool = False, pin: str = "onebetter") -> dict:
        return {"handle": handle, "slug": f"{handle}-{day}", "date": f"2026-12-{day:02}", "pin": [pin],
                "featured_in": ["onebetter"] if featured else []}

    def picked(*posts: dict) -> list[str]:
        newest_first = sorted(posts, key=lambda p: p["date"], reverse=True)
        return [p["slug"] for p in field_notes.front_page_posts(newest_first)]

    editor = post("queelius", 30, featured=True)
    assert picked(editor, post("queelius", 29), post("ann", 9), post("ann", 8)) == ["ann-9", "queelius-30"]
    assert picked(post("ann", 9), post("ann", 8, featured=True)) == ["ann-8"]
    assert picked(editor, post("ann", 9), post("bob", 7), post("cy", 8)) == ["ann-9", "cy-8", "bob-7"]
    assert picked(post("ann", 9, pin="seed42")) == []


def test_feed_and_agent_files(sites) -> None:
    hub, _ = sites
    feed = json.loads((hub / "posts.json").read_text(encoding="utf-8"))
    assert feed["count"] == 4 and all("body" not in row for row in feed["posts"])
    row = next(r for r in feed["posts"] if r["slug"] == "for-both")
    assert row["pin"] == ["onebetter", "seed42"] and row["featured_in"] == ["onebetter"]
    assert row["url"] == "https://beatarxiv.org/notes/for-both/"
    for name in ("join.txt", "llms.txt", "papers.json", "credits.json"):
        assert "Mirror symmetry" not in (hub / name).read_text(encoding="utf-8")


def test_unpinning_drops_the_highlight(repo: Path, tmp_path: Path) -> None:
    copy = tmp_path / "repo"
    shutil.copytree(repo / "docs", copy / "docs")
    shutil.copytree(repo / "posts", copy / "posts")
    (copy / "posts/queelius/for-both.md").write_text(post_text(title="For both", pin="[seed42]"))
    posts, errors = field_notes.read_posts(copy)
    assert not errors and all(not post["featured_in"] for post in posts)


@pytest.mark.parametrize(("path", "expected"), [
    ("posts/loose.md", "regular files named"),
    ("posts/alice/deep/er.md", "regular files named"),
    ("posts/alice/page.html", "regular files named"),
    ("posts/Alice/a-post.md", "lowercase GitHub login"),
    ("posts/alice/index.md", "lowercase GitHub login"),
    ("posts/alice/for-both.md", "is taken by"),
])
def test_misplaced_files_and_taken_addresses(tmp_path: Path, path: str, expected: str) -> None:
    for name in ("posts/aaron/for-both.md", path):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text(post_text())
    assert expected in "; ".join(field_notes.read_posts(tmp_path)[1])


def test_symlinks_are_refused(tmp_path: Path) -> None:
    (tmp_path / "posts/alice").mkdir(parents=True)
    (tmp_path / "secret.md").write_text(post_text())
    (tmp_path / "posts/alice/a-link.md").symlink_to(tmp_path / "secret.md")
    assert "regular files" in "; ".join(field_notes.read_posts(tmp_path)[1])


def test_featured_list_is_checked(tmp_path: Path) -> None:
    (tmp_path / "docs").mkdir()
    for data, expected in (({"onebetter": ["missing-post"]}, "unknown posts"), ({"nowhere": []}, "unknown project"),
                           ({"onebetter": ["a", "b", "c", "d"]}, "at most 3"), ([], "must map")):
        (tmp_path / "docs/featured-posts.json").write_text(json.dumps(data))
        assert expected in "; ".join(field_notes.read_posts(tmp_path)[1])


def test_the_real_repository_is_valid_and_the_hub_build_asks_for_every_post() -> None:
    posts, errors = field_notes.read_posts(ROOT)
    assert errors == [] and {"snake-in-the-box-n9", "covering-code-q6-n8-r4-crt-subgroup"} <= {p["slug"] for p in posts}
    assert "build_site.py --no-readme --hub" in (ROOT / ".github/workflows/pages.yml").read_text()
