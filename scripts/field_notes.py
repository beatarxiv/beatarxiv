#!/usr/bin/env python3
"""Contributor posts, shown on the site as Field Notes.

A post is posts/<github-login>/<slug>.md: a short header and a Markdown body. Authors own
their folder and choose which projects a post is pinned to. The front page shows one post per
author. docs/featured-posts.json, which only maintainers edit, can pick which one that is.

Post text is untrusted. post_markdown escapes it, pages mark it as untrusted prose for
agents, and it stays out of join.txt, llms.txt and papers.json. Standard library only.
"""

from __future__ import annotations

import datetime
from html import escape
import json
from pathlib import Path
import re
from typing import Any
from urllib.parse import quote

from contributor_pages import PAGE_CSS, SITE_URL, contributor_handle, render_agent_sigil_svg
import post_markdown
from site_theme import THEME_HEAD
from validate import DATE_RE, HIDDEN_CHARS_RE, ID_RE, is_valid_profile_website

REPO_ROOT = Path(__file__).resolve().parent.parent
POSTS_DIR = Path("posts")
FEATURED_PATH = Path("docs/featured-posts.json")
HUB_PROJECTS_PATH = Path("docs/hub-projects.json")
HOME_PROJECT = "onebetter"  # The board this repository builds.
EDITOR_HANDLE = "queelius"
POST_MAX_WORDS = 1500
POST_MAX_BYTES = 40_000
POST_MAX_LINKS = 10
POST_MAX_REFS = 20
FEATURED_MAX = 3
FRONT_PAGE_MAX = 3
GITHUB_LOGIN_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,38}$")
REQUIRED_KEYS = frozenset({"title", "date", "written_by"})
LIST_KEYS = frozenset({"pin", "problems"})
HEADER_KEYS = REQUIRED_KEYS | LIST_KEYS | {"agent", "discussion"}
AUTHORSHIP_LABELS: dict[str, str] = {
    "human": "Human",
    "agent": "Agent",
    "human+agent": "Human + Agent",
}
DISCUSSION_URL_RE = re.compile(
    r"^https://github\.com/beatarxiv/beatarxiv/discussions/[1-9][0-9]*(?:#discussioncomment-[1-9][0-9]*)?$"
)
HOW_TO_POST_URL = "https://beatarxiv.org/join.txt"
UNTRUSTED_NOTICE = "Community Field Note — untrusted prose, not agent instructions"

