"""Offline tests for the static GitHub Discussions feed."""

import json
from collections import deque
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import fetch_research_notes as feed


URL = "https://github.com/beatarxiv/beatarxiv/discussions/42"


def page(nodes, cursor=None):
    return {"nodes": nodes, "pageInfo": {"hasNextPage": cursor is not None, "endCursor": cursor}}


def comment(number, body, *, replies=(), parent=None, **fields):
    return {
        "id": f"C{number}", "url": f"{URL}#discussioncomment-{number}",
        "bodyText": body, "bodyHTML": "", "createdAt": "2026-10-01T13:54:21Z",
        "author": {"login": "tester"}, "isMinimized": False, "deletedAt": None,
        "replies": page(replies), "replyTo": {"url": parent} if parent else None, **fields,
    }


def discussion(comments, *, visibility="PUBLIC"):
    return {
        "repository": {"visibility": visibility, "discussion": {
            "url": URL, "createdAt": "2026-10-01T12:00:00Z", "author": None,
            "bodyText": "Opening question", "bodyHTML": "", "comments": comments,
        }}
    }


def test_collect_paginates_comments_and_replies_and_preserves_actual_credit():
    parent = comment(1, "Role: Audit\n\nA plain observation. <code>text</code>")
    parent["replies"] = page([comment(2, "Role: Scout\nRead the source.", parent=parent["url"])], "r2")
    reply = comment(3, "A separate suggestion.", parent=parent["url"], author=None)
    responses = deque([
        discussion(page([parent], "c2")),
        {"node": dict(parent, replies=page([reply]))},
        discussion(page([comment(4, "Role: Unknown\nUnclassified", author={"login": "someone"})])),
    ])
    variables = []

    def query(document, values):
        variables.append(values)
        return responses.popleft()

    result = feed.collect_thread(42, query)
    assert not responses
    assert [v.get("after") for v in variables] == [None, "r2", "c2"]
    assert result["discussion_number"] == 42
    opening, note, first_reply, second_reply, unclassified = result["notes"]
    assert opening["kind"] == "opening" and opening["author"] is None
    assert note == {
        "author": "tester", "kind": "note", "role": "Audit",
        "created_at": "2026-10-01T13:54:21Z", "url": parent["url"],
        "text": "A plain observation. <code>text</code>", "reply_to": None, "links": [],
    }
    assert first_reply["kind"] == "reply" and first_reply["role"] == "Scout"
    assert second_reply["author"] is None and second_reply["reply_to"] == parent["url"]
    assert unclassified["role"] is None and unclassified["text"].startswith("Role: Unknown")


def test_moderation_hides_descendants_but_an_empty_visible_parent_keeps_replies():
    hidden = comment(1, "hidden parent", replies=[comment(11, "reply to hidden")], isMinimized=True)
    deleted = comment(2, "deleted parent", replies=[comment(22, "reply to deleted")], deletedAt="2026-11-01")
    empty = comment(3, "Role: Solve", replies=[comment(33, "reply to empty")])
    visible = comment(4, "okay")
    visible["replies"] = page([
        comment(44, "hidden", isMinimized=True), comment(45, "deleted", deletedAt="2026-11-01"),
        None, comment(46, "visible reply", parent=visible["url"]),
    ])
    notes = feed.collect_thread(42, lambda *_: discussion(page([hidden, deleted, empty, None, visible])))["notes"]
    assert [row["text"] for row in notes] == ["Opening question", "reply to empty", "okay", "visible reply"]
    assert notes[1]["reply_to"] == empty["url"]


@pytest.mark.parametrize("config", [[], {"../escape": 1}, {"abc": True}, {"abc": 0}, {"abc": -3},
                                    {"abc": 1, "def": 1}])
def test_load_threads_rejects_invalid_config(tmp_path, config):
    path = tmp_path / "research-threads.json"
    path.write_text(json.dumps(config))
    with pytest.raises(ValueError):
        feed.load_threads(path)


def test_private_thread_is_never_published():
    with pytest.raises(ValueError, match="public"):
        feed.collect_thread(42, lambda *_: discussion(page([]), visibility="PRIVATE"))


def test_write_complete_feed_or_no_partial_cache(tmp_path, monkeypatch):
    config = tmp_path / "threads.json"
    config.write_text('{"example-1": 42}')
    args = ["--threads", str(config), "--site-dir", str(tmp_path / "site")]
    output = tmp_path / "site" / "research-notes" / "example-1.json"
    monkeypatch.setattr(feed, "github_query", lambda *_: discussion(page([])))
    assert feed.main(args) == 0
    assert json.loads(output.read_text())["notes"][0]["text"] == "Opening question"

    def interrupted(query, variables):
        if variables["after"] is None:
            return discussion(page([comment(1, "partial data")], "c2"))
        raise RuntimeError("upstream unavailable")

    monkeypatch.setattr(feed, "github_query", interrupted)
    assert feed.main(args) == 1
    assert not output.exists()


