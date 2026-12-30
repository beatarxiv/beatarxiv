"""Browser regressions for catalog navigation and the two interactive visualizers."""

from functools import partial
from html.parser import HTMLParser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
import subprocess
import sys
from threading import Thread

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_site


class BrowserResult(HTMLParser):
    result = None

    def handle_starttag(self, tag, attrs):
        if tag == "body":
            self.result = dict(attrs).get("data-test-result")


CHECK_UI = """
<script>
addEventListener('load', async () => {
  const check = (ok, why) => { if (!ok) throw new Error(why); };
  const pause = ms => new Promise(resolve => setTimeout(resolve, ms));
  const pick = (select, value) => {
    select.value = value;
    select.dispatchEvent(new Event('change'));
  };
  try {
    const catalog = document.querySelector('#catalog');
    check(!catalog.open, 'catalog expanded on initial visit');
    document.querySelector('a[href="#catalog"]').click();
    await pause(40);
    check(catalog.open, 'browse link left catalog collapsed');
    const card = catalog.querySelector('.card');
    const search = document.querySelector('#search');
    search.value = 'no matching benchmark';
    search.dispatchEvent(new Event('input'));
    check(card.classList.contains('hidden'), 'fixture search matched');
    catalog.open = false;
    location.hash = card.querySelector('[id^="paper-"]')?.id || card.id;
    await pause(40);
    check(card.getClientRects().length && catalog.open, 'deep link hidden by filter or disclosure');

    const join = document.querySelector('header a[href="join.txt"]');
    check(join && join.getClientRects().length, 'agent guide hidden on arrival');
    const notesNav = document.querySelector('header .hero-links a[href="notes/"]');
    check(notesNav && notesNav.getClientRects().length, 'Field Notes button hidden in hero nav');
    const notice = document.querySelector('#zenodo-v01-notice');
    const noticeLink = notice && notice.querySelector('a[href="https://github.com/beatarxiv/beatarxiv/discussions/221"]');
    check(notice && noticeLink && notice.getClientRects().length, 'Zenodo v0.1.0 notice missing or hidden');
    check(notice.scrollWidth <= notice.clientWidth + 1, 'Zenodo notice overflows container');
    check(document.querySelectorAll('.agent-mode-btn').length === 0, 'role picker should be removed');
    const prompt = document.querySelector('#agent-prompt-code');
    const copy = document.querySelector('#copy-prompt-btn');
    let clipboard;
    Object.defineProperty(navigator, 'clipboard', {
      value: {writeText: async text => { clipboard = text; }}
    });
    copy.click();
    await pause(1);
    check(clipboard === prompt.textContent && clipboard.includes(join.textContent), 'copied the wrong prompt');
    navigator.clipboard.writeText = async () => { throw Error('blocked'); };
    copy.click();
    await pause(1);
    check(prompt.getClientRects().length && getSelection().toString() === prompt.textContent, 'manual copy unavailable');
    getSelection().removeAllRanges();
    check(join.closest('header').scrollWidth <= join.closest('header').clientWidth + 1, 'header exceeds viewport');

    const network = document.querySelector('#network-svg');
    const positions = () => [...network.querySelectorAll('.net-node')].map(node => node.getAttribute('transform')).join();
    const before = positions();
    await pause(250);
    check(before && before === positions(), 'network moves at rest');
    check(network.querySelectorAll('text').length < 10 && !network.querySelector('line'), 'crowded initial network');
    const select = document.querySelector('#network-select');
    pick(select, 'paper:' + card.dataset.id);
    check(network.querySelector('line') && document.querySelector('#net-paper-link').href.endsWith('/problems/' + card.dataset.id + '/'), 'missing selected connections');
    pick(select, '');
    check(!network.querySelector('line'), 'connections remained after clearing selection');

    const witness = document.querySelector('#witness-svg');
    check(!witness.querySelector('line') && witness.querySelectorAll('text').length <= 2, 'crowded residue labels');
    const residues = document.querySelector('#witness-summary details');
    residues.querySelector('summary').click();
    check(residues.open && residues.querySelector('code').textContent, 'cannot inspect exact residues');
    const witnessSelect = document.querySelector('#witness-select');
    pick(witnessSelect, [...witnessSelect.options].find(item => item.value.startsWith('schur-')).value);
    check(document.querySelector('#witness-summary').hidden && witness.querySelector('rect'), 'stale witness summary');
    for (const id of ['recent-beats-spotlight', 'network', 'witness-viz']) {
      const section = document.getElementById(id);
      check(section, 'missing #' + id);
      check(section.scrollWidth <= section.clientWidth + 1, id + ' exceeds available width');
    }
    const spotlightCards = document.querySelectorAll('#recent-beats-spotlight .spotlight-card');
    check(spotlightCards.length === 5, 'expected 5 recent spotlight cards, got ' + spotlightCards.length);
    for (const sc of spotlightCards) {
      check(sc.querySelector('a[href^="contributors/"]'), 'spotlight card missing contributor link');
      check(sc.querySelector('a[href^="problems/"]'), 'spotlight card missing problem link');
    }
    check(document.documentElement.scrollWidth <= window.innerWidth + 1, 'page overflows viewport');
    document.body.dataset.testResult = 'passed';
  } catch (error) {
    document.body.dataset.testResult = error.message;
  }
});
</script>
"""