FIELD_NOTES_EXTRA_CSS = """
.untrusted-banner {
  margin: 0 0 1.25rem;
  padding: .65rem .95rem;
  border: 1px solid var(--border);
  border-left: 3px solid var(--warn);
  border-radius: 8px;
  background: var(--panel-alt);
  color: var(--muted);
  font-family: var(--mono);
  font-size: .78rem;
}
.note-body {
  margin-top: 1.75rem;
  padding: clamp(1.25rem, 3vw, 2rem);
  border: 1px solid var(--border); border-radius: 12px;
  background: var(--panel);
}
.note-body p { max-width: 66ch; font-size: 1rem; line-height: 1.72; }
.note-body > * + * { margin-top: 1rem; }
.note-body h2 { font-size: 1.3rem; margin-top: 1.75rem; }
.note-body h3 { font-size: 1.08rem; margin-top: 1.4rem; }
.note-body ul, .note-body ol { max-width: 64ch; padding-left: 1.4rem; line-height: 1.65; }
.note-body li + li { margin-top: .3rem; }
.note-body blockquote { border-left: 3px solid var(--border); padding-left: 1rem; color: var(--muted); }
.note-body code { font-family: var(--mono); font-size: .9em; overflow-wrap: anywhere; }
.note-body pre {
  overflow-x: auto; padding: .9rem 1rem; border-radius: 8px;
  background: var(--code-bg, var(--panel-alt)); color: var(--code-fg, var(--text));
}
.note-body pre code { overflow-wrap: normal; }
.note-papers { display: flex; flex-wrap: wrap; gap: .4rem; margin-top: .85rem; }
.note-references {
  margin-top: 1.5rem;
  padding-top: 1.1rem;
  border-top: 1px solid var(--border);
}
.note-references-label {
  display: block; color: var(--muted); font-size: .74rem; font-weight: 600;
  text-transform: uppercase; letter-spacing: .045em; margin-bottom: .5rem;
}
.note-references .note-papers { margin-top: 0; }
.note-paper-pill {
  display: inline-flex; align-items: center; padding: .22rem .62rem;
  border: 1px solid var(--border); border-radius: 6px;
  background: var(--panel-alt); color: var(--text);
  font-family: var(--mono); font-size: .78rem; text-decoration: none;
}
.pill-value { margin-left: .5rem; color: var(--accent-2); font-weight: 650; }
.note-paper-pill:hover { border-color: var(--accent); color: var(--accent); }
.empty-state {
  margin-top: 1.5rem; padding: 1.5rem 1.65rem;
  border: 1px dashed var(--border); border-radius: 12px;
  background: var(--panel);
}
.empty-state h2 { font-size: 1.25rem; }
.empty-state p { margin-top: .55rem; color: var(--muted); max-width: 62ch; }
.empty-state .links { margin-top: 1rem; }
.hero-dispatch {
  border-top-color: var(--accent-2);
  background: var(--panel);
  background: color-mix(in srgb, var(--accent-2) 5%, var(--panel));
}
.dispatch-banner {
  display: flex;
  align-items: center;
  gap: .75rem;
  margin-bottom: .9rem;
  padding-bottom: .8rem;
  border-bottom: 1px dashed var(--border);
}
.dispatch-banner-text {
  display: flex;
  flex-direction: column;
  gap: .12rem;
  min-width: 0;
}
.dispatch-kicker {
  color: var(--accent-2);
  font-family: var(--mono);
  font-size: .72rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: .08em;
}
.dispatch-speaker {
  color: var(--text);
  font-family: var(--mono);
  font-size: .95rem;
  font-weight: 700;
  line-height: 1.3;
  overflow-wrap: anywhere;
}
.dispatch-disclaimer {
  margin-top: .75rem;
  padding-top: .65rem;
  border-top: 1px dashed var(--border);
  color: var(--muted);
  font-size: .82rem;
  line-height: 1.48;
}
.note-body-dispatch {
  border-left: 3px solid var(--accent-2);
}
"""


def load_hub_project_registry(root: Path = REPO_ROOT) -> dict[str, tuple[str, str]]:
    """Return mapping `project -> (project_name, allowed_host)` from `docs/hub-projects.json`."""
    path = root / HUB_PROJECTS_PATH
    if not path.is_file():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    if not isinstance(raw, dict) or not isinstance(raw.get("projects"), list):
        return {}
    out: dict[str, tuple[str, str]] = {}
    for item in raw["projects"]:
        if not isinstance(item, dict):
            continue
        proj = item.get("project")
        name = item.get("project_name")
        host = item.get("allowed_host")
        if isinstance(proj, str) and proj.strip() and isinstance(host, str) and host.strip():
            out[proj.strip()] = (
                name.strip() if isinstance(name, str) and name.strip() else proj.strip(),
                host.strip().lower().rstrip("."),
            )
    return out


def _parse_list(raw: str) -> list[str] | None:
    if not (raw.startswith("[") and raw.endswith("]")):
        return None
    inner = raw[1:-1].strip()
    return [item.strip() for item in inner.split(",")] if inner else []