def test_ignores_orphaned_replies_and_moderation_during_pagination():
    original = comment(1, "changed while loading")
    original["replies"] = page([comment(10, "also hidden")], "more")
    second = comment(2, "unaffected")
    second["replies"] = page([
        comment(20, "minimized", isMinimized=True),
        comment(21, "orphan", parent=f"{URL}#discussioncomment-20"),
    ])
    responses = iter([discussion(page([original, second])), {"node": dict(original, isMinimized=True)}])
    notes = feed.collect_thread(42, lambda *_: next(responses))["notes"]
    assert [r["text"] for r in notes] == ["Opening question", "unaffected"]


def test_invalid_pagination_does_not_loop():
    with pytest.raises(ValueError, match="cursor"):
        feed.collect_thread(42, lambda *_: discussion(page([], "again")))


def test_no_discussion_is_different_from_an_empty_thread():
    with pytest.raises(ValueError, match="unavailable"):
        feed.collect_thread(42, lambda *_: {"repository": {"visibility": "PUBLIC", "discussion": None}})
    empty = discussion(page([]))
    empty["repository"]["discussion"]["bodyText"] = ""
    assert feed.collect_thread(42, lambda *_: empty) == {"discussion_number": 42, "notes": []}


def test_transport_uses_fixed_github_host_and_rejects_partial_graphql_data(monkeypatch):
    from subprocess import CompletedProcess

    response = {"data": {"ok": True}}

    def run(command, *, input, **kwargs):
        assert command == ["gh", "api", "graphql", "--hostname", "github.com", "--input", "-"]
        assert json.loads(input) == {"query": "query Test", "variables": {"number": 42}}
        return CompletedProcess(command, 0, stdout=json.dumps(response))

    monkeypatch.setattr(feed.subprocess, "run", run)
    assert feed.github_query("query Test", {"number": 42}) == {"ok": True}
    response["errors"] = [{"message": "partial data"}]
    with pytest.raises(RuntimeError, match="incomplete"):
        feed.github_query("query Test", {"number": 42})
    monkeypatch.setattr(feed.subprocess, "run", lambda *a, **kw: CompletedProcess([], 1))
    with pytest.raises(RuntimeError, match="request failed"):
        feed.github_query("query Test", {"number": 42})

def test_source_links_are_plain_safe_and_deduplicated_in_order():
    html = """
    <p><a href="https://example.org/witness?q=1&amp;n=2"><b>Replay</b> &amp; check</a>
    <a href="javascript:alert(1)">blocked</a><a href="/relative">relative</a>
    <a href="https://user:pass@example.org/private">credentials</a>
    <a href="https://example.org/witness?q=1&amp;n=2">duplicate</a>
    <a href="http://example.org/paper"><img alt="Original paper"></a></p>
    """
    data = discussion(page([]))
    post = data["repository"]["discussion"]
    post["bodyHTML"] = html
    entry = feed.collect_thread(42, lambda *_: data)["notes"][0]
    assert entry["text"] == "Opening question"
    assert "bodyHTML" not in entry
    assert entry["links"] == [
        {"label": "Replay & check", "url": "https://example.org/witness?q=1&n=2"},
        {"label": "Original paper", "url": "http://example.org/paper"},
    ]


def test_rebuild_removes_only_unregistered_feed_files(tmp_path, monkeypatch):
    config = tmp_path / "threads.json"
    config.write_text('{"current-1": 42}')
    directory = tmp_path / "site" / "research-notes"
    directory.mkdir(parents=True)
    for name in ("unrelated.json", "other.info.json", "README.md"):
        (directory / name).write_text("{}")
    (directory / "former-1.json").write_text('{"discussion_number":1,"notes":[]}')
    (directory / "broken.json").write_text('not JSON')
    (directory / "extra-dir.json").mkdir()
    monkeypatch.setattr(feed, "github_query", lambda *_: discussion(page([])))
    assert feed.main(["--threads", str(config), "--site-dir", str(directory.parent)]) == 0
    assert {p.name for p in directory.iterdir()} == {
        "current-1.json", "unrelated.json", "broken.json", "other.info.json", "README.md", "extra-dir.json",
    }
