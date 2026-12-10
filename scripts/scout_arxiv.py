#!/usr/bin/env python3
"""Scout recent arXiv preprints with explicit lower/upper bound candidates.

Pure Python standard library only. Queries export.arxiv.org Atom API and filters
abstracts containing bound-improvement signals (lower bound, upper bound, bilinear
rank, covering sequence, constant-weight code, Ramsey/Schur number, etc.).
"""

from __future__ import annotations

import argparse
import json
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from typing import Any

ATOM_NS = {"atom": "http://www.w3.org/2005/Atom"}
BOUND_SIGNAL_RE = re.compile(
    r"\b(lower bound|upper bound|bilinear rank|covering sequence|constant[- ]weight|"
    r"schur number|hales[- ]jewett|van der waerden|ramsey number|tensor rank|"
    r"sorting network|improves? the bound|new bound)\b",
    re.IGNORECASE,
)
DEFAULT_CATEGORIES = ["math.CO", "cs.DS", "cs.SC", "cs.IT", "cs.CC"]


def parse_arxiv_atom(xml_text: str) -> list[dict[str, Any]]:
    """Parse arXiv Atom XML into candidate benchmark records with bound signals."""
    root = ET.fromstring(xml_text)
    results: list[dict[str, Any]] = []
    for entry in root.findall("atom:entry", ATOM_NS):
        raw_id = (entry.findtext("atom:id", default="", namespaces=ATOM_NS) or "").strip()
        arxiv_id = raw_id.rsplit("/abs/", 1)[-1] if "/abs/" in raw_id else raw_id
        title = " ".join((entry.findtext("atom:title", default="", namespaces=ATOM_NS) or "").split())
        summary = " ".join((entry.findtext("atom:summary", default="", namespaces=ATOM_NS) or "").split())
        published = (entry.findtext("atom:published", default="", namespaces=ATOM_NS) or "")[:10]
        authors = [
            " ".join((a.findtext("atom:name", default="", namespaces=ATOM_NS) or "").split())
            for a in entry.findall("atom:author", ATOM_NS)
        ]
        cats = [c.attrib.get("term", "") for c in entry.findall("atom:category", ATOM_NS) if c.attrib.get("term")]
        signals = sorted({m.group(0).lower() for m in BOUND_SIGNAL_RE.finditer(f"{title} {summary}")})
        if not signals:
            continue
        results.append(
            {
                "arxiv_id": arxiv_id,
                "arxiv_url": f"https://arxiv.org/abs/{arxiv_id}",
                "title": title,
                "authors": authors[:5],
                "published_date": published,
                "category": cats[0] if cats else "unknown",
                "signals": signals,
                "summary": summary[:360],
            }
        )
    return results


def fetch_arxiv_candidates(categories: list[str], max_results: int = 25) -> list[dict[str, Any]]:
    cat_query = " OR ".join(f"cat:{c}" for c in categories)
    params = urllib.parse.urlencode(
        {
            "search_query": f"({cat_query})",
            "start": 0,
            "max_results": max_results,
            "sortBy": "submittedDate",
            "sortOrder": "descending",
        }
    )
    url = f"https://export.arxiv.org/api/query?{params}"
    req = urllib.request.Request(url, headers={"User-Agent": "beatarxiv-scout/1.0 (+https://beatarxiv.org)"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        xml_text = resp.read().decode("utf-8")
    return parse_arxiv_atom(xml_text)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--categories", nargs="+", default=DEFAULT_CATEGORIES)
    parser.add_argument("--max-results", type=int, default=25)
    args = parser.parse_args(argv)
    hits = fetch_arxiv_candidates(args.categories, max_results=args.max_results)
    print(json.dumps({"count": len(hits), "candidates": hits}, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