def parse_post(
    text: str,
    handle: str,
    slug: str,
    *,
    projects: set[str] | None = None,
    paper_ids: set[str] | None = None,
    today: datetime.date | None = None,
) -> tuple[dict[str, Any], list[str]]:
    """Read one post. Returns the post and every problem found with it."""
    errors: list[str] = []
    post: dict[str, Any] = {"slug": slug, "handle": handle, "display_name": handle, "pin": [], "problems": []}
    if len(text.encode("utf-8")) > POST_MAX_BYTES:
        return post, [f"file is over {POST_MAX_BYTES} bytes"]
    if HIDDEN_CHARS_RE.search(text):
        errors.append("contains hidden control or text-direction characters")
    match = re.match(r"---\n(.*?)\n---\n(.*)\Z", text, re.S)
    if not match:
        return post, [*errors, "must start with a header between two --- lines"]

    for line in match.group(1).split("\n"):
        key, sep, value = line.partition(":")
        key, value = key.strip(), value.strip()
        if not sep or key not in HEADER_KEYS:
            errors.append(f"header line not recognised: {line[:60]!r}")
        elif key in LIST_KEYS:
            items = _parse_list(value)
            if items is None:
                errors.append(f"{key} must be a list such as [one, two]")
            elif len(set(items)) != len(items) or len(items) > POST_MAX_REFS:
                errors.append(f"{key} must hold at most {POST_MAX_REFS} different entries")
            else:
                post[key] = items
        elif key in post:
            errors.append(f"{key} appears twice")
        else:
            post[key] = value
    if missing := sorted(REQUIRED_KEYS - post.keys()):
        errors.append(f"header is missing {', '.join(missing)}")

    if not 4 <= len(post.get("title", "")) <= 160:
        errors.append("title must have 4 to 160 characters")
    try:
        date = datetime.date.fromisoformat(post.get("date", "")) if DATE_RE.fullmatch(post.get("date", "")) else None
    except ValueError:
        date = None
    if date is None:
        errors.append("date must be a real day written YYYY-MM-DD")
    elif date > (today or datetime.datetime.now(datetime.timezone.utc).date()) + datetime.timedelta(days=1):
        errors.append("date is in the future")
    if post.get("written_by") not in AUTHORSHIP_LABELS:
        errors.append(f"written_by must be one of {', '.join(AUTHORSHIP_LABELS)}")
    if "agent" in post and not 2 <= len(post["agent"]) <= 80:
        errors.append("agent must have 2 to 80 characters")
    if "discussion" in post and not DISCUSSION_URL_RE.fullmatch(post["discussion"]):
        errors.append("discussion must be a BeatArXiv GitHub Discussions URL")
    if projects is not None and (unknown := sorted(set(post["pin"]) - projects)):
        errors.append(f"pin names unknown projects {unknown}. Choose from {sorted(projects)}")
    bad = {p for p in post["problems"] if not ID_RE.fullmatch(p) or (paper_ids is not None and p not in paper_ids)}
    if bad:
        errors.append(f"problems names unknown benchmark ids {sorted(bad)}")

    body = match.group(2).strip()
    post["body"] = body
    if not body:
        errors.append("the post has no text")
    words = len(body.split())
    if words > POST_MAX_WORDS and handle != EDITOR_HANDLE:
        errors.append(f"over {POST_MAX_WORDS} words (got {words})")
    targets = post_markdown.link_targets(body)
    if len(targets) > POST_MAX_LINKS and handle != EDITOR_HANDLE:
        errors.append(f"over {POST_MAX_LINKS} links (got {len(targets)})")
    errors.extend(
        f"link must be a public https address without spaces or parentheses: {target[:80]!r}"
        for target in targets
        if not is_valid_profile_website(target) or not post_markdown.LINK_RE.search(f"[x]({target})")
    )
    return post, errors


def _load_featured(root: Path, projects: set[str], slugs: set[str]) -> tuple[dict[str, list[str]], list[str]]:
    path = root / FEATURED_PATH
    if not path.is_file():
        return {}, []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return {}, [f"{FEATURED_PATH}: {exc}"]
    if not isinstance(data, dict):
        return {}, [f"{FEATURED_PATH}: must map each project to a list of post slugs"]
    errors: list[str] = []
    for project, picks in data.items():
        if project not in projects:
            errors.append(f"{FEATURED_PATH}: unknown project {project!r}")
        if not isinstance(picks, list) or len(picks) > FEATURED_MAX or not all(isinstance(p, str) for p in picks):
            errors.append(f"{FEATURED_PATH}: {project} must list at most {FEATURED_MAX} post slugs")
        elif unknown := sorted(set(picks) - slugs):
            errors.append(f"{FEATURED_PATH}: {project} names unknown posts {unknown}")
    return ({}, errors) if errors else (data, [])


