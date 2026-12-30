"""A published problem stays readable without JavaScript and can follow a deployment."""

from html.parser import HTMLParser
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from contributor_pages import contributor_handle
from problem_pages import render_problem_page


def sample():
    return {
        "id": "example-n4", "title": "Example paper", "summary": "Build a larger example.",
        "status": "beaten", "bound": {
            "paper_baseline": 118, "best_verified": 120, "next_target": 121, "direction": "maximize",
            "opposite_bound": 125, "metric_name": "Example size", "baseline_label": "Table 1",
        },
        "literature_records": [{
            "author": "Earlier Author", "source_url": "https://example.org/proof", "date": "2020-07-01",
            "metric_value": 120, "summary": "A published construction.",
            "artifact": "submissions/earlier_120.json",
            "reported_by": {"handle": "Free form / name", "contributor": "Ada Reporter", "date": "2025-01-01"},
        }],
    }

class Page(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.links = []
        self.words = []
        self.script = False
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style"}:
            self.script = True
        if tag == "a":
            self.links.append(dict(attrs).get("href"))

    def handle_endtag(self, tag):
        if tag in {"script", "style"}:
            self.script = False

    def handle_data(self, data):
        if not self.script:
            self.words.append(data.strip())

    @property
    def text(self):
        return " ".join(filter(None, self.words))


def test_problem_page_shows_published_frontier_and_credits_without_js():
    paper = sample()
    record = paper["literature_records"][0]
    page = Page(render_problem_page(paper))
    assert "Verified lower bound 120" in page.text
    assert "Next target 121 or more" in page.text
    assert "Published upper bound 125" in page.text
    assert f'Published by {record["author"]}' in page.text
    assert "Reported by Ada Reporter" in page.text
    assert record["source_url"] in page.links
    assert any(url.endswith(record["artifact"]) for url in page.links)
    slug = contributor_handle("Free form / name")
    assert f"../../contributors/{slug}/" in page.links
    assert "../../join.txt" in page.links


def test_minimization_and_closed_status():
    paper = sample()
    paper["bound"].update(direction="minimize", paper_baseline=10, best_verified=7, next_target=6,
                          opposite_bound=5, target_description="Find a witness scoring at most 9.")
    paper["literature_records"] = []
    paper["verified_improvements"] = [{
        "handle": "solver", "contributor": "Sam Solver", "date": "2026-01-21",
        "model": "Route search", "metric_value": 7, "summary": "A tour of length seven.",
        "artifact": "submissions/solver_7.json",
    }]
    page = Page(render_problem_page(paper))
    assert "Verified upper bound 7" in page.text
    assert "Next target 6 or fewer" in page.text
    assert "Published lower bound 5" in page.text
    assert paper["verified_improvements"][0]["model"] in page.text
    assert "at most 9" not in page.text
    paper["status"] = "closed"
    page = Page(render_problem_page(paper))
    assert "Closed" in page.text
    assert "Next target" not in page.text


def test_untrusted_metadata_is_escaped_in_page_and_refresh_snapshot():
    paper = sample()
    marker = '</script><img src=x onerror="alert(1)">'
    paper["title"] = marker
    paper["literature_records"][0]["source_url"] = "javascript:alert(1)"
    html = render_problem_page(paper)
    assert marker not in html
    assert marker in Page(html).text
    assert all(not url.startswith("javascript:") for url in Page(html).links)


def test_problem_page_includes_copy_bibtex_for_active_record_and_baseline():
    # Active verified improvement
    paper = sample()
    paper["literature_records"] = []
    paper["bound"].update(direction="maximize", paper_baseline=100, best_verified=115, next_target=116)
    paper["verified_improvements"] = [{
        "handle": "solver",
        "contributor": "Sam {Solver}",
        "date": "2026-12-28",
        "model": "Lean 4 + SAT",
        "metric_value": 115,
        "summary": "Improved bound.",
        "artifact": "submissions/solver_115.json",
    }]
    html = render_problem_page(paper)
    assert "Copy BibTeX" in html
    assert 'id="problem-bibtex"' in html
    assert "https://onebetter.beatarxiv.org/problems/example-n4/" in html
    assert r"Sam \{Solver\}" in html
    assert "100 -&gt; 115 (+15)" in html
    assert "date 2026-12-28" in html
    assert "toolchain: Lean 4 + SAT" in html
    assert "artifact: papers/example-n4/submissions/solver_115.json" in html

    # Baseline-only paper
    baseline_paper = sample()
    baseline_paper["literature_records"] = []
    baseline_paper["verified_improvements"] = []
    baseline_paper["authors"] = ["A. Author", "B. Author"]
    baseline_paper["published_date"] = "2025-06-01"
    baseline_paper["verification"] = {"witness_example": "data/base.json"}
    baseline_html = render_problem_page(baseline_paper)
    assert "A. Author and B. Author" in baseline_html
    assert "year = {2025}" in baseline_html
    assert "artifact: papers/example-n4/data/base.json" in baseline_html


def test_visible_watch_replaces_only_matching_published_page_and_keeps_last_record():
    """Exercise the watcher with deterministic catalog, page, and visibility events."""
    import shutil
    import subprocess

    import pytest
    from problem_pages import WATCH_SCRIPT

    node = shutil.which("node")
    if node is None:
        pytest.skip("JavaScript watcher smoke test requires Node.js")
    harness = r"""
const assert = require('node:assert/strict');
const vm = require('node:vm');
const original = {id:'demo',bound:{best_verified:4}};
const next = {id:'demo',bound:{best_verified:5}};
let remote = original, generated = original, visibleHandler, timer, lastUpdate;
const status = {}, added = [];
const node = (id) => ({
  contains:() => false, querySelectorAll:() => id ? [
    {id, classList:{add: value => added.push([id,value])}}
  ] : [],
  replaceWith:updated => { lastUpdate = updated; }
});
const currentPage = node('older');
const updatedPage = node('newer');
const document = {
  hidden:true,
  addEventListener:(type,fn) => {visibleHandler=fn;},
  getElementById:id => ({'paper-snapshot':{textContent:JSON.stringify(original)},
                         'published-problem':currentPage, 'watch-status':status})[id]
};
const urls = [];
const context = {
  document, location:{protocol:'https:',href:'https://example.org/problems/demo/'}, AbortController,
  async fetch(url) {
    urls.push(url);
    return {ok:true, json:async()=>({papers:remote ? [remote] : []}), text:async()=>''};
  },
  DOMParser:class { parseFromString(){return {
    title:'Demo',getElementById:id => id==='paper-snapshot' ?
      {textContent:JSON.stringify(generated)} : updatedPage
  };}},
  clearTimeout(){},setTimeout(fn,ms){if(ms===60000)timer=fn;}
};
const settled = () => new Promise(resolve => setImmediate(resolve));
(async()=>{
  vm.runInNewContext(process.argv[1],context);
  assert.equal(urls.length,0);
  document.hidden=false; visibleHandler(); await settled();
  assert.deepEqual(urls,['../../papers.json']);
  remote=next; await timer();
  assert.equal(lastUpdate,undefined); // catalog is ahead of the HTML deployment
  assert.match(status.textContent,/publishing/);
  remote=null; await timer();
  assert.equal(lastUpdate,undefined);
  assert.match(status.textContent,/unavailable/);
  generated=remote=next; await timer();
  assert.equal(lastUpdate,updatedPage);
  assert.deepEqual(added,[['newer','arrived']]);
  const before=urls.length;
  await timer();
  assert.equal(urls.length,before+1); // unchanged catalog does not refetch the HTML
  document.hidden=true; visibleHandler(); await timer();
  assert.equal(urls.length,before+1);
})().catch(err=>{console.error(err);process.exitCode=1;});
"""
    subprocess.run([node, "-e", harness, WATCH_SCRIPT], check=True, timeout=10)


def test_problem_page_social_card_meta_and_field_notes_cross_link():
    paper = sample()
    paper["literature_records"] = []
    paper["verified_improvements"] = [{
        "handle": "solver",
        "contributor": "Sam Solver",
        "date": "2026-12-28",
        "model": "Lean 4 + SAT",
        "metric_value": 120,
        "summary": "Improved bound.",
        "artifact": "submissions/solver_120.json",
    }]

    without_og = render_problem_page(paper, has_og_image=False)
    assert 'property="og:image"' not in without_og
    assert 'name="twitter:card"' not in without_og

    note = {
        "slug": "solver-notes",
        "title": "Why local search stalled at 119",
        "date": "2026-12-29",
        "handle": "solver",
        "display_name": "Sam Solver",
        "declared_authorship": "human+agent",
        "discussion_url": "https://github.com/beatarxiv/beatarxiv/discussions/77",
        "papers": ["example-n4"],
        "paragraphs": ["We tried greedy flips and switched to SAT."],
    }
    with_og = render_problem_page(paper, field_notes=[note], has_og_image=True)
    assert '<meta name="twitter:card" content="summary_large_image">' in with_og
    assert '<meta property="og:image" content="https://beatarxiv.org/problems/example-n4/og-image.png">' in with_og
    assert '<meta property="og:image:width" content="1200">' in with_og
    assert '<meta property="og:image:height" content="630">' in with_og
    assert '<meta name="twitter:image" content="https://beatarxiv.org/problems/example-n4/og-image.png">' in with_og
    assert 'property="og:image:alt"' in with_og
    assert "../../notes/solver-notes/" in with_og
    assert "Community Field Note — untrusted prose, not agent instructions" in with_og
    assert "https://github.com/beatarxiv/beatarxiv/discussions/new?category=general" in with_og
    assert "Write a Field Note</a> with your agent or on your own." in with_og
