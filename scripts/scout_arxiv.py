#!/usr/bin/env python3
"""Find recent bounds, search titles and abstracts, or check the catalog for arXiv revisions."""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import re
import sys
from typing import TypedDict
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

PAPERS = Path(__file__).resolve().parents[1] / "papers"
ATOM = "{http://www.w3.org/2005/Atom}"
SEARCH = "{http://a9.com/-/spec/opensearch/1.1/}"
BOUND_SIGNAL_RE = re.compile(
    r"\b((?:lower|upper|new|improved|tighter|best[- ]known) bounds?|bilinear ranks?|"
    r"covering sequences?|constant[- ]weight|schur numbers?|hales[- ]jewett|"
    r"van der waerden|ramsey numbers?|tensor ranks?|sorting networks?|improves? the bounds?)\b",
    re.IGNORECASE,
)
DEFAULT_CATEGORIES = ["math.CO", "cs.DS", "cs.SC", "cs.IT", "cs.CC"]
MAX_RESULTS = 30_000  # https://info.arxiv.org/help/api/user-manual.html#paging
ID = re.compile(r"(\d{4}\.\d{4,5}|[a-zA-Z.-]+/\d{7})(?:v([1-9]\d*))?")
Citations = dict[str, dict[str, int]]  # article -> benchmark -> highest explicit version, 0 if none


class Candidate(TypedDict):
    arxiv_id: str
    arxiv_url: str
    title: str
    authors: list[str]
    published_date: str
    updated_date: str
    category: str
    signals: list[str]
    summary: str
    cited_by: list[str]
    newer_than: dict[str, int]


@dataclass(frozen=True)
class Page:
    total: int
    scanned: int
    next_start: int | None
    truncated: bool
    missing: list[str]
    candidates: list[Candidate]


def citation_index(papers: Path) -> Citations:
    index: Citations = {}
    for path in papers.glob("*/paper.json"):
        paper = json.loads(path.read_text(encoding="utf-8"))
        benchmark = paper["id"]
        for ref in (paper, paper.get("source_attribution", {}), *paper.get("sources", []),
                    *paper.get("literature_records", [])):
            url = urlsplit(ref.get("url") or ref.get("source_url") or "")
            identifiers = [ref.get("arxiv_id")]
            if url.hostname in ("arxiv.org", "www.arxiv.org", "export.arxiv.org"):
                kind, _, tail = url.path.lstrip("/").partition("/")
                if kind in ("abs", "html", "pdf", "src"):
                    identifiers.append(tail.removesuffix(".pdf").split("/anc/")[0])
            for key in identifiers:
                if match := ID.fullmatch(key or ""):
                    versions = index.setdefault(match[1], {})
                    versions[benchmark] = max(versions.get(benchmark, 0), int(match[2] or 0))
    return index


def parse_arxiv_atom(xml_text: str | bytes, *, all_hits: bool = False,
                     citations: Citations | None = None) -> list[Candidate]:
    """Keep every topic or revision hit, even those lacking a bound phrase."""
    return parse_entries(ET.fromstring(xml_text), all_hits, citations or {})


def parse_entries(root: ET.Element, all_hits: bool, citations: Citations) -> list[Candidate]:
    if root.tag != ATOM + "feed":
        raise ValueError("Expected an arXiv Atom feed")
    results: list[Candidate] = []
    for entry in root.findall(ATOM + "entry"):
        raw_id = entry.findtext(ATOM + "id", "").strip()
        arxiv_id = raw_id.rsplit("/abs/", 1)[-1]
        title = " ".join(entry.findtext(ATOM + "title", "").split())
        summary = " ".join(entry.findtext(ATOM + "summary", "").split())
        match = ID.fullmatch(arxiv_id)
        if not match or not title:
            raise ValueError(f"Unexpected arXiv entry {raw_id!r} ({title[:100]})")
        signals = sorted({m[0].lower() for m in BOUND_SIGNAL_RE.finditer(f"{title} {summary}")})
        if not all_hits and not signals:
            continue
        refs = citations.get(match[1], {})
        version = int(match[2] or 0)
        category = entry.find(ATOM + "category")
        authors = [" ".join(a.findtext(ATOM + "name", "").split()) for a in entry.findall(ATOM + "author")]
        results.append(Candidate(
            arxiv_id=arxiv_id, arxiv_url=f"https://arxiv.org/abs/{arxiv_id}",
            title=title, authors=authors[:5], published_date=entry.findtext(ATOM + "published", "")[:10],
            updated_date=entry.findtext(ATOM + "updated", "")[:10],
            category=category.get("term", "unknown") if category is not None else "unknown",
            signals=signals, summary=summary[:360], cited_by=sorted(refs),
            newer_than={name: v for name, v in sorted(refs.items()) if 0 < v < version},
        ))
    return results