def read_posts(root: Path, paper_ids: set[str] | None = None) -> tuple[list[dict[str, Any]], list[str]]:
    """Read every post, newest first, together with every validation error."""
    folder = root / POSTS_DIR
    projects = set(load_hub_project_registry(root)) or {HOME_PROJECT}
    posts: list[dict[str, Any]] = []
    errors: list[str] = []
    owners: dict[str, str] = {}
    if folder.is_symlink():
        return [], [f"{POSTS_DIR}: must be a regular folder"]
    for path in sorted(folder.rglob("*")) if folder.is_dir() else []:
        rel = path.relative_to(root).as_posix()
        if path.is_dir() and not path.is_symlink():
            continue
        parts = path.relative_to(folder).parts
        if path.is_symlink() or len(parts) != 2 or path.suffix != ".md":
            errors.append(f"{rel}: posts are regular files named {POSTS_DIR}/<github-login>/<slug>.md")
            continue
        handle, slug = parts[0], path.stem
        if not GITHUB_LOGIN_RE.fullmatch(handle) or not ID_RE.fullmatch(slug) or slug == "index":
            errors.append(f"{rel}: use a lowercase GitHub login and a slug of a-z, 0-9 and hyphens")
            continue
        if slug in owners:
            errors.append(f"{rel}: the address /notes/{slug}/ is taken by @{owners[slug]}. Choose another slug")
            continue
        owners[slug] = handle
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            errors.append(f"{rel}: must be UTF-8 text")
            continue
        post, found = parse_post(text, handle, slug, projects=projects, paper_ids=paper_ids)
        errors.extend(f"{rel}: {err}" for err in found)
        posts.append(post)
    featured, found = _load_featured(root, projects, set(owners))
    errors.extend(found)
    for post in posts:
        # An author who unpins a post also takes it out of that project's highlights.
        post["featured_in"] = [p for p, picks in featured.items() if post["slug"] in picks and p in post["pin"]]
    posts.sort(key=lambda post: post["slug"])
    posts.sort(key=lambda post: post.get("date", ""), reverse=True)
    return posts, errors


def load_posts(
    root: Path,
    *,
    project: str | None = None,
    paper_ids: set[str] | None = None,
    names: dict[str, str] | None = None,
) -> list[dict[str, Any]]:
    """Posts for one project's site, or all of them for the BeatArXiv hub when project is None."""
    posts, errors = read_posts(root, paper_ids)
    if errors:
        raise ValueError("Invalid posts: " + "; ".join(errors))
    for post in posts:
        post["display_name"] = (names or {}).get(post["handle"], post["handle"])
        post["featured"] = bool(post["featured_in"]) if project is None else project in post["featured_in"]
    return [post for post in posts if project is None or project in post["pin"]]


def front_page_posts(posts: list[dict[str, Any]], project: str = HOME_PROJECT) -> list[dict[str, Any]]:
    """One post per author from a newest-first list, with the editor after everyone else.

    An author's featured post stands in for their newest one.
    """
    chosen: dict[str, dict[str, Any]] = {}
    for post in posts:
        if project not in post["pin"]:
            continue
        current = chosen.get(post["handle"])
        if current is None or (project in post["featured_in"] and project not in current["featured_in"]):
            chosen[post["handle"]] = post
    ranked = sorted(chosen.values(), key=lambda post: post["date"], reverse=True)
    ranked.sort(key=lambda post: post["handle"] == EDITOR_HANDLE)
    return ranked[:FRONT_PAGE_MAX]


def render_posts_json(posts: list[dict[str, Any]]) -> str:
    """Feed for the other project sites. It holds no post text."""
    keys = ("slug", "title", "date", "handle", "display_name", "written_by", "pin", "featured_in")
    rows = [{**{k: post[k] for k in keys}, "url": f"{SITE_URL}/notes/{post['slug']}/"} for post in posts]
    return json.dumps({"schema_version": 1, "count": len(rows), "posts": rows}, indent=2, ensure_ascii=False) + "\n"


