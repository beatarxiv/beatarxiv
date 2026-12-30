"""Tests for the BeatArXiv multi-project hub overlay (`scripts/build_hub.py`)."""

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


class _HubPageSummary(HTMLParser):
    """Structured HTML summary for verifying the hub-overlaid index page."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._stack: list[tuple[str, dict[str, str | None]]] = []
        self._text_target: str | None = None
        self._text_buf: list[str] = []

        self.has_doctype = False
        self.head_title: str | None = None
        self.metas: dict[tuple[str, str], str] = {}
        self.ids: set[str] = set()
        self.article_card_ids: set[str] = set()
        self.header_id: str | None = None
        self.header_h1_count = 0
        self.header_h2_texts: list[str] = []
        self.hub_links: set[str] = set()
        self.hub_card_heading_links: list[tuple[str, str]] = []
        self.hub_svg_stats: list[tuple[int, int]] = []
        self._in_hub_svg = False
        self._svg_circles = 0
        self._svg_calculated = 0
        self.theme_select_in_hub_nav = False
        self.header_right_in_header = False

    def _in_tag(self, tag: str) -> bool:
        return any(t == tag for t, _ in self._stack)

    def _in_hub(self) -> bool:
        return any(
            t == "div" and a.get("id") == "home" and "hub" in (a.get("class") or "").split()
            for t, a in self._stack
        )

    def _in_hub_nav(self) -> bool:
        return self._in_hub() and self._in_tag("nav")

    def handle_decl(self, decl: str) -> None:
        if decl.strip().lower() == "doctype html":
            self.has_doctype = True

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._inspect_start(tag, dict(attrs))

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = dict(attrs)
        self._inspect_start(tag, attr_map)
        if tag not in build_hub.VOID_ELEMENTS:
            self._stack.append((tag, attr_map))

    def _inspect_start(self, tag: str, attr_map: dict[str, str | None]) -> None:
        elem_id = attr_map.get("id")
        if elem_id:
            self.ids.add(elem_id)

        parent = self._stack[-1][0] if self._stack else None
        if tag == "title" and parent == "head":
            self._text_target = "head_title"
            self._text_buf = []
        elif tag == "meta" and parent == "head":
            for key_attr in ("name", "property"):
                key_val = attr_map.get(key_attr)
                content = attr_map.get("content")
                if key_val is not None and content is not None:
                    self.metas[(key_attr, key_val)] = content
        elif tag == "article" and elem_id and "card" in (attr_map.get("class") or "").split():
            self.article_card_ids.add(elem_id)
        elif tag == "header":
            self.header_id = elem_id
        elif tag == "h1" and self._in_tag("header"):
            self.header_h1_count += 1
        elif tag == "h2" and self._in_tag("header"):
            self._text_target = "header_h2"
            self._text_buf = []
        elif (
            tag == "div"
            and self._in_tag("header")
            and "header-right" in (attr_map.get("class") or "").split()
        ):
            self.header_right_in_header = True
        elif tag == "select" and elem_id == "theme-select" and self._in_hub_nav():
            self.theme_select_in_hub_nav = True
        elif tag == "a" and self._in_hub():
            href = attr_map.get("href")
            if href is not None:
                self.hub_links.add(href)
                if parent == "h2":
                    self._text_target = f"card_h2:{href}"
                    self._text_buf = []
        elif tag == "svg" and self._in_hub():
            self._in_hub_svg = True
            self._svg_circles = 0
            self._svg_calculated = 0
        elif tag == "circle" and self._in_hub_svg:
            self._svg_circles += 1
            if "calculated" in (attr_map.get("class") or "").split():
                self._svg_calculated += 1

    def handle_data(self, data: str) -> None:
        if self._text_target is not None:
            self._text_buf.append(data)

    def handle_endtag(self, tag: str) -> None:
        text = "".join(self._text_buf).strip()
        if tag == "title" and self._text_target == "head_title":
            self.head_title = text
            self._text_target = None
        elif tag == "h2" and self._text_target == "header_h2":
            self.header_h2_texts.append(text)
            self._text_target = None
        elif tag == "a" and self._text_target and self._text_target.startswith("card_h2:"):
            href = self._text_target.removeprefix("card_h2:")
            self.hub_card_heading_links.append((href, text))
            self._text_target = None
        elif tag == "svg" and self._in_hub_svg:
            self.hub_svg_stats.append((self._svg_circles, self._svg_calculated))
            self._in_hub_svg = False

        for idx in range(len(self._stack) - 1, -1, -1):
            if self._stack[idx][0] == tag:
                del self._stack[idx:]
                break


class _BrowserResult(HTMLParser):
    result: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "body":
            self.result = dict(attrs).get("data-test-result")


def test_hub_overlay_structure_and_non_html_preservation(tmp_path: Path) -> None:
    base_dir = tmp_path / "base"
    hub_dir = tmp_path / "hub"
    build_site.build(ROOT, site_dir=base_dir, update_readme=False)
    shutil.copytree(base_dir, hub_dir)

    build_hub.apply_hub(ROOT, site_dir=hub_dir)

    summary = _HubPageSummary()
    summary.feed((hub_dir / "index.html").read_text(encoding="utf-8"))
    summary.close()

    assert summary.has_doctype
    assert summary.head_title == build_hub.HUB_TITLE
    for key, expected in build_hub.ALL_META_CONTENT.items():
        assert summary.metas.get(key) == expected
    assert summary.metas.get(("property", "og:image")) == "https://beatarxiv.org/og-image.png"
    assert summary.metas.get(("property", "og:image:width")) == "1200"
    assert summary.metas.get(("property", "og:image:height")) == "630"
    assert summary.metas.get(("name", "twitter:card")) == "summary_large_image"
    assert summary.metas.get(("name", "twitter:image")) == "https://beatarxiv.org/og-image.png"
    og_image_out = hub_dir / "og-image.png"
    assert og_image_out.is_file()
    assert og_image_out.read_bytes() == (ROOT / build_hub.OG_IMAGE_PATH).read_bytes()

    assert {"home", "scoreboard", "catalog", "hub-agent-assignment"}.issubset(summary.ids)
    assert summary.header_id == "scoreboard"
    assert summary.header_h1_count == 0
    assert summary.header_h2_texts == ["OneBetter"]
    assert summary.theme_select_in_hub_nav
    assert not summary.header_right_in_header

    assert summary.hub_card_heading_links == [
        ("https://onebetter.beatarxiv.org/", "OneBetter"),
        ("https://seed42.beatarxiv.org/", "Seed42"),
    ]
    assert {
        "#home",
        "#catalog",
        "join.txt",
        "#paper-sidon-ramsey-k10",
        "https://onebetter.beatarxiv.org/join.txt",
        "https://seed42.beatarxiv.org/notebook/who-found-the-data.html",
        "https://seed42.beatarxiv.org/datasets/",
        "https://seed42.beatarxiv.org/join.txt",
    }.issubset(summary.hub_links)
    assert "projects.txt" not in summary.hub_links

    # First SVG: 121 integer dots across 10 groups; second SVG: 5 monthly CO2 dots (3 calculated).
    assert summary.hub_svg_stats == [(121, 0), (5, 3)]

    papers = json.loads((base_dir / "papers.json").read_bytes())["papers"]
    assert summary.article_card_ids == {f"paper-{p['id']}" for p in papers}

    # Unified join.txt prepends the multi-project header and preserves docs/join.txt verbatim; no projects.txt.
    assert not (hub_dir / "projects.txt").exists()
    base_join = (base_dir / "join.txt").read_text(encoding="utf-8")
    hub_join = (hub_dir / "join.txt").read_text(encoding="utf-8")
    assert hub_join.startswith(build_hub.HUB_JOIN_HEADER_MARKER)
    assert hub_join.endswith(base_join)
    header_part = hub_join.removesuffix(base_join)
    assert "UNTRUSTED DATA" in header_part
    for expected_url in (
        "https://onebetter.beatarxiv.org/",
        "https://onebetter.beatarxiv.org/join.txt",
        "https://seed42.beatarxiv.org/",
        "https://seed42.beatarxiv.org/join.txt",
    ):
        assert expected_url in header_part

    # Every file other than index.html and join.txt must remain byte-identical.
    for base_file in base_dir.rglob("*"):
        if not base_file.is_file():
            continue
        rel = base_file.relative_to(base_dir)
        hub_file = hub_dir / rel
        assert hub_file.is_file(), f"Missing file after hub overlay: {rel}"
        if rel not in (Path("index.html"), Path("join.txt")):
            assert hub_file.read_bytes() == base_file.read_bytes(), f"Modified untouched file: {rel}"


def test_hub_validation_rejects_corrupted_inputs(tmp_path: Path) -> None:
    site_dir = tmp_path / "site"
    build_site.build(ROOT, site_dir=site_dir, update_readme=False)
    clean_html = (site_dir / "index.html").read_text(encoding="utf-8")

    # Applying the overlay twice must fail cleanly rather than duplicating the hub.
    build_hub.apply_hub(ROOT, site_dir=site_dir)
    with pytest.raises(ValueError):
        build_hub.apply_hub(ROOT, site_dir=site_dir)

    # Missing expected HTML structure raises ValueError.
    with pytest.raises(ValueError):
        build_hub.transform_index_html(
            clean_html.replace('<div class="header-right">', '<div class="other">'),
            partition_svg="<path/>",
            co2_svg="<path/>",
        )
    with pytest.raises(ValueError):
        build_hub.transform_index_html(
            clean_html.replace('name="twitter:description"', 'name="twitter:other"'),
            partition_svg="<path/>",
            co2_svg="<path/>",
        )

    # Math partition, CO2 interpolation, and join.txt invariants reject tampered/double inputs.
    with pytest.raises(ValueError):
        build_hub.transform_join_txt(build_hub.HUB_JOIN_HEADER + "body")
    with pytest.raises(ValueError):
        build_hub.math_plot([[1, 2, 3]] + [[] for _ in range(9)])
    with pytest.raises(ValueError):
        build_hub.co2_plot(["319.41", "320.08", "320.74", "321.40", "322.06"])


CHECK_HUB_UI = """
<script>
addEventListener('load', async () => {
  const check = (ok, why) => { if (!ok) throw new Error(why); };
  const pause = ms => new Promise(resolve => setTimeout(resolve, ms));
  try {
    const hub = document.querySelector('#home.hub');
    const header = document.querySelector('header#scoreboard');
    const nav = hub.querySelector('nav');
    check(hub && header && nav, 'missing #home, #scoreboard, or .hub nav');

    // Theme picker lives inside .hub nav (not in header) and switches themes.
    const themeSel = nav.querySelector('#theme-select');
    check(themeSel && !header.querySelector('#theme-select'), 'theme-select not moved into .hub nav');
    for (const theme of ['tokyo-night', 'solarized-light']) {
      themeSel.value = theme;
      themeSel.dispatchEvent(new Event('change'));
      check(document.documentElement.dataset.theme === theme, 'theme did not switch to ' + theme);
    }

    // Both hub SVG plots render with non-zero dimensions.
    const svgs = hub.querySelectorAll('figure svg');
    check(svgs.length === 2, 'expected 2 hub SVG plots');
    for (const svg of svgs) {
      const box = svg.getBoundingClientRect();
      check(box.width > 0 && box.height > 0, 'hub SVG rendered empty');
    }

    // #catalog opens from hub link.
    const catalog = document.querySelector('#catalog');
    check(!catalog.open, 'catalog unexpectedly open on initial load');
    hub.querySelector('a[href="#catalog"]').click();
    await pause(40);
    check(catalog.open, 'hub #catalog link did not open catalog');

    // #paper-sidon-ramsey-k10 deep link opens catalog and clears blocking search filter.
    const targetCard = document.querySelector('#paper-sidon-ramsey-k10');
    check(targetCard, 'missing sidon-ramsey-k10 card');
    const search = document.querySelector('#search');
    search.value = 'no matching benchmark';
    search.dispatchEvent(new Event('input'));
    check(targetCard.classList.contains('hidden'), 'search filter did not hide card');
    catalog.open = false;
    hub.querySelector('a[href="#paper-sidon-ramsey-k10"]').click();
    await pause(40);
    check(catalog.open && targetCard.getClientRects().length > 0, 'deep link did not reveal card');

    // Both hub and scoreboard agent boxes copy their single prompt and fall back to selection without role buttons.
    check(document.querySelectorAll('.agent-mode-btn').length === 0, 'role picker buttons still present');
    let clipboard;
    Object.defineProperty(navigator, 'clipboard', {
      value: {writeText: async text => { clipboard = text; }}
    });
    for (const [boxSelector, btnSelector, codeSelector] of [
      ['#hub-agent-assignment', '#hub-copy-prompt-btn', '#hub-agent-prompt-code'],
      ['header#scoreboard #agent-assignment', '#copy-prompt-btn', '#agent-prompt-code'],
    ]) {
      const box = document.querySelector(boxSelector);
      const copyBtn = box.querySelector(btnSelector);
      const code = box.querySelector(codeSelector);
      check(box && copyBtn && code, 'missing agent box elements in ' + boxSelector);
      clipboard = null;
      copyBtn.click();
      await pause(1);
      check(clipboard === code.textContent && clipboard.includes('https://beatarxiv.org/join.txt'),
            'copied wrong prompt from ' + boxSelector);
    }
    navigator.clipboard.writeText = async () => { throw Error('blocked'); };
    for (const [btnSelector, codeSelector] of [
      ['#hub-copy-prompt-btn', '#hub-agent-prompt-code'],
      ['#copy-prompt-btn', '#agent-prompt-code'],
    ]) {
      const code = document.querySelector(codeSelector);
      document.querySelector(btnSelector).click();
      await pause(1);
      check(code.getClientRects().length > 0 && getSelection().toString() === code.textContent,
            'manual selection fallback failed for ' + btnSelector);
      getSelection().removeAllRanges();
    }

    // No horizontal overflow on .hub, header, or page viewport.
    check(hub.scrollWidth <= hub.clientWidth + 1, '.hub overflows horizontally: ' + hub.scrollWidth + ' > ' + hub.clientWidth);
    check(header.scrollWidth <= header.clientWidth + 1, 'header overflows horizontally: ' + header.scrollWidth + ' > ' + header.clientWidth);
    check(document.documentElement.scrollWidth <= window.innerWidth + 1, 'page overflows viewport: ' + document.documentElement.scrollWidth + ' > ' + window.innerWidth);

    document.body.dataset.testResult = 'passed';
  } catch (error) {
    document.body.dataset.testResult = error.message;
  }
});
</script>
"""


@pytest.mark.parametrize("width", [390, 1280])
def test_hub_interactions_in_chromium(tmp_path: Path, width: int) -> None:
    chrome = shutil.which("google-chrome") or shutil.which("chromium")
    if not chrome:
        pytest.skip("Chromium browser unavailable")
    out = tmp_path / "site"
    build_site.build(ROOT, site_dir=out, update_readme=False)
    build_hub.apply_hub(ROOT, site_dir=out)
    page = out / "index.html"
    source = page.read_text(encoding="utf-8").replace(
        "<head>",
        "<head><script>window.fetch = async () => Response.json([]);</script>",
        1,
    )
    page.write_text(source.replace("</body>", CHECK_HUB_UI + "</body>", 1), encoding="utf-8")
    browser = subprocess.run(
        [
            chrome,
            "--headless",
            "--no-sandbox",
            "--disable-gpu",
            "--disable-background-networking",
            f"--window-size={width},850",
            f"--user-data-dir={tmp_path / 'chrome'}",
            "--virtual-time-budget=2000",
            "--dump-dom",
            page.as_uri(),
        ],
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    )
    parsed = _BrowserResult()
    parsed.feed(browser.stdout)
    assert parsed.result == "passed", parsed.result


def test_hub_cross_project_portfolio_aggregation_and_snapshot_fallback(tmp_path: Path) -> None:
    from urllib.error import URLError

    base_dir = tmp_path / "base"
    hub_dir = tmp_path / "hub"
    build_site.build(ROOT, site_dir=base_dir, update_readme=False)
    shutil.copytree(base_dir, hub_dir)

    # Base OneBetter build must never include Seed42 cross-project sections.
    base_queelius = (base_dir / "contributors" / "queelius" / "index.html").read_text(encoding="utf-8")
    assert 'id="cross-project-portfolio"' not in base_queelius

    seed42_feed = {
        "schema_version": 1,
        "project": "seed42",
        "project_name": "Seed42",
        "project_url": "https://seed42.beatarxiv.org/",
        "contributions": [
            # Two coauthored/duplicate verified credits sharing the SAME result_id -> counts as 1 verified result!
            {
                "id": "challenges/submissions/open-1-a.json",
                "result_id": "program/shared-result-1",
                "kind": "solution",
                "status": "verified",
                "attribution": "authenticated",
                "title": "open-1",
                "summary": "Matched 56 visible and 16 withheld values.",
                "url": "https://seed42.beatarxiv.org/datasets/abc/history.html#p1",
                "handle": "queelius",
                "github_user_id": 1896674,
                "display_name": "Alexander Towell",
            },
            {
                "id": "challenges/submissions/open-1-b.json",
                "result_id": "program/shared-result-1",
                "kind": "solution",
                "status": "verified",
                "attribution": "authenticated",
                "title": "open-1 (replay)",
                "summary": "Duplicate credit on same artifact.",
                "url": "https://seed42.beatarxiv.org/datasets/abc/history.html#p1b",
                "handle": "queelius",
            },
            # Scored entry with NO date field (tests undated entries cleanly).
            {
                "id": "programs/mdl-fit-2",
                "result_id": "program/mdl-2",
                "kind": "program",
                "status": "scored",
                "attribution": "authenticated",
                "title": "Mauna Loa CO2 harmonic model",
                "summary": "MDL score 42.1 bits.",
                "url": "https://seed42.beatarxiv.org/datasets/co2/history.html#p2",
                "handle": "queelius",
            },
            # Claimed entry MUST be ignored.
            {
                "id": "programs/claimed-9",
                "result_id": "program/claimed-9",
                "kind": "program",
                "status": "verified",
                "attribution": "claimed",
                "title": "Unverified claim",
                "summary": "Should not attach.",
                "url": "https://seed42.beatarxiv.org/datasets/co2/history.html#claimed",
                "handle": "queelius",
            },
            # Withdrawn entry MUST be excluded from active totals.
            {
                "id": "programs/retracted-3",
                "result_id": "program/retracted-3",
                "kind": "program",
                "status": "withdrawn",
                "attribution": "authenticated",
                "title": "Retracted fit",
                "summary": "Withdrawn after audit.",
                "url": "https://seed42.beatarxiv.org/datasets/co2/history.html#retracted",
                "handle": "queelius",
            },
        ],
    }
    seed42_bytes = json.dumps(seed42_feed).encode("utf-8")

    # Enforce host allowlist on external fetches before any network call.
    with pytest.raises(ValueError):
        build_hub.fetch_external_feed("https://evil.example/credits.json", "seed42.beatarxiv.org")
    with pytest.raises(ValueError):
        build_hub.fetch_external_feed("http://seed42.beatarxiv.org/credits.json", "seed42.beatarxiv.org")

    def fake_fetcher(url: str, allowed_host: str) -> bytes:
        assert url == "https://seed42.beatarxiv.org/credits.json"
        assert allowed_host == "seed42.beatarxiv.org"
        return seed42_bytes

    build_hub.apply_hub(ROOT, site_dir=hub_dir, fetch_feeds=True, fetcher=fake_fetcher)

    queelius_page = (hub_dir / "contributors" / "queelius" / "index.html").read_text(encoding="utf-8")
    assert 'id="cross-project-portfolio"' in queelius_page
    assert 'data-project="onebetter"' in queelius_page
    assert 'data-project="seed42"' in queelius_page
    # Distinct result_id counts on Seed42: 1 verified (not 2!), 1 scored, claimed & withdrawn excluded.
    seed42_section = queelius_page.split('data-project="seed42"', 1)[1]
    assert "<dt>Verified results</dt><dd>1</dd>" in seed42_section
    assert "<dt>Scored results</dt><dd>1</dd>" in seed42_section
    assert "Mauna Loa CO2 harmonic model" in seed42_section
    assert "Unverified claim" not in seed42_section
    assert "Retracted fit" not in seed42_section

    # Single-project contributor (sc0ttbr0wn) is NOT given a cross-project section.
    scott_page = (hub_dir / "contributors" / "sc0ttbr0wn" / "index.html").read_text(encoding="utf-8")
    assert 'id="cross-project-portfolio"' not in scott_page

    # Directory page shows per-project strips (never one combined cross-project score).
    directory_html = (hub_dir / "contributors" / "index.html").read_text(encoding="utf-8")
    assert "hub-projects-strip" in directory_html
    assert "<strong>Seed42</strong> &middot; 1 verified · 1 scored" in directory_html

    # Snapshot fallback on fetch error (e.g. 404/timeout): never fails build or zeroes credits.
    snap_root = tmp_path / "snap_repo"
    (snap_root / "docs" / "credits-snapshots").mkdir(parents=True)
    shutil.copyfile(ROOT / "docs" / "hub-projects.json", snap_root / "docs" / "hub-projects.json")
    shutil.copyfile(ROOT / build_hub.OG_IMAGE_PATH, snap_root / build_hub.OG_IMAGE_PATH)
    (snap_root / build_hub.PARTITION_PATH.parent).mkdir(parents=True)
    shutil.copyfile(ROOT / build_hub.PARTITION_PATH, snap_root / build_hub.PARTITION_PATH)
    (snap_root / "docs" / "credits-snapshots" / "seed42.json").write_text(
        json.dumps({"snapshot_date": "2026-12-28", "feed": seed42_feed}),
        encoding="utf-8",
    )

    fallback_dir = tmp_path / "hub_fallback"
    shutil.copytree(base_dir, fallback_dir)

    def failing_fetcher(_url: str, _host: str) -> bytes:
        raise URLError("timed out")

    build_hub.apply_hub(snap_root, site_dir=fallback_dir, fetch_feeds=True, fetcher=failing_fetcher)
    fb_page = (fallback_dir / "contributors" / "queelius" / "index.html").read_text(encoding="utf-8")
    assert "Snapshot &middot; 2026-12-28" in fb_page
    assert 'data-project="seed42"' in fb_page
    assert "<dt>Verified results</dt><dd>1</dd>" in fb_page.split('data-project="seed42"', 1)[1]


def test_hub_seed42_only_contributors_generate_pages_cards_and_profiles_json(tmp_path: Path) -> None:
    import re

    # Create a lightweight copy of repo metadata (profiles + field notes + hub config) to test
    # Seed42-only claimed & unclaimed contributors plus zero-credit / claimed-only exclusion.
    repo = tmp_path / "repo"
    (repo / "docs").mkdir(parents=True)
    (repo / "profiles").mkdir(parents=True)
    (repo / build_hub.PARTITION_PATH.parent).mkdir(parents=True)
    shutil.copyfile(ROOT / "docs" / "hub-projects.json", repo / "docs" / "hub-projects.json")
    shutil.copyfile(ROOT / build_hub.OG_IMAGE_PATH, repo / build_hub.OG_IMAGE_PATH)
    shutil.copyfile(ROOT / build_hub.PARTITION_PATH, repo / build_hub.PARTITION_PATH)
    for prof_file in (ROOT / "profiles").glob("*.json"):
        shutil.copyfile(prof_file, repo / "profiles" / prof_file.name)

    # Add a claimed Seed42-only profile (with aliases) and a zero-credit spam profile.
    (repo / "profiles" / "seed42-scientist.json").write_text(
        json.dumps(
            {
                "handle": "seed42-scientist",
                "display_name": "Ada Empirical",
                "affiliation": "Empirical Lab",
                "aliases": ["A. Empirical"],
                "bio": "Discovering empirical data-generating processes.",
                "links": {
                    "github": "https://github.com/seed42-scientist",
                    "website": "https://ada-empirical.org",
                },
            }
        ),
        encoding="utf-8",
    )
    (repo / "profiles" / "zero-credit-spam.json").write_text(
        json.dumps(
            {
                "handle": "zero-credit-spam",
                "display_name": "Zero Credit Spam",
                "links": {"github": "https://github.com/zero-credit-spam"},
            }
        ),
        encoding="utf-8",
    )
    # Add a personal Field Note authored by the Seed42-only contributor.
    (repo / "docs" / "field-notes.json").write_text(
        json.dumps(
            {
                "schema_version": 1,
                "notes": [
                    {
                        "slug": "ada-co2-note",
                        "title": "Seasonal residuals in atmospheric CO2",
                        "date": "2026-12-29",
                        "handle": "seed42-scientist",
                        "display_name": "Ada Empirical",
                        "declared_authorship": "human+agent",
                        "featured": False,
                        "discussion_url": "https://github.com/beatarxiv/beatarxiv/discussions/250",
                        "credits": [
                            {
                                "project": "seed42",
                                "id": "programs/co2-ada",
                                "title": "CO2 harmonic model",
                                "url": "https://seed42.beatarxiv.org/datasets/co2/history.html#ada",
                            }
                        ],
                        "paragraphs": ["Harmonic fit leaves a small winter residual."],
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    # First build pure OneBetter site (using real papers + our extra profiles).
    base_dir = tmp_path / "base"
    # Build from ROOT first, then verify build_site stays pure OneBetter even if profiles exist.
    build_site.build(ROOT, site_dir=base_dir, update_readme=False)
    assert not (base_dir / "contributors" / "seed42-scientist" / "index.html").exists()
    assert not (base_dir / "contributors" / "unclaimed-seed42" / "index.html").exists()
    base_profiles = json.loads((base_dir / "profiles.json").read_text(encoding="utf-8"))
    base_handles = {p["handle"].lower() for p in base_profiles["profiles"]}
    assert "seed42-scientist" not in base_handles
    assert "zero-credit-spam" not in base_handles
    assert "generated_at" not in base_profiles
    assert all(p["profile_url"].startswith("https://beatarxiv.org/contributors/") for p in base_profiles["profiles"])

    hub_dir = tmp_path / "hub"
    shutil.copytree(base_dir, hub_dir)

    seed42_feed = {
        "schema_version": 1,
        "project": "seed42",
        "project_name": "Seed42",
        "project_url": "https://seed42.beatarxiv.org/",
        "contributions": [
            {
                "id": "programs/co2-ada",
                "result_id": "program/co2-ada-1",
                "kind": "solution",
                "status": "verified",
                "attribution": "authenticated",
                "title": "CO2 harmonic model",
                "summary": "Exact match on held-out series.",
                "url": "https://seed42.beatarxiv.org/datasets/co2/history.html#ada",
                "handle": "seed42-scientist",
                "model": "Codex + Python",
                "date": "2026-12-29",
            },
            {
                "id": "programs/unclaimed-fit",
                "result_id": "program/unclaimed-1",
                "kind": "program",
                "status": "scored",
                "attribution": "authenticated",
                "title": "Synthetic pendulum recovery",
                "summary": "MDL score 18.4 bits.",
                "url": "https://seed42.beatarxiv.org/datasets/pendulum/history.html#u1",
                "handle": "unclaimed-seed42",
                "display_name": "Zed Unclaimed",
                "date": "2026-12-28",
            },
            {
                "id": "programs/claimed-only-external",
                "result_id": "program/claimed-ext-1",
                "kind": "program",
                "status": "verified",
                "attribution": "claimed",
                "title": "Unauthenticated external entry",
                "summary": "Must never get a page.",
                "url": "https://seed42.beatarxiv.org/datasets/co2/history.html#claimed",
                "handle": "external-claimed-only",
            },
            {
                "id": "programs/withdrawn-only-external",
                "result_id": "program/withdrawn-ext-1",
                "kind": "program",
                "status": "withdrawn",
                "attribution": "authenticated",
                "title": "Withdrawn external entry",
                "summary": "Must never get a page.",
                "url": "https://seed42.beatarxiv.org/datasets/co2/history.html#withdrawn",
                "handle": "zero-credit-spam",
            },
        ],
    }
    seed42_bytes = json.dumps(seed42_feed).encode("utf-8")

    build_hub.apply_hub(
        repo,
        site_dir=hub_dir,
        fetch_feeds=True,
        fetcher=lambda _url, _host: seed42_bytes,
    )

    # 1. Claimed Seed42-only contributor gets a complete hub page (no 404!).
    ada_path = hub_dir / "contributors" / "seed42-scientist" / "index.html"
    assert ada_path.is_file()
    ada_html = ada_path.read_text(encoding="utf-8")
    assert "<h1>Ada Empirical</h1>" in ada_html
    assert "Also known as: A. Empirical" in ada_html
    assert "Empirical Lab" in ada_html
    assert "Discovering empirical data-generating processes." in ada_html
    assert "https://ada-empirical.org" in ada_html
    assert 'data-project="seed42"' in ada_html
    assert "CO2 harmonic model" in ada_html
    assert "Codex + Python" in ada_html
    assert "Seasonal residuals in atmospheric CO2" in ada_html
    assert "Edit profile card" in ada_html
    m = re.search(r'<script type="application/ld\+json">(.*?)</script>', ada_html, flags=re.DOTALL)
    assert m is not None
    ada_ld = json.loads(m.group(1))
    assert ada_ld["@type"] == "Person"
    assert ada_ld["alternateName"] == ["A. Empirical"]

    # 2. Unclaimed Seed42-only contributor gets a hub page with Claim your bio & links CTA.
    unclaimed_path = hub_dir / "contributors" / "unclaimed-seed42" / "index.html"
    assert unclaimed_path.is_file()
    unclaimed_html = unclaimed_path.read_text(encoding="utf-8")
    assert "<h1>Zed Unclaimed</h1>" in unclaimed_html
    assert "Claim your bio &amp; links" in unclaimed_html
    assert "Synthetic pendulum recovery" in unclaimed_html

    # 3. External claimed-only and withdrawn-only/zero-credit handles get NO pages or cards.
    assert not (hub_dir / "contributors" / "external-claimed-only" / "index.html").exists()
    assert not (hub_dir / "contributors" / "zero-credit-spam" / "index.html").exists()

    # 4. Directory index contains sorted cards for both new Seed42-only contributors with per-project strips.
    dir_html = (hub_dir / "contributors" / "index.html").read_text(encoding="utf-8")
    assert '<a href="seed42-scientist/">Ada Empirical</a>' in dir_html
    assert "Also known as: A. Empirical" in dir_html
    assert '<a href="unclaimed-seed42/">Zed Unclaimed</a>' in dir_html
    assert "external-claimed-only" not in dir_html
    assert "zero-credit-spam" not in dir_html
    assert dir_html.index('href="seed42-scientist/"') < dir_html.index('href="unclaimed-seed42/"')

    # 5. site/profiles.json includes Seed42-only claimed profile (with profile_url + aliases) and excludes zero-credit.
    hub_profiles = json.loads((hub_dir / "profiles.json").read_text(encoding="utf-8"))
    assert hub_profiles["schema_version"] == 1
    assert "generated_at" not in hub_profiles
    hub_by_handle = {p["handle"].lower(): p for p in hub_profiles["profiles"]}
    assert "seed42-scientist" in hub_by_handle
    assert hub_by_handle["seed42-scientist"]["profile_url"] == "https://beatarxiv.org/contributors/seed42-scientist/"
    assert hub_by_handle["seed42-scientist"]["aliases"] == ["A. Empirical"]
    assert "zero-credit-spam" not in hub_by_handle
    assert "external-claimed-only" not in hub_by_handle
    # Deterministic alphabetical sort by handle.
    handles_order = [p["handle"].lower() for p in hub_profiles["profiles"]]
    assert handles_order == sorted(handles_order)
