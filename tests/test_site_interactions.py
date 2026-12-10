"""Browser regressions for catalog navigation and the two interactive visualizers."""

from html.parser import HTMLParser
from pathlib import Path
import shutil
import subprocess
import sys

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

    const prompt = document.querySelector('#agent-prompt-code');
    const prompts = new Set();
    for (const mode of document.querySelectorAll('.agent-mode-btn')) {
      mode.click();
      prompts.add(prompt.textContent);
      check(document.querySelector('#copy-prompt-btn').dataset.copy === prompt.textContent, 'copy and shown prompt differ');
    }
    check(prompts.size === 4, 'missing role assignment');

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
    for (const id of ['network', 'witness-viz']) {
      const section = document.getElementById(id);
      check(section.scrollWidth <= section.clientWidth + 1, id + ' exceeds available width');
    }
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
    browser = subprocess.run(
        [chrome, "--headless", "--no-sandbox", "--disable-gpu", "--disable-background-networking",
         "--window-size=" + str(width) + ",850", "--user-data-dir=" + str(tmp_path / "chrome"),
         "--virtual-time-budget=2000", "--dump-dom", page.as_uri()],
        capture_output=True, text=True, check=True, timeout=30,
    )
    parsed = BrowserResult()
    parsed.feed(browser.stdout)
    assert parsed.result == "passed", parsed.result