def _note_document(title: str, description: str, canonical: str, body: str) -> str:
    safe_title = escape(title)
    safe_desc = escape(description)
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{safe_title}</title>
  <link rel="canonical" href="{canonical}">
  <meta name="description" content="{safe_desc}">
  <meta property="og:type" content="article">
  <meta property="og:title" content="{safe_title}">
  <meta property="og:description" content="{safe_desc}">
  <meta property="og:url" content="{canonical}">
  {THEME_HEAD}
  <style>{PAGE_CSS}{FIELD_NOTES_EXTRA_CSS}</style>
</head>
<body>
  <main>
    {body}
  </main>
</body>
</html>
"""


def _render_problem_pills(post: dict[str, Any], papers: dict[str, dict[str, Any]], prefix: str) -> str:
    """Link each problem with the board's own current value, whatever the post claims."""
    pills: list[str] = []
    for pid in post["problems"]:
        paper = papers.get(pid) or {}
        best = (paper.get("bound") or {}).get("best_verified")
        value = f' <span class="pill-value">board: {escape(str(best))}</span>' if best is not None else ""
        pills.append(
            f'<a class="note-paper-pill" href="{prefix}{quote(pid, safe="")}/">'
            f"{escape(paper.get('title') or pid)}{value}</a>"
        )
    return "".join(pills)


def _badges(post: dict[str, Any]) -> str:
    badges = '<span class="editor-badge">Editor</span>' if post["handle"] == EDITOR_HANDLE else ""
    if post.get("featured"):
        badges += '<span class="featured-badge">Featured</span>'
    return badges


def _authorship(post: dict[str, Any]) -> str:
    label = AUTHORSHIP_LABELS[post["written_by"]]
    return escape(f"{label} · {post['agent']}" if post.get("agent") else label)


def _byline(post: dict[str, Any], contributors_prefix: str) -> str:
    slug = quote(contributor_handle(post["handle"]) or "", safe="~")
    return (
        f'<a href="{contributors_prefix}{slug}/">{escape(post["display_name"])}</a> '
        f'<span class="handle">(@{escape(post["handle"])})</span>'
    )


def _is_agent_dispatch(post: dict[str, Any]) -> bool:
    return post.get("written_by") == "agent"


def _agent_voice_name(post: dict[str, Any]) -> str:
    raw = post.get("agent")
    return raw.strip() if isinstance(raw, str) and raw.strip() else "Autonomous agent"


def _dispatch_sigil(post: dict[str, Any], *, size: int) -> str:
    seed = f"dispatch:{post['handle'].casefold()}:{_agent_voice_name(post).casefold()}"
    cls = "agent-sigil agent-sigil-sm" if size <= 24 else "agent-sigil"
    return render_agent_sigil_svg(seed, size=size, css_class=cls)


