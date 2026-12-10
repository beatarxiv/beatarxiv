"""Public research notes keep their source, timestamps, and reader position."""

import json
from html.parser import HTMLParser
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from research_notes_ui import discussion_url, render_research_notes


class Panel(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.links = {}
        self.feed_path = None
        self.result = None
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        if tag == "section":
            self.feed_path = data["data-feed"]
        if tag == "a" and "href" in data:
            self.links[data["href"]] = data
        if tag == "body":
            self.result = data.get("data-test-result")


def test_thread_and_local_feed_links_are_present_without_javascript():
    for compact, prefix in ((True, ""), (False, "../../")):
        page = Panel(render_research_notes("snake-in-the-box-n9", 76, compact=compact))
        assert page.feed_path == prefix + "research-notes/snake-in-the-box-n9.json"
        assert discussion_url(76) in page.links
        assert ("problems/snake-in-the-box-n9/#research-notes" in page.links) == compact


@pytest.mark.parametrize("pid,number", [
    ("../../escape", 20), ("bad/slug", 20), ("alpha-beta", 0),
    ("alpha-beta", "42"), ("alpha-beta", True),
])
def test_render_rejects_invalid_front_matter(pid, number):
    with pytest.raises(ValueError):
        render_research_notes(pid, number)


BROWSER_CHECK = """
(async () => {
  const panel = document.querySelector('#research-notes');
  const check = (ok, message) => { if (!ok) throw Error(message); };
  const rows = () => [...panel.querySelectorAll('ol li')];
  const button = panel.querySelector('button');
  const status = panel.querySelector('[role=status]');
  async function settled() { await new Promise(resolve => setTimeout(resolve, 10)); }
  async function refresh() { document.dispatchEvent(new Event('visibilitychange')); await settled(); }
  await settled();
  check(rows().length === (compact ? 3 : 4), 'wrong note count');
  const item = panel.querySelector('[data-url$="comment-4"]');
  check(item.querySelector('strong').textContent === '@reader4', 'missing author');
  check(item.querySelector('.note-role').textContent === 'Audit', 'missing declared role');
  check(item.querySelector('time').dateTime === '2026-12-04T02:00:00Z', 'missing exact time');
  check(item.querySelector('.note-parent').href === notes[1].url, 'missing parent permalink');
  check(item.querySelector('.note-parent').textContent.includes('@reader2'), 'missing parent identity');
  check(!item.querySelector('img') && item.querySelector('p').textContent.includes('<img '), 'note text interpreted as markup');
  check(compact ? rows()[0] === item : rows().at(-1) === item, 'incorrect chronology');
  const evidence = item.querySelectorAll('.note-sources a');
  check(evidence.length === (compact ? 0 : 2), 'unsafe, absent, or excess evidence links');
  if (!compact) {
    check(evidence[0].href === notes[3].links[0].url, 'wrong paper');
    check(evidence[0].textContent === 'Published <table>' && !evidence[0].children.length, 'label parsed as HTML');
    check(evidence[1].href === notes[3].links[1].url, 'missing HTTP source');
  }
  const focusedLink = compact ? item.querySelector('.note-date') : evidence[0];
  focusedLink.focus();

  const previousTextNode = item.querySelector('.note-text').firstChild;
  notes.push(make(5));
  await refresh();
  check(!button.hidden && !rows().some(n => n.dataset.url.endsWith('comment-5')), 'new note displaced reader');
  check(document.activeElement === focusedLink, 'focus lost on refresh');
  check(item.querySelector('.note-text').firstChild === previousTextNode, 'reading selection disrupted');
  button.click();
  check(button.hidden && rows().some(n => n.dataset.url.endsWith('comment-5')), 'refresh control did not show new note');
  notes[3].text = 'Revised observation.';
  notes[3].links.splice(1, 1);
  await refresh();
  check(item.querySelector('p').textContent === 'Revised observation.', 'edit not applied');
  if (!compact) {
    check(item.querySelector('.note-sources a') === focusedLink, 'existing source replaced during edit');
    check(item.querySelectorAll('.note-sources a').length === 1, 'withdrawn source still linked');
  }
  notes.splice(3, 1);
  await refresh();
  check(!panel.querySelector('[data-url$="comment-4"]'), 'removed note still shown');

  mode = 'offline'; await refresh();
  check(rows().length && status.textContent.includes('last loaded'), 'offline lost loaded notes');
  mode = 'replaced'; await refresh();
  check(rows().length === 1 && rows()[0].textContent.includes('New discussion'), 'withdrawn notes remained after remapping');
  check(panel.querySelector('.note-reply').href.endsWith('/discussions/77'), 'reply link still points to the old discussion');
  mode = 'removed'; await refresh();
  check(!rows().length && status.textContent.includes('GitHub'), 'withdrawn feed still shown');
  mode = 'ok'; notes.length = 0; await refresh();
  check(!rows().length && status.textContent.includes('No public notes'), 'empty state');
  const attached = {url:'https://example.org/witness.json', label:'Witness JSON'};
  notes.push({...make(7), text:'', links:[{url:'/relative', label:'unsafe'}, attached]},
             {...make(8), text:'  ', links:[{url:'javascript:alert(1)', label:'unsafe'}]});
  await refresh();
  check(rows().length === 1 && rows()[0].dataset.url.endsWith('comment-7'), 'lost valid attachment or displayed unsafe-only note');
  check(compact ? rows()[0].querySelector('p').textContent === 'Witness JSON'
                : rows()[0].querySelector('.note-sources a').href === attached.url, 'missing attachment');
  attached.label = '';
  await refresh();
  check(compact ? rows()[0].querySelector('p').textContent === attached.url
                : rows()[0].querySelector('.note-sources a').textContent === attached.url, 'missing unnamed attachment fallback');
  document.body.dataset.testResult = 'pass';
})().catch(error => document.body.dataset.testResult = error.message);
"""


@pytest.mark.parametrize("compact", [True, False])
def test_browser_renders_real_notes_and_refreshes_quietly(tmp_path, compact):
    chrome = shutil.which("google-chrome") or shutil.which("chromium")
    if not chrome:
        pytest.skip("Chromium browser unavailable")
    setup = """
const compact = COMPACT;
const thread = THREAD;
const make = n => ({
  author: 'reader' + n,
  kind: n === 1 ? 'opening' : n === 4 ? 'reply' : 'note',
  role: n === 4 ? 'Audit' : null,
  created_at: '2026-12-0' + n + 'T02:00:00Z',
  url: n === 1 ? thread : thread + '#discussioncomment-' + n,
  text: n === 4 ? '<img src=x onerror=alert(1)>' : 'Observation ' + n,
  reply_to: n === 4 ? thread + '#discussioncomment-2' : null
});
const notes = [1,2,3,4].map(make);
notes[3].links = [
  {url:'https://example.org/paper#table-1', label:'Published <table>'},
  {url:'http://example.org/data', label:'Data'},
  ...['javascript:alert(1)', 'data:text/html,bad', '//example.org', '/local', 'https:relative',
      'https://user:password@example.org/', 'https://'].map(url => ({url, label:'invalid'})),
];
const wrong = {...make(6), url: thread + '/elsewhere'};
let mode = 'ok';
window.fetch = async path => {
  if (path !== (compact ? '' : '../../') + 'research-notes/snake-in-the-box-n9.json') throw Error('wrong feed');
  if (mode === 'offline') throw Error('offline');
  if (mode === 'removed') return new Response(null, {status:410});
  if (mode === 'replaced') return Response.json({discussion_number:77, notes:[
    {...make(1), text:'New discussion', url:new URL('77', thread).href}
  ]});
  return Response.json({discussion_number:76, notes:[...notes, wrong]});
};
""".replace("COMPACT", json.dumps(compact)).replace("THREAD", json.dumps(discussion_url(76)))
    html = tmp_path / "index.html"
    html.write_text(
        '<!doctype html><html><head><meta charset="utf-8"></head><body><script>' + setup + "</script>"
        + render_research_notes("snake-in-the-box-n9", 76, compact=compact)
        + "<script>" + BROWSER_CHECK + "</script></body></html>"
    )
    browser = subprocess.run(
        [chrome, "--headless", "--no-sandbox", "--disable-gpu", "--disable-background-networking",
         "--window-size=390,844", f"--user-data-dir={tmp_path / 'profile'}", "--virtual-time-budget=2000",
         "--dump-dom", html.as_uri()],
        capture_output=True, text=True, check=True, timeout=30,
    )
    assert Panel(browser.stdout).result == "pass"