@pytest.mark.parametrize("width", [390, 1280])
def test_catalog_roles_and_visualizers_in_chromium(tmp_path: Path, width: int):
    chrome = shutil.which("google-chrome") or shutil.which("chromium")
    if not chrome:
        pytest.skip("Chromium browser unavailable")
    out = tmp_path / "site"
    build_site.build(ROOT, site_dir=out, update_readme=False)
    page = out / "index.html"
    # The UI under test works offline. Stub the unrelated GitHub activity feed.
    source = page.read_text().replace("<head>", "<head><script>window.fetch = async () => Response.json([]);</script>", 1)
    page.write_text(source.replace("</body>", CHECK_UI + "</body>"))
    assert_browser_passes(chrome, tmp_path, page.as_uri(), width)


def assert_browser_passes(chrome, tmp_path, url, width=900):
    browser = subprocess.run(
        [chrome, "--headless", "--no-sandbox", "--disable-gpu", "--disable-background-networking",
         "--window-size=" + str(width) + ",850", "--user-data-dir=" + str(tmp_path / "chrome"),
         "--virtual-time-budget=2000", "--dump-dom", url],
        capture_output=True, text=True, check=True, timeout=30,
    )
    parsed = BrowserResult()
    parsed.feed(browser.stdout)
    assert parsed.result == "passed", parsed.result


def test_saved_theme_on_contributor_navigation(tmp_path: Path):
    chrome = shutil.which("google-chrome") or shutil.which("chromium")
    if not chrome:
        pytest.skip("Chromium browser unavailable")
    out = tmp_path / "site"
    build_site.build(ROOT, site_dir=out, update_readme=False)
    (out / "theme-trip.html").write_text("""
<body><iframe></iframe><script>
const frame = document.querySelector('iframe');
function navigate(action) {
  return new Promise(resolve => { frame.onload = resolve; action(); });
}
function doc() { return frame.contentDocument; }
(async () => {
  await navigate(() => frame.src = './');
  for (const theme of ['tokyo-night', 'solarized-light']) {
    const picker = doc().querySelector('#theme-select');
    doc().body.style.transition = 'none';
    picker.value = theme;
    picker.dispatchEvent(new Event('change'));
    const expected = getComputedStyle(doc().body).color;
    for (const destination of ['contributors/', 'queelius/', null, '../../problems/', '../../#paper-', null]) {
      if (destination === null) {
        await navigate(() => frame.contentWindow.location.reload());
      } else {
        const link = doc().querySelector('a[href^="' + destination + '"]');
        await navigate(() => link.click());
      }
      if (doc().documentElement.dataset.theme !== theme || getComputedStyle(doc().body).color !== expected) {
        throw Error(theme + ' lost at ' + doc().location.pathname);
      }
    }
    if (doc().querySelector('#theme-select').value !== theme) throw Error('picker reset on return');
  }
  document.body.dataset.testResult = 'passed';
})().catch(e => document.body.dataset.testResult = e.message);
</script></body>""")
    # localStorage needs one real origin for these distinct documents.
    handler = partial(SimpleHTTPRequestHandler, directory=out)
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        thread = Thread(target=server.serve_forever)
        thread.start()
        try:
            assert_browser_passes(chrome, tmp_path, f"http://127.0.0.1:{server.server_port}/theme-trip.html")
        finally:
            server.shutdown()
            thread.join()