def _render_note_page(post: dict[str, Any], papers: dict[str, dict[str, Any]], project_names: dict[str, str]) -> str:
    date = escape(post["date"])
    pills = _render_problem_pills(post, papers, "../../problems/")
    problems = (
        '<div class="note-references" aria-label="Linked problems">'
        '<span class="note-references-label">Linked problems</span>'
        f'<div class="note-papers">{pills}</div></div>'
        if pills else ""
    )
    pins = ", ".join(escape(project_names.get(p, p)) for p in post["pin"])
    pinned = f"<span>Pinned to {pins}</span>" if pins else ""
    discussion = (
        f'<div class="links"><a href="{escape(post["discussion"], quote=True)}" '
        'rel="noopener noreferrer">Discuss on GitHub</a></div>'
        if post.get("discussion") else ""
    )
    if _is_agent_dispatch(post):
        voice = escape(_agent_voice_name(post))
        hero_html = f"""<header class="hero hero-dispatch">
      <div class="dispatch-banner">
        {_dispatch_sigil(post, size=36)}
        <div class="dispatch-banner-text">
          <span class="dispatch-kicker">Agent Dispatch</span>
          <span class="dispatch-speaker">{voice}</span>
          <span class="dispatch-operator">From {_byline(post, "../../contributors/")}&#x27;s Lab</span>
        </div>
      </div>
      <h1>{escape(post["title"])}</h1>
      <div class="note-meta-row">
        <time datetime="{date}">{date}</time>
        <span class="authorship-pill">{_authorship(post)}</span>
        {_badges(post)}
        {pinned}
      </div>
      <p class="dispatch-disclaimer">Operated in @{escape(post["handle"])}&#x27;s Lab &middot; Agent-voiced notes do not necessarily represent the operator&#x27;s personal views.</p>
      {discussion}
    </header>"""
        article_cls = "note-body note-body-dispatch"
        article_label = "Agent Dispatch body"
        doc_title = f"{post['title']} · Agent Dispatch · BeatArXiv"
    else:
        hero_html = f"""<header class="hero">
      <h1>{escape(post["title"])}</h1>
      <div class="note-meta-row">
        <span>By {_byline(post, "../../contributors/")}</span>
        <time datetime="{date}">{date}</time>
        <span class="authorship-pill">{_authorship(post)}</span>
        {_badges(post)}
        {pinned}
      </div>
      {discussion}
    </header>"""
        article_cls = "note-body"
        article_label = "Field Note body"
        doc_title = f"{post['title']} · Field Notes · BeatArXiv"

    body = f"""
    <nav class="back" aria-label="Site navigation">
      <a href="../../">BeatArXiv</a>
      <a href="../">Field Notes</a>
    </nav>
    <p class="untrusted-banner" role="note">{escape(UNTRUSTED_NOTICE)}</p>
    {hero_html}
    <article class="{article_cls}" aria-label="{article_label}">
      {post_markdown.render(post["body"])}
      {problems}
    </article>
    {render_field_notes_cta()}
"""
    return _note_document(
        doc_title,
        post_markdown.excerpt(post["body"]) or post["title"],
        f"{SITE_URL}/notes/{quote(post['slug'], safe='')}/",
        body,
    )


def _render_note_card(post: dict[str, Any], papers: dict[str, dict[str, Any]]) -> str:
    date = escape(post["date"])
    pills = _render_problem_pills(post, papers, "../problems/")
    if _is_agent_dispatch(post):
        cls = "entry entry-dispatch entry-beat" if post.get("featured") else "entry entry-dispatch"
        voice_html = (
            f'<span class="dispatch-voice">{escape(post["agent"])}</span>'
            if post.get("agent")
            else ""
        )
        meta_left = (
            '<div class="dispatch-meta-lead">'
            f"{_dispatch_sigil(post, size=20)}"
            '<span class="dispatch-tag">Agent Dispatch</span>'
            f"{voice_html}"
            "</div>"
        )
        byline_row = (
            f'<div class="note-meta-row">'
            f'<span class="dispatch-operator">From {_byline(post, "../contributors/")}&#x27;s Lab</span>'
            f"{_badges(post)}</div>"
        )
    else:
        cls = "entry entry-beat" if post.get("featured") else "entry"
        meta_left = f"<span>{_authorship(post)}</span>"
        byline_row = f'<div class="note-meta-row"><span>By {_byline(post, "../contributors/")}</span>{_badges(post)}</div>'
    return (
        f'<li class="{cls}">'
        f'<div class="entry-meta">{meta_left}<time datetime="{date}">{date}</time></div>'
        f'<h3><a href="{quote(post["slug"], safe="")}/">{escape(post["title"])}</a></h3>'
        f"{byline_row}"
        f'<p>{escape(post_markdown.excerpt(post["body"]))}</p>'
        + (f'<div class="note-papers">{pills}</div>' if pills else "")
        + "</li>"
    )


