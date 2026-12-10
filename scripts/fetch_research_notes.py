#!/usr/bin/env python3
"""Build public research-note feeds from the configured GitHub Discussions."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path
from tempfile import TemporaryDirectory

from contributor_pages import http_url
from validate import ID_RE


POST_FIELDS = "url createdAt author { login } bodyText bodyHTML"
COMMENT_FIELDS = f"{POST_FIELDS} isMinimized deletedAt"
REPLIES = f"""
  nodes {{ {COMMENT_FIELDS} replyTo {{ url }} }}
  pageInfo {{ hasNextPage endCursor }}
"""
DISCUSSION_QUERY = f"""
query ResearchNotes($number: Int!, $after: String) {{
  repository(owner: "beatarxiv", name: "beatarxiv") {{
    visibility
    discussion(number: $number) {{
      {POST_FIELDS}
      comments(first: 50, after: $after) {{
        nodes {{ id {COMMENT_FIELDS} replies(first: 25) {{ {REPLIES} }} }}
        pageInfo {{ hasNextPage endCursor }}
      }}
    }}
  }}
}}
"""
REPLIES_QUERY = f"""
query MoreReplies($id: ID!, $after: String!) {{
  node(id: $id) {{
    ... on DiscussionComment {{
      {COMMENT_FIELDS}
      replies(first: 50, after: $after) {{ {REPLIES} }}
    }}
  }}
}}
"""


def load_threads(path: Path) -> dict[str, int]:
    threads = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(threads, dict):
        raise ValueError("Research threads must be an object mapping benchmark IDs to discussion numbers.")
    for paper_id, number in threads.items():
        if not ID_RE.fullmatch(paper_id) or type(number) is not int or number <= 0:
            raise ValueError("Research threads require canonical benchmark IDs and positive integer discussion numbers.")
    if len(set(threads.values())) != len(threads):
        raise ValueError("Each research discussion belongs to one benchmark.")
    return threads


def github_query(document, variables):
    """gh uses the read-only GH_TOKEN in CI or the current gh login locally."""
    result = subprocess.run(
        ["gh", "api", "graphql", "--hostname", "github.com", "--input", "-"],
        input=json.dumps({"query": document, "variables": variables}), text=True,
        capture_output=True, timeout=60,
    )
    if result.returncode:
        raise RuntimeError("GitHub discussion request failed.")
    payload = json.loads(result.stdout)
    if payload.get("errors"):
        raise RuntimeError("GitHub returned an incomplete discussion response.")
    return payload["data"]


def next_cursor(connection, seen):
    info = connection["pageInfo"]
    if not info["hasNextPage"]:
        return None
    cursor = info["endCursor"]
    if not cursor or cursor in seen:
        raise ValueError("GitHub returned an invalid pagination cursor.")
    seen.add(cursor)
    return cursor


class SourceLinks(HTMLParser):
    """Extract plain link labels and safe destinations from GitHub's rendered body."""

    def __init__(self):
        super().__init__()
        self.links = {}
        self.href = None
        self.label = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.href = http_url(dict(attrs).get("href"))
            self.label = []
        elif tag == "img" and self.href:
            self.label.append(dict(attrs).get("alt") or "")

    def handle_data(self, data):
        if self.href:
            self.label.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self.href:
            label = " ".join("".join(self.label).split()) or self.href
            self.links.setdefault(self.href, {"url": self.href, "label": label})
            self.href = None


def note(post, kind, parent=None):
    if not post or post.get("isMinimized") or post.get("deletedAt"):
        return None
    text = post["bodyText"].strip()
    first, _, rest = text.partition("\n")
    role = first.removeprefix("Role: ").strip()
    if first.startswith("Role: ") and role in ("Solve", "Literature", "Scout", "Audit"):
        text = rest.strip()
    else:
        role = None
    sources = SourceLinks()
    sources.feed(post["bodyHTML"])
    sources.close()
    return {
        "author": (post["author"] or {}).get("login"), "kind": kind, "role": role,
        "created_at": post["createdAt"], "url": post["url"], "text": text,
        "reply_to": parent, "links": list(sources.links.values()),
    }


def comment_thread(comment, query):
    parent = note(comment, "note")
    if not parent:
        return []
    notes = [parent]
    seen = set()
    page = comment["replies"]
    while True:
        for reply in page["nodes"]:
            if reply:
                target = (reply.get("replyTo") or {}).get("url", parent["url"])
                if item := note(reply, "reply", target):
                    notes.append(item)
        cursor = next_cursor(page, seen)
        if not cursor:
            return notes
        current = query(REPLIES_QUERY, {"id": comment["id"], "after": cursor})["node"]
        if not note(current, "note"):
            # The parent disappeared or was moderated during pagination.
            return []
        page = current["replies"]


def collect_thread(number: int, query) -> dict:
    notes = {}
    seen = set()
    cursor = None
    while True:
        repository = query(DISCUSSION_QUERY, {"number": number, "after": cursor})["repository"]
        if not repository or repository["visibility"] != "PUBLIC":
            raise ValueError("Research notes require a public repository.")
        discussion = repository["discussion"]
        if not discussion:
            raise ValueError("Research discussion unavailable.")
        if opening := note(discussion, "opening"):
            notes[opening["url"]] = opening
        comments = discussion["comments"]
        for comment in comments["nodes"]:
            for entry in comment_thread(comment, query):
                notes[entry["url"]] = entry
        cursor = next_cursor(comments, seen)
        if not cursor:
            break
    # A reply can reference a moderated reply within a visible top-level thread.
    visible = {}
    for entry in sorted(notes.values(), key=lambda item: item["created_at"]):
        if entry["reply_to"] is None or entry["reply_to"] in visible:
            visible[entry["url"]] = entry
    # GitHub may have a public role-only or attachment-only parent. Its replies
    # keep their original permalink even if the parent has no text for this feed.
    displayed = [item for item in visible.values() if item["text"] or item["links"]]
    return {"discussion_number": number, "notes": displayed}


def remove_unregistered(directory, threads):
    for old in directory.glob("*.json"):
        if old.stem in threads or not ID_RE.fullmatch(old.stem) or old.is_symlink() or not old.is_file():
            continue
        try:
            data = json.loads(old.read_text(encoding="utf-8"))
        except (UnicodeError, json.JSONDecodeError):
            continue
        if (isinstance(data, dict) and type(data.get("discussion_number")) is int
                and data["discussion_number"] > 0 and isinstance(data.get("notes"), list)):
            old.unlink()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--threads", type=Path, default=Path("docs/research-threads.json"))
    parser.add_argument("--site-dir", type=Path, default=Path("site"))
    args = parser.parse_args(argv)
    threads = load_threads(args.threads)
    directory = args.site_dir / "research-notes"
    directory.mkdir(parents=True, exist_ok=True)
    remove_unregistered(directory, threads)
    success = True
    for paper_id, number in threads.items():
        dest = directory / f"{paper_id}.json"
        try:
            feed = collect_thread(number, github_query)
        except (KeyError, OSError, RuntimeError, ValueError, subprocess.TimeoutExpired):
            # A missing file tells the panel to direct readers to the live thread.
            dest.unlink(missing_ok=True)
            print(f"Research notes unavailable for {paper_id} (discussion #{number}).", file=sys.stderr)
            success = False
            continue
        with TemporaryDirectory(dir=directory) as staging:
            complete = Path(staging) / dest.name
            complete.write_text(json.dumps(feed, ensure_ascii=False) + "\n", encoding="utf-8")
            complete.replace(dest)
        print(f"{paper_id} public note count: {len(feed['notes'])}")
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
