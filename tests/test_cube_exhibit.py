"""Integration checks for the optional 12-cube exhibit."""
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

import pytest


ROOT = Path(__file__).resolve().parents[1]
ID = "grid-no-four-coplanar-3d-n12"
EXHIBIT = ROOT / "docs" / "exhibits" / f"{ID}.html"
PAPER = ROOT / "papers" / ID


def test_cube_exhibit_uses_pinned_construction_and_is_discovered(tmp_path):
    assert EXHIBIT.is_file(), "missing the optional cube exhibit"
    source = EXHIBIT.read_text(encoding="utf-8")
    data = re.search(r'<script id="paper-witness" type="application/json">(.*?)</script>', source, re.S)
    assert data, "missing the embedded published witness"
    assert json.loads(data[1]) == json.loads((PAPER / "data/baseline.json").read_text())
    witness = tmp_path / "witness.json"
    witness.write_text(data[1])
    result = subprocess.run(
        [sys.executable, "-I", "-O", str(PAPER / "verify.py"), str(witness)],
        capture_output=True, text=True, check=True, timeout=15,
    )
    assert json.loads(result.stdout)["metric_value"] == 31
    site = tmp_path / "site"
    subprocess.run(
        [sys.executable, str(ROOT / "scripts/build_site.py"), "--no-readme", "--site-dir", str(site)],
        capture_output=True, check=True, timeout=30,
    )
    assert (site / "exhibits" / EXHIBIT.name).read_text() == source
    problem = (site / "problems" / ID / "index.html").read_text()
    assert f'../../exhibits/{ID}.html' in problem
    for static_page in (problem, (site / "index.html").read_text()):
        assert 'function obstruction(p)' not in static_page
        assert f'<script src="../../exhibits/{ID}.html"' not in static_page


CHECK_UI = r"""
<script>
window.addEventListener('DOMContentLoaded', () => {
  const by = (id) => document.getElementById(id);
  const check = (p, reason) => { if (!p) throw Error(reason); };
  try {
    check(by('verdict').textContent.includes('31 valid points'), 'baseline not rendered');
    check(by('cube').querySelectorAll('circle').length === 31, 'cube not rendered');
    const cell = by('cells').querySelector('[data-cell="0"]');
    cell.focus();
    cell.dispatchEvent(new KeyboardEvent('keydown', {key:'ArrowRight', bubbles:true, cancelable:true}));
    check(document.activeElement.dataset.cell === '1', 'arrow navigation did not move focus');
    cell.click();
    check(by('verdict').textContent.includes('coplanar'), 'missing error on known coplanar addition');
    check(by('cube').querySelectorAll('circle.conflict').length === 4, 'four conflicts not shown');
    check(JSON.parse(by('witness').value).points.length === 32, 'candidate export does not match board');
    cell.click();
    check(by('verdict').textContent.includes('31 valid points'), 'removing a point must clear the conflict');
    by('slice').value = '1';
    by('slice').dispatchEvent(new Event('change'));
    check(by('cells').querySelector('[data-cell="15"]').getAttribute('aria-label') === 'x 3, y 1, z 1', 'slice not updated');
    by('clear').click();
    check(JSON.parse(by('witness').value).points.length === 0, 'clear did not reset points');
    by('restore').click();
    check(by('verdict').textContent.includes('31 valid points'), 'restore did not reload the baseline');
    check(document.documentElement.scrollWidth <= window.innerWidth + 1, 'page overflows at this viewport');
    document.body.dataset.cubeTest = 'passed';
  } catch (error) {
    document.body.dataset.cubeTest = error.message;
  }
});
</script>
"""


@pytest.mark.parametrize("width", [390, 1280])
def test_cube_editor_in_chromium(tmp_path, width):
    chrome = shutil.which("google-chrome") or shutil.which("chromium")
    if chrome is None or subprocess.run(
        [chrome, "--version"], capture_output=True, timeout=5
    ).returncode == 127:
        pytest.skip("Chromium browser unavailable")
    assert EXHIBIT.is_file(), "missing the optional cube exhibit"
    page = tmp_path / "exhibit.html"
    page.write_text(EXHIBIT.read_text().replace("</body>", CHECK_UI + "</body>"))
    browser = subprocess.run(
        [chrome, "--headless", "--no-sandbox", "--disable-gpu", "--disable-background-networking",
         f"--window-size={width},850", "--user-data-dir=" + str(tmp_path / "chrome"),
         "--force-device-scale-factor=1", "--virtual-time-budget=2000", "--dump-dom", page.as_uri()],
        capture_output=True, text=True, check=True, timeout=30,
    )
    result = re.search(r'data-cube-test="([^"]*)"', browser.stdout)
    assert result and result[1] == "passed", result[1] if result else "test script did not run"


def test_cube_editor_actions_in_node():
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node.js unavailable")
    source = EXHIBIT.read_text()
    data = re.search(r'<script id="paper-witness" type="application/json">(.*?)</script>', source, re.S)[1]
    js = re.search(r'<script>\s*(.*?)</script>', source, re.S)[1]
    harness = r"""
const assert = require('node:assert/strict');
const vm = require('node:vm');
const elements = new Map();
const make = () => ({
  children: [], attributes: {}, dataset: {}, value: '0', handlers: {},
  append(...items) { this.children.push(...items); },
  add(item) { this.append(item); },
  replaceChildren(...items) { this.children = items; },
  setAttribute(k,v) { this.attributes[k] = String(v); },
  addEventListener(k,f) { this.handlers[k] = f; },
  focus() { document.activeElement = this; }
});
const document = {
  getElementById(id) {
    if (!elements.has(id)) elements.set(id,make());
    return elements.get(id);
  },
  createElement: make, createElementNS: make
};
const by = id => document.getElementById(id);
by('paper-witness').textContent = process.argv[1];
vm.runInNewContext(process.argv[2], {document, Option:function(label,value){Object.assign(this,{label,value});}});
assert.match(by('verdict').textContent,/31 valid points/);
const board = by('cells');
const cell = board.children[0];
board.handlers.keydown({target:cell,key:'ArrowRight',preventDefault(){}});
assert.equal(document.activeElement,board.children[1]);
board.handlers.click({target:cell});
assert.match(by('verdict').textContent,/coplanar/);
assert.equal(by('cube').children[2].children.filter(n=>n.attributes.class==='conflict').length,4);
assert.equal(JSON.parse(by('witness').value).points.length,32);
board.handlers.click({target:cell});
assert.match(by('verdict').textContent,/31 valid points/);
by('slice').value = '1';
by('slice').handlers.change();
assert.equal(board.children[15].attributes['aria-label'],'x 3, y 1, z 1');
by('clear').handlers.click();
assert.equal(JSON.parse(by('witness').value).points.length,0);
by('restore').handlers.click();
assert.match(by('verdict').textContent,/31 valid points/);
"""
    subprocess.run([node, "-e", harness, data, js], check=True, timeout=10)
