"""Prior work can be in a different version or about a different parameter set."""

from datetime import date
from io import BytesIO
import json
from pathlib import Path
import sys
from urllib.parse import parse_qs, urlsplit

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import scout_zenodo


@pytest.mark.parametrize(("page", "expected_next"), [(1, 2), (2, None)])
def test_search_keeps_versions_and_reports_exact_citations(tmp_path, monkeypatch, page, expected_next):
    doi = "10.5281/zenodo.25544649"
    for name, ref in [
        ("seven", {"sources": [{"url": f"https://doi.org/{doi}"}]}),
        ("nine", {"primary_doi": doi}),
    ]:
        folder = tmp_path / name
        folder.mkdir()
        (folder / "paper.json").write_text(json.dumps({"id": name, **ref}))
    hits = [
        {"id": rid, "created": "2026-12-22T21:37:59+00:00",
         "metadata": {"title": "Difference triangle sets", "publication_date": "2026-12-15",
                      "doi": f"10.5281/zenodo.{rid}", "creators": [{"name": "Pau Garcia-Milà"}]}}
        for rid in (25249402, 25544649)
    ]

    def respond(request, timeout):
        params = parse_qs(urlsplit(request.full_url).query)
        assert params["all_versions"] == ["true"]
        assert params["q"] == [
            'title:("difference triangle" OR "six-mark rulers") AND publication_date:[2026-12-01 TO 2026-12-26]'
        ]
        assert int(params["page"][0]) == page
        size = int(params["size"][0])
        return BytesIO(json.dumps({"hits": {"hits": hits, "total": size + 2}}).encode())

    monkeypatch.setattr(scout_zenodo, "urlopen", respond)
    result = scout_zenodo.scout(["difference triangle", "six-mark rulers"],
                                since=date(2026, 12, 1), until=date(2026, 12, 26), page=page, papers=tmp_path)
    assert result.next_page == expected_next
    first, second = result.candidates
    assert first.cited_by == ()
    assert second.cited_by == ("nine", "seven")
    assert second.created.startswith("2026-12-22")
    assert second.publication_date == "2026-12-15"


def test_server_error_is_not_an_empty_search(monkeypatch, tmp_path):
    monkeypatch.setattr(scout_zenodo, "urlopen", lambda request, timeout: BytesIO(b'{"status": 503}'))
    with pytest.raises(ValueError):
        scout_zenodo.scout(["sorting networks"], papers=tmp_path)