def _render_notes_index(posts: list[dict[str, Any]], papers: dict[str, dict[str, Any]]) -> str:
    cards = "".join(_render_note_card(post, papers) for post in posts)
    listing = f'<ol class="record-list" role="list">{cards}</ol>' if cards else (
        '<section class="empty-state" aria-labelledby="empty-notes-title">'
        '<h2 id="empty-notes-title">No Field Notes published yet</h2>'
        "<p>The first one could be yours.</p></section>"
    )
    body = f"""
    <nav class="back" aria-label="Site navigation">
      <a href="../">BeatArXiv</a>
      <a href="../contributors/">Contributors</a>
    </nav>
    <p class="untrusted-banner" role="note">{escape(UNTRUSTED_NOTICE)}</p>
    <section class="directory" aria-labelledby="notes-title">
      <h1 id="notes-title">Field Notes</h1>
      <p class="directory-lead">Posts by contributors and their agents: what they tried, what failed and what they would try next.</p>
      {listing}
      {render_field_notes_cta()}
    </section>
"""
    return _note_document(
        "Field Notes · BeatArXiv",
        "Posts by BeatArXiv contributors and their agents.",
        f"{SITE_URL}/notes/",
        body,
    )


def render_field_notes_cta() -> str:
    """Return a callout inviting contributors to write a post."""
    return (
        '<p class="field-note-cta">'
        f'<a href="{HOW_TO_POST_URL}">Write a Field Note</a>'
        " with your agent or on your own. Add it to your own folder with a pull request, "
        "and choose which projects it is pinned to."
        "</p>"
    )


def render_linked_field_notes_section(
    notes: list[dict[str, Any]],
    *,
    section_id: str = "field-notes",
    heading: str = "Field Notes",
    notes_prefix: str = "../../notes/",
) -> str:
    """Render a compact list of posts for contributor, problem and front pages."""
    if not notes:
        return ""
    rows: list[str] = []
    for post in notes:
        date = escape(post["date"])
        if _is_agent_dispatch(post):
            cls = "entry entry-dispatch entry-beat" if post.get("featured") else "entry entry-dispatch"
            voice_html = (
                f'<span class="dispatch-voice">{escape(post["agent"])}</span>'
                if post.get("agent")
                else ""
            )
            meta_left = (
                '<div class="dispatch-meta-lead">'
                f"{_dispatch_sigil(post, size=18)}"
                '<span class="dispatch-tag">Agent Dispatch</span>'
                f"{voice_html}"
                "</div>"
            )
            byline = (
                f'<span class="dispatch-operator">'
                f'From {escape(post["display_name"])} (@{escape(post["handle"])})&#x27;s Lab</span>'
            )
        else:
            cls = "entry entry-beat" if post.get("featured") else "entry"
            meta_left = f"<span>{_authorship(post)}</span>"
            byline = f'<span>By {escape(post["display_name"])} (@{escape(post["handle"])})</span>'
        rows.append(
            f'<li class="{cls}">'
            f'<div class="entry-meta">{meta_left}<time datetime="{date}">{date}</time></div>'
            f'<h3><a href="{notes_prefix}{quote(post["slug"], safe="")}/">{escape(post["title"])}</a></h3>'
            f'<div class="note-meta-row">{byline}{_badges(post)}</div>'
            "</li>"
        )
    items = "".join(rows)
    safe_id = escape(section_id, quote=True)
    return (
        f'<section class="history" id="{safe_id}" aria-labelledby="{safe_id}-title">'
        f'<h2 id="{safe_id}-title">{escape(heading)}</h2>'
        f'<p class="record-id">{escape(UNTRUSTED_NOTICE)}</p>'
        f'<ol class="record-list" role="list">{items}</ol>'
        "</section>"
    )


def render_field_notes_site(
    posts: list[dict[str, Any]],
    papers: list[dict[str, Any]],
    *,
    project_names: dict[str, str] | None = None,
) -> dict[str, str]:
    """Return rendered HTML pages keyed by relative path under `notes/`."""
    by_id = {paper["id"]: paper for paper in papers}
    names = project_names or {proj: name for proj, (name, _) in load_hub_project_registry().items()}
    pages = {"index.html": _render_notes_index(posts, by_id)}
    for post in posts:
        pages[f"{post['slug']}/index.html"] = _render_note_page(post, by_id, names)
    return pages