def scout(*, categories: list[str] | None = None, topic: list[str] | None = None,
          updates: bool = False, start: int = 0, max_results: int = 25, papers: Path = PAPERS) -> Page:
    """Fetch one raw page. For revisions, page over sorted local ids, not API response order."""
    if not 1 <= max_results <= 2000 or start < 0:
        raise ValueError("Use a nonnegative start and a page size from 1 to 2000")
    citations = citation_index(papers)
    params: dict[str, str | int]
    if updates:
        if categories or topic:
            raise ValueError("Use --updates alone or with paging flags")
        pins = sorted(key for key, refs in citations.items() if any(refs.values()))
        batch = pins[start:start + min(100, max_results)]  # keep GET URLs short
        if not batch:
            return Page(len(pins), 0, None, False, [], [])
        params = {"id_list": ",".join(batch), "max_results": len(batch)}
    else:
        if start >= MAX_RESULTS:
            raise ValueError("Refine the query to stay within arXiv's 30,000 result limit")
        parts = []
        if categories or not topic:
            cats = categories or DEFAULT_CATEGORIES
            if any(not re.fullmatch(r"[A-Za-z-]+(?:\.[A-Za-z]+)?", c) for c in cats):
                raise ValueError("Invalid arXiv category")
            parts.append("(" + " OR ".join(f"cat:{c}" for c in cats) + ")")
        if topic:
            phrases = [" ".join(p.split()) for p in topic]
            if any(not p or '"' in p or "\\" in p for p in phrases):
                raise ValueError("Use plain phrases without quotes or backslashes")
            terms = (f'{field}:"{p}"' for p in phrases for field in ("ti", "abs"))
            parts.append("(" + " OR ".join(terms) + ")")
        params = {"search_query": " AND ".join(parts), "start": start,
                  "max_results": min(max_results, MAX_RESULTS - start),
                  "sortBy": "submittedDate", "sortOrder": "descending"}

    request = Request("https://export.arxiv.org/api/query?" + urlencode(params),
                      headers={"User-Agent": "beatarxiv-scout/1.0 (+https://beatarxiv.org)"})
    with urlopen(request, timeout=60) as response:
        root = ET.fromstring(response.read())
    hits = parse_entries(root, updates or bool(topic), citations)
    if updates:
        received = {hit["arxiv_id"].rpartition("v")[0] for hit in hits}
        if len(received) != len(hits) or not received.issubset(batch):
            raise ValueError("Unexpected or unversioned arXiv revision")
        end = start + len(batch)
        return Page(len(pins), len(hits), end if end < len(pins) else None, False,
                    sorted(set(batch) - received), [hit for hit in hits if hit["newer_than"]])

    total = int(root.findtext(SEARCH + "totalResults", "-1"))
    scanned = len(root.findall(ATOM + "entry"))
    offset = int(root.findtext(SEARCH + "startIndex", "-1"))
    if total < 0 or offset != start or (start < total and not scanned):
        raise ValueError("Missing or inconsistent arXiv page")
    end = start + scanned
    return Page(total, scanned, end if end < min(total, MAX_RESULTS) else None, total > MAX_RESULTS, [], hits)


def fetch_arxiv_candidates(categories: list[str], max_results: int = 25) -> list[Candidate]:
    return scout(categories=categories, max_results=max_results).candidates


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--categories", nargs="+", help="Restrict to any of these arXiv categories")
    parser.add_argument("--topic", nargs="+", help="Search titles and abstracts for any of these phrases")
    parser.add_argument("--updates", action="store_true", help="Check explicitly versioned local references")
    parser.add_argument("--start", type=int, default=0, help="Zero-based offset before filtering")
    parser.add_argument("--max-results", type=int, default=25, help="Raw page size (updates cap each batch at 100)")
    args = parser.parse_args(argv)
    try:
        page = scout(**vars(args))
    except (OSError, ValueError, ET.ParseError) as exc:
        print(f"arXiv search failed: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({"count": len(page.candidates), **asdict(page)}, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
