"""A page of papers can yield no signals, and a revised paper can cover several targets."""

from io import BytesIO
import json
from pathlib import Path
import sys
from urllib.parse import parse_qs, urlsplit
from xml.etree import ElementTree as ET

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import scout_arxiv


def feed(monkeypatch, entries, *, total=1, start=0):
    root = ET.Element("feed", xmlns="http://www.w3.org/2005/Atom")
    search = "{http://a9.com/-/spec/opensearch/1.1/}"
    ET.SubElement(root, search + "totalResults").text = str(total)
    ET.SubElement(root, search + "startIndex").text = str(start)
    for key, title in entries:
        entry = ET.SubElement(root, "entry")
        ET.SubElement(entry, "id").text = f"https://arxiv.org/abs/{key}"
        ET.SubElement(entry, "title").text = title
        ET.SubElement(entry, "updated").text = "2026-12-08T10:50:41Z"
    params = {}

    def respond(request, timeout):
        params.update(parse_qs(urlsplit(request.full_url).query))
        return BytesIO(ET.tostring(root))

    monkeypatch.setattr(scout_arxiv, "urlopen", respond)
    return params


def test_topic_keeps_papers_without_magic_words(monkeypatch, tmp_path):
    params = feed(monkeypatch, [("2612.12915v1", "Partitioning hexagons into convex polyiamonds")])
    page = scout_arxiv.scout(topic=["convex polyiamonds"], papers=tmp_path)
    assert params["search_query"] == ['(ti:"convex polyiamonds" OR abs:"convex polyiamonds")']
    hit, = page.candidates
    assert hit["signals"] == []
    assert hit["updated_date"] == "2026-12-08"


def test_filtered_page_can_be_empty_before_the_end(monkeypatch, tmp_path):
    feed(monkeypatch, [("2612.00002v1", "An unrelated survey")], total=4, start=2)
    page = scout_arxiv.scout(start=2, max_results=1, papers=tmp_path)
    assert page.candidates == []
    assert page.scanned == 1 and page.next_start == 3


def test_revisions_compare_the_latest_pin_per_benchmark(monkeypatch, tmp_path):
    for name, ref in [
        ("older", {"arxiv_id": "2001.00001v2", "sources": [{"arxiv_id": "2001.00001"}]}),
        ("current", {"arxiv_id": "2001.00001v9", "sources": [{"url": "https://arxiv.org/pdf/2001.00001v10.pdf#page=4"}]}),
        ("unknown", {"arxiv_id": "2001.00001"}),
        ("missing", {"sources": [{"arxiv_id": "2001.00002v1"}]}),
        ("later", {"arxiv_id": "2001.00003v1"}),
    ]:
        directory = tmp_path / name
        directory.mkdir()
        (directory / "paper.json").write_text(json.dumps({"id": name, **ref}))

    params = feed(monkeypatch, [("2001.00001v10", "A dissection")])
    page = scout_arxiv.scout(updates=True, max_results=2, papers=tmp_path)
    assert params["id_list"] == ["2001.00001,2001.00002"]
    assert page.total == 3 and page.next_start == 2
    assert page.missing == ["2001.00002"]
    hit, = page.candidates
    assert hit["cited_by"] == ["current", "older", "unknown"]
    assert hit["newer_than"] == {"older": 2}


def test_api_error_entry_cannot_masquerade_as_empty_search(monkeypatch, tmp_path):
    feed(monkeypatch, [("api/errors#incorrect_id_format", "Error")])
    with pytest.raises(ValueError):
        scout_arxiv.scout(papers=tmp_path)
