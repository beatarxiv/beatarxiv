#!/usr/bin/env python3
"""Search Zenodo titles for prior work and new benchmarks, including earlier versions."""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
from datetime import date
import json
from pathlib import Path
import sys
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

PAPERS = Path(__file__).resolve().parents[1] / "papers"
PAGE_SIZE = 25


@dataclass(frozen=True)
class Candidate:
    title: str
    authors: tuple[str, ...]
    url: str
    doi: str | None
    publication_date: str
    created: str
    cited_by: tuple[str, ...]


@dataclass(frozen=True)
class Page:
    total: int
    next_page: int | None
    candidates: tuple[Candidate, ...]


def citation_index(papers: Path) -> dict[str, set[str]]:
    """Index exact DOI references in the checkout. One paper can supply many problems."""
    index: dict[str, set[str]] = {}
    for path in papers.glob("*/paper.json"):
        paper = json.loads(path.read_text(encoding="utf-8"))
        refs = [paper.get("source_attribution", {}), *paper.get("sources", []),
                *paper.get("literature_records", [])]
        keys = [paper.get("primary_doi")]
        for ref in refs:
            keys.append(ref.get("doi"))
            url = urlsplit(ref.get("url") or ref.get("source_url") or "")
            if url.hostname in ("doi.org", "dx.doi.org"):
                keys.append(url.path.lstrip("/"))
        for key in keys:
            if key:
                index.setdefault(key.strip().casefold(), set()).add(paper["id"])
    return index


def candidate(hit: object, citations: dict[str, set[str]]) -> Candidate:
    match hit:
        case {"id": int(rid), "created": str(created),
              "metadata": {"title": str(title), "publication_date": str(published)} as metadata} if rid > 0 and type(rid) is int:
            doi = hit.get("doi") or metadata.get("doi")
            if doi is not None and not isinstance(doi, str):
                raise ValueError("Unexpected Zenodo DOI")
            cited = citations.get((doi or "").strip().casefold(), set())
            creators = metadata.get("creators", [])
            if not isinstance(creators, list):
                raise ValueError("Unexpected Zenodo creator list")
            authors = tuple(person["name"] for person in creators
                            if isinstance(person, dict) and isinstance(person.get("name"), str))
            return Candidate(" ".join(title.split()), authors, f"https://zenodo.org/records/{rid}",
                             doi, published, created, tuple(sorted(cited)))
        case _:
            raise ValueError("Incomplete Zenodo record")


def scout(phrases: list[str], *, since: date | None = None, until: date | None = None,
          page: int = 1, papers: Path = PAPERS) -> Page:
    """Fetch one page. Preserve different DOIs and already cited papers as leads."""
    if page < 1 or (since and until and since > until):
        raise ValueError("Check the page number and date range")
    if not phrases or any(not p.strip() or '"' in p or '\\' in p for p in phrases):
        raise ValueError("Use plain title phrases without quotes or backslashes")
    normalized = [" ".join(p.split()) for p in phrases]
    terms = " OR ".join(f'"{term}"' for term in normalized)
    query = f"title:({terms})"
    if since or until:
        query += f" AND publication_date:[{since or '*'} TO {until or '*'}]"
    params = urlencode({"q": query, "page": page, "size": PAGE_SIZE,
                        "sort": "bestmatch", "all_versions": "true"})
    request = Request("https://zenodo.org/api/records?" + params,
                      headers={"User-Agent": "beatarxiv-scout/1.0 (+https://beatarxiv.org)"})
    with urlopen(request, timeout=45) as response:
        payload = json.load(response)
    match payload:
        case {"hits": {"total": int(total), "hits": list(hits)}} if type(total) is int and total >= 0:
            citations = citation_index(papers)
            found = tuple(candidate(hit, citations) for hit in hits)
            more = page * PAGE_SIZE < total
            return Page(total, page + 1 if more else None, found)
        case _:
            raise ValueError("Unexpected Zenodo search response")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phrases", nargs="+", help="One or more title phrases, combined with OR")
    parser.add_argument("--since", type=date.fromisoformat, help="First publication date (YYYY-MM-DD)")
    parser.add_argument("--until", type=date.fromisoformat, help="Last publication date (YYYY-MM-DD)")
    parser.add_argument("--page", type=int, default=1)
    args = parser.parse_args(argv)
    try:
        result = scout(args.phrases, since=args.since, until=args.until, page=args.page)
    except (OSError, ValueError) as exc:
        print(f"Zenodo search failed: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(asdict(result), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