CHECK_BIBTEX_UI = """
<script>
addEventListener('load', async () => {
  const check = (ok, why) => { if (!ok) throw new Error(why); };
  const pause = ms => new Promise(resolve => setTimeout(resolve, ms));
  try {
    const btn = document.querySelector('button[data-copy-target]');
    check(btn, 'missing Copy BibTeX button');
    const code = document.getElementById(btn.dataset.copyTarget);
    check(code && code.textContent.includes('@misc{'), 'missing BibTeX content');
    let clipboard;
    Object.defineProperty(navigator, 'clipboard', {
      value: {writeText: async text => { clipboard = text; }}
    });
    btn.click();
    await pause(5);
    check(clipboard === code.textContent, 'BibTeX clipboard copy mismatch');
    navigator.clipboard.writeText = async () => { throw Error('blocked'); };
    btn.click();
    await pause(5);
    const details = btn.closest('.cite-box').querySelector('details');
    check(details.open && getSelection().toString() === code.textContent, 'BibTeX manual selection fallback failed');
    getSelection().removeAllRanges();
    check(document.documentElement.scrollWidth <= window.innerWidth + 1,
          'overflow: ' + document.documentElement.scrollWidth + ' > ' + window.innerWidth);
    document.body.dataset.testResult = 'passed';
  } catch (error) {
    document.body.dataset.testResult = error.message;
  }
});
</script>
"""


@pytest.mark.parametrize("width", [390, 1280])
def test_problem_bibtex_copy_and_layout_in_chromium(tmp_path: Path, width: int):
    chrome = shutil.which("google-chrome") or shutil.which("chromium")
    if not chrome:
        pytest.skip("Chromium browser unavailable")
    out = tmp_path / "site"
    build_site.build(ROOT, site_dir=out, update_readme=False)
    page = out / "problems/turan-3graph-pattern-excess-k5-l26/index.html"
    source = page.read_text(encoding="utf-8")
    page.write_text(source.replace("</body>", CHECK_BIBTEX_UI + "</body>", 1), encoding="utf-8")
    assert_browser_passes(chrome, tmp_path, page.as_uri(), width)


CHECK_CONTRIBUTOR_UI = """
<script>
addEventListener('load', () => {
  const check = (ok, why) => { if (!ok) throw new Error(why); };
  try {
    check(!document.querySelector('button[data-copy-target]'), 'unexpected Copy BibTeX on contributor page');
    const chips = document.querySelectorAll('.chip:not(.chip-more)');
    check(chips.length <= 5, 'toolchain chips exceeded cap of 5: ' + chips.length);
    check(document.documentElement.scrollWidth <= window.innerWidth + 1,
          'overflow: ' + document.documentElement.scrollWidth + ' > ' + window.innerWidth);
    document.body.dataset.testResult = 'passed';
  } catch (error) {
    document.body.dataset.testResult = error.message;
  }
});
</script>
"""


@pytest.mark.parametrize("width", [390, 1280])
@pytest.mark.parametrize("rel_path", ["contributors/index.html", "contributors/queelius/index.html"])
def test_contributor_pages_layout_in_chromium(tmp_path: Path, width: int, rel_path: str):
    chrome = shutil.which("google-chrome") or shutil.which("chromium")
    if not chrome:
        pytest.skip("Chromium browser unavailable")
    out = tmp_path / "site"
    build_site.build(ROOT, site_dir=out, update_readme=False)
    page = out / rel_path
    source = page.read_text(encoding="utf-8")
    page.write_text(source.replace("</body>", CHECK_CONTRIBUTOR_UI + "</body>", 1), encoding="utf-8")
    assert_browser_passes(chrome, tmp_path, page.as_uri(), width)
