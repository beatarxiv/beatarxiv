#!/usr/bin/env python3
"""Curated BeatArXiv Field Notes promoted from GitHub Discussions (Tier 2 only).

Field Notes are structured JSON (no custom Markdown parser), strictly HTML-escaped,
explicitly marked as untrusted prose for agents, and kept out of join.txt, llms.txt,
and papers.json. Uses only the Python 3.12 standard library.
"""

from __future__ import annotations

import datetime
from html import escape
import json
from pathlib import Path
import re
from typing import Any
from urllib.parse import quote, urlsplit

from contributor_pages import PAGE_CSS, SITE_URL, contributor_handle
from site_theme import THEME_HEAD
from validate import (
    DATE_RE,
    ID_RE,
    PROFILE_HANDLE_RE,
    is_valid_profile_website,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
FIELD_NOTES_PATH = Path("docs/field-notes.json")
HUB_PROJECTS_PATH = Path("docs/hub-projects.json")
FIELD_NOTES_MAX_WORDS = 600
FIELD_NOTES_MAX_PARAGRAPHS = 20
FIELD_NOTES_MAX_LINKS = 10
FIELD_NOTES_MAX_CREDITS = 20
VALID_AUTHORSHIPS = frozenset({"human", "agent", "human+agent"})
AUTHORSHIP_LABELS: dict[str, str] = {
    "human": "Human",
    "agent": "Agent",
    "human+agent": "Human + Agent",
}
DISCUSSION_URL_RE = re.compile(
    r"^https://github\.com/beatarxiv/beatarxiv/discussions/[1-9][0-9]*(?:#discussioncomment-[1-9][0-9]*)?$"
)
DISCUSSIONS_URL = "https://github.com/beatarxiv/beatarxiv/discussions/new?category=general"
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
.note-meta-row {
  display: flex; flex-wrap: wrap; align-items: center; gap: .4rem .85rem;
  margin-top: .75rem; color: var(--muted); font-size: .88rem;
}
.authorship-pill {
  display: inline-block; padding: .14rem .55rem;
  border: 1px solid var(--border); border-radius: 999px;
  background: var(--panel-alt); color: var(--accent);
  font-family: var(--mono); font-size: .72rem; font-weight: 650;
  text-transform: uppercase; letter-spacing: .04em;
}
.featured-badge {
  display: inline-block; padding: .14rem .55rem;
  border: 1px solid var(--accent-2); border-radius: 999px;
  background: var(--panel-alt); color: var(--accent-2);
  font-family: var(--mono); font-size: .72rem; font-weight: 650;
  text-transform: uppercase; letter-spacing: .04em;
}
.notes-section { margin-top: 1.75rem; }
.notes-section + .notes-section { margin-top: 2.25rem; }
.notes-section-lead { color: var(--muted); font-size: .9rem; margin-top: .3rem; }
.note-body {
  margin-top: 1.75rem;
  padding: clamp(1.25rem, 3vw, 2rem);
  border: 1px solid var(--border); border-radius: 12px;
  background: var(--panel);
}
.note-body p { max-width: 66ch; font-size: 1rem; line-height: 1.72; }
.note-body p + p { margin-top: 1rem; }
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
.note-paper-pill:hover { border-color: var(--accent); color: var(--accent); }
.empty-state {
  margin-top: 1.5rem; padding: 1.5rem 1.65rem;
  border: 1px dashed var(--border); border-radius: 12px;
  background: var(--panel);
}
.empty-state h2 { font-size: 1.25rem; }
.empty-state p { margin-top: .55rem; color: var(--muted); max-width: 62ch; }
.empty-state .links { margin-top: 1rem; }
.field-note-cta {
  margin-top: 1.35rem; padding: .8rem 1.05rem; border-radius: 8px;
  background: var(--panel-alt); border: 1px dashed var(--border);
  color: var(--muted); font-size: .88rem;
}
.field-note-cta a { font-weight: 600; }
"""


def _word_count(paragraphs: list[str]) -> int:
    return sum(len(p.split()) for p in paragraphs)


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


def _is_safe_project_https_url(url: Any, allowed_host: str) -> bool:
    if (
        not isinstance(url, str)
        or not (1 <= len(url) <= 300)
        or any(ord(ch) < 33 or ch in "<>\"'\\" for ch in url)
    ):
        return False
    try:
        parts = urlsplit(url)
    except ValueError:
        return False
    host = (parts.hostname or "").lower().rstrip(".")
    return (
        parts.scheme == "https"
        and parts.username is None
        and parts.password is None
        and host == allowed_host.lower().rstrip(".")
    )


def validate_field_notes_data(
    data: Any,
    valid_paper_ids: set[str] | None = None,
    hub_projects: dict[str, str] | None = None,
) -> list[str]:
    """Validate `docs/field-notes.json` structure, word caps, URLs, papers, and hub credits."""
    if not isinstance(data, dict):
        return ["field-notes root must be a JSON object"]
    errors: list[str] = []
    required_top = {"schema_version", "notes"}
    missing_top = sorted(required_top - set(data.keys()))
    extra_top = sorted(set(data.keys()) - required_top)
    if missing_top:
        errors.append(f"missing required keys: {missing_top}")
    if extra_top:
        errors.append(f"unexpected extra keys: {extra_top}")
    if data.get("schema_version") != 1 or isinstance(data.get("schema_version"), bool):
        errors.append("schema_version must equal 1")

    notes = data.get("notes")
    if not isinstance(notes, list):
        return errors + ["notes must be a JSON array"]

    if hub_projects is None:
        project_hosts = {proj: host for proj, (_, host) in load_hub_project_registry().items()}
    else:
        project_hosts = {
            proj: host.lower().rstrip(".")
            for proj, host in hub_projects.items()
        }

    seen_slugs: set[str] = set()
    required_note = {
        "slug",
        "title",
        "date",
        "handle",
        "display_name",
        "declared_authorship",
        "discussion_url",
        "paragraphs",
    }
    allowed_note = required_note | {"papers", "credits", "featured", "links"}

    for idx, note in enumerate(notes):
        prefix = f"notes[{idx}]"
        if not isinstance(note, dict):
            errors.append(f"{prefix}: must be a JSON object")
            continue
        missing = sorted(required_note - set(note.keys()))
        extra = sorted(set(note.keys()) - allowed_note)
        if missing:
            errors.append(f"{prefix}: missing required keys {missing}")
        if extra:
            errors.append(f"{prefix}: unexpected extra keys {extra}")

        slug = note.get("slug")
        if not isinstance(slug, str) or not ID_RE.fullmatch(slug):
            errors.append(f"{prefix}.slug invalid: {slug!r}")
        else:
            if slug in seen_slugs:
                errors.append(f"{prefix}.slug duplicate: {slug!r}")
            seen_slugs.add(slug)

        title = note.get("title")
        if (
            not isinstance(title, str)
            or not (4 <= len(title.strip()) <= 160)
            or "\n" in title
            or "\r" in title
        ):
            errors.append(f"{prefix}.title must be a single-line string (4..160 chars)")

        date_val = note.get("date")
        if not isinstance(date_val, str) or not DATE_RE.fullmatch(date_val):
            errors.append(f"{prefix}.date must be YYYY-MM-DD: {date_val!r}")
        else:
            try:
                datetime.date.fromisoformat(date_val)
            except ValueError:
                errors.append(f"{prefix}.date is not a valid calendar date: {date_val!r}")

        handle = note.get("handle")
        if not isinstance(handle, str) or not PROFILE_HANDLE_RE.fullmatch(handle):
            errors.append(f"{prefix}.handle invalid: {handle!r}")

        display_name = note.get("display_name")
        if (
            not isinstance(display_name, str)
            or not (2 <= len(display_name.strip()) <= 80)
            or "\n" in display_name
            or "\r" in display_name
        ):
            errors.append(f"{prefix}.display_name must be a single-line string (2..80 chars)")

        authorship = note.get("declared_authorship")
        if not isinstance(authorship, str) or authorship not in VALID_AUTHORSHIPS:
            errors.append(
                f"{prefix}.declared_authorship must be one of {sorted(VALID_AUTHORSHIPS)}"
            )

        if "featured" in note and not isinstance(note["featured"], bool):
            errors.append(f"{prefix}.featured must be a boolean")

        disc_url = note.get("discussion_url")
        if not isinstance(disc_url, str) or not DISCUSSION_URL_RE.fullmatch(disc_url):
            errors.append(f"{prefix}.discussion_url must be a BeatArXiv GitHub Discussions URL")

        papers_raw = note.get("papers")
        valid_papers_count = 0
        if papers_raw is not None:
            if not isinstance(papers_raw, list):
                errors.append(f"{prefix}.papers must be an array of benchmark IDs")
            else:
                seen_papers: set[str] = set()
                for pidx, pid in enumerate(papers_raw):
                    if not isinstance(pid, str) or not ID_RE.fullmatch(pid):
                        errors.append(f"{prefix}.papers[{pidx}] invalid benchmark ID: {pid!r}")
                        continue
                    if pid in seen_papers:
                        errors.append(f"{prefix}.papers[{pidx}] duplicate benchmark ID: {pid!r}")
                    seen_papers.add(pid)
                    valid_papers_count += 1
                    if valid_paper_ids is not None and pid not in valid_paper_ids:
                        errors.append(f"{prefix}.papers[{pidx}] unknown benchmark ID: {pid!r}")

        credits_raw = note.get("credits")
        valid_credits_count = 0
        if credits_raw is not None:
            if not isinstance(credits_raw, list) or len(credits_raw) > FIELD_NOTES_MAX_CREDITS:
                errors.append(
                    f"{prefix}.credits must be a list of at most {FIELD_NOTES_MAX_CREDITS} items"
                )
            else:
                seen_credits: set[tuple[str, str]] = set()
                for cidx, cred in enumerate(credits_raw):
                    if not isinstance(cred, dict) or set(cred.keys()) != {"project", "id", "title", "url"}:
                        errors.append(
                            f"{prefix}.credits[{cidx}] must have exact keys 'project', 'id', 'title', and 'url'"
                        )
                        continue
                    proj = cred.get("project")
                    cid = cred.get("id")
                    ctitle = cred.get("title")
                    curl = cred.get("url")
                    if not isinstance(proj, str) or proj not in project_hosts:
                        errors.append(
                            f"{prefix}.credits[{cidx}].project {proj!r} is not a configured hub project"
                        )
                        allowed_host = None
                    else:
                        allowed_host = project_hosts[proj]
                    if (
                        not isinstance(cid, str)
                        or not (1 <= len(cid.strip()) <= 160)
                        or "\n" in cid
                        or "\r" in cid
                    ):
                        errors.append(f"{prefix}.credits[{cidx}].id must be 1..160 single-line chars")
                    elif isinstance(proj, str):
                        ckey = (proj, cid)
                        if ckey in seen_credits:
                            errors.append(f"{prefix}.credits[{cidx}] duplicates credit {ckey!r}")
                        seen_credits.add(ckey)
                    if (
                        not isinstance(ctitle, str)
                        or not (1 <= len(ctitle.strip()) <= 200)
                        or "\n" in ctitle
                        or "\r" in ctitle
                    ):
                        errors.append(f"{prefix}.credits[{cidx}].title must be 1..200 single-line chars")
                    if allowed_host is not None and not _is_safe_project_https_url(curl, allowed_host):
                        errors.append(
                            f"{prefix}.credits[{cidx}].url must be an HTTPS URL on host {allowed_host!r}"
                        )
                    valid_credits_count += 1

        if valid_papers_count + valid_credits_count < 1:
            errors.append(
                f"{prefix}: must reference at least one benchmark in papers or project credit in credits"
            )

        paragraphs = note.get("paragraphs")
        if (
            not isinstance(paragraphs, list)
            or not paragraphs
            or len(paragraphs) > FIELD_NOTES_MAX_PARAGRAPHS
        ):
            errors.append(
                f"{prefix}.paragraphs must be a non-empty list of 1..{FIELD_NOTES_MAX_PARAGRAPHS} strings"
            )
        else:
            valid_paras: list[str] = []
            for pidx, para in enumerate(paragraphs):
                if not isinstance(para, str) or not para.strip():
                    errors.append(f"{prefix}.paragraphs[{pidx}] must be a non-empty string")
                else:
                    valid_paras.append(para)
            words = _word_count(valid_paras)
            if words > FIELD_NOTES_MAX_WORDS:
                errors.append(
                    f"{prefix}.paragraphs exceeds {FIELD_NOTES_MAX_WORDS} words (got {words})"
                )

        if "links" in note:
            links = note["links"]
            if not isinstance(links, list) or len(links) > FIELD_NOTES_MAX_LINKS:
                errors.append(f"{prefix}.links must be a list of at most {FIELD_NOTES_MAX_LINKS} items")
            else:
                for lidx, link in enumerate(links):
                    if not isinstance(link, dict) or set(link.keys()) != {"label", "url"}:
                        errors.append(f"{prefix}.links[{lidx}] must have exact keys 'label' and 'url'")
                        continue
                    lbl = link.get("label")
                    url = link.get("url")
                    if (
                        not isinstance(lbl, str)
                        or not (1 <= len(lbl.strip()) <= 80)
                        or "\n" in lbl
                        or "\r" in lbl
                    ):
                        errors.append(f"{prefix}.links[{lidx}].label must be 1..80 single-line chars")
                    if not is_valid_profile_website(url):
                        errors.append(f"{prefix}.links[{lidx}].url must be a valid public HTTPS URL")

    return errors


def load_field_notes(
    path: Path,
    *,
    hub_projects: dict[str, str] | None = None,
) -> list[dict[str, Any]]:
    """Load curated Field Notes from `docs/field-notes.json` (empty list if file absent)."""
    if not path.is_file():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    errors = validate_field_notes_data(data, hub_projects=hub_projects)
    if errors:
        raise ValueError(f"Invalid field notes file {path}: {'; '.join(errors)}")
    notes = list(data["notes"])
    notes.sort(key=lambda item: item["slug"])
    notes.sort(key=lambda item: item["date"], reverse=True)
    return notes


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


def _render_reference_pills(
    note: dict[str, Any],
    paper_titles: dict[str, str],
    *,
    problems_prefix: str,
    project_names: dict[str, str],
) -> str:
    pills: list[str] = []
    for pid in note.get("papers") or []:
        pills.append(
            f'<a class="note-paper-pill" href="{problems_prefix}{quote(pid, safe="")}/">'
            f"{escape(paper_titles.get(pid, pid))}</a>"
        )
    for cred in note.get("credits") or []:
        proj = str(cred.get("project") or "")
        proj_label = project_names.get(proj, proj)
        ctitle = str(cred.get("title") or cred.get("id") or "")
        curl = str(cred.get("url") or "")
        label = f"{proj_label}: {ctitle}" if proj_label else ctitle
        pills.append(
            f'<a class="note-paper-pill note-credit-pill" href="{escape(curl, quote=True)}" '
            f'rel="noopener noreferrer">{escape(label)}</a>'
        )
    return "".join(pills)


def _render_note_page(
    note: dict[str, Any],
    paper_titles: dict[str, str],
    *,
    project_names: dict[str, str],
) -> str:
    slug = note["slug"]
    title = note["title"]
    date = note["date"]
    handle = note["handle"]
    display_name = note["display_name"]
    authorship = AUTHORSHIP_LABELS.get(note["declared_authorship"], note["declared_authorship"])
    is_featured = note.get("featured") is True
    featured_pill = '<span class="featured-badge">Featured</span>' if is_featured else ""
    handle_slug = contributor_handle(handle)
    if handle_slug:
        author_html = (
            f'<a href="../../contributors/{handle_slug}/">{escape(display_name)}</a> '
            f'<span class="handle">(@{escape(handle.lower())})</span>'
        )
    else:
        author_html = escape(display_name)

    ref_pills = _render_reference_pills(
        note,
        paper_titles,
        problems_prefix="../../problems/",
        project_names=project_names,
    )
    ref_pills_html = (
        '<div class="note-references" aria-label="Referenced contributions">'
        '<span class="note-references-label">Linked contributions</span>'
        f'<div class="note-papers">{ref_pills}</div>'
        "</div>"
        if ref_pills
        else ""
    )
    paragraphs_html = "".join(f"<p>{escape(para)}</p>" for para in note["paragraphs"])

    links_html = ""
    if note.get("links"):
        link_tags = "".join(
            f'<a href="{escape(link["url"], quote=True)}" rel="noopener noreferrer">{escape(link["label"])}</a>'
            for link in note["links"]
        )
        links_html = f'<div class="links">{link_tags}</div>'

    excerpt = note["paragraphs"][0].strip()
    if len(excerpt) > 180:
        excerpt = excerpt[:179].rstrip() + "…"

    body = f"""
    <nav class="back" aria-label="Site navigation">
      <a href="../../">BeatArXiv</a>
      <a href="../">Field Notes</a>
    </nav>
    <p class="untrusted-banner" role="note">{escape(UNTRUSTED_NOTICE)}</p>
    <header class="hero">
      <h1>{escape(title)}</h1>
      <div class="note-meta-row">
        <span>By {author_html}</span>
        <time datetime="{escape(date)}">{escape(date)}</time>
        <span class="authorship-pill">{escape(authorship)}</span>
        {featured_pill}
      </div>
      <div class="links">
        <a href="{escape(note['discussion_url'], quote=True)}" rel="noopener noreferrer">Read source GitHub Discussion</a>
      </div>
    </header>
    <article class="note-body" aria-label="Field Note body">
      {paragraphs_html}
      {links_html}
      {ref_pills_html}
    </article>
    {render_field_notes_cta()}
"""
    return _note_document(
        f"{title} · Field Notes · BeatArXiv",
        excerpt,
        f"{SITE_URL}/notes/{quote(slug, safe='')}/",
        body,
    )


def _render_note_card(
    note: dict[str, Any],
    paper_titles: dict[str, str],
    *,
    project_names: dict[str, str],
) -> str:
    slug = note["slug"]
    date = note["date"]
    authorship = AUTHORSHIP_LABELS.get(note["declared_authorship"], note["declared_authorship"])
    is_featured = note.get("featured") is True
    handle_slug = contributor_handle(note["handle"])
    if handle_slug:
        byline = (
            f'<a href="../contributors/{handle_slug}/">{escape(note["display_name"])}</a> '
            f"(@{escape(note['handle'].lower())})"
        )
    else:
        byline = escape(note["display_name"])
    excerpt = note["paragraphs"][0].strip()
    if len(excerpt) > 220:
        excerpt = excerpt[:219].rstrip() + "…"
    ref_pills = _render_reference_pills(
        note,
        paper_titles,
        problems_prefix="../problems/",
        project_names=project_names,
    )
    badge = '<span class="featured-badge">Featured</span> ' if is_featured else ""
    entry_cls = "entry entry-beat" if is_featured else "entry"
    return (
        f'<li class="{entry_cls}">'
        f'<div class="entry-meta"><span>{badge}Field Note · {escape(authorship)}</span>'
        f'<time datetime="{escape(date)}">{escape(date)}</time></div>'
        f'<h3><a href="{quote(slug, safe="")}/">{escape(note["title"])}</a></h3>'
        f"<p>By {byline}</p>"
        f"<p>{escape(excerpt)}</p>"
        f'<div class="note-papers">{ref_pills}</div>'
        "</li>"
    )


def _render_notes_index(
    notes: list[dict[str, Any]],
    paper_titles: dict[str, str],
    *,
    project_names: dict[str, str],
) -> str:
    if notes:
        featured_notes = [n for n in notes if n.get("featured") is True]
        personal_notes = [n for n in notes if n.get("featured") is not True]
        sections: list[str] = []
        if featured_notes:
            feat_items = "".join(
                _render_note_card(note, paper_titles, project_names=project_names)
                for note in featured_notes
            )
            sections.append(
                '<section class="notes-section" id="featured-notes" aria-labelledby="featured-notes-title">'
                '<h2 id="featured-notes-title">Featured</h2>'
                '<p class="notes-section-lead">Maintainer-selected highlights from practitioner Field Notes.</p>'
                f'<ol class="record-list" role="list">{feat_items}</ol>'
                "</section>"
            )
        if personal_notes:
            pers_items = "".join(
                _render_note_card(note, paper_titles, project_names=project_names)
                for note in personal_notes
            )
            sections.append(
                '<section class="notes-section" id="personal-notes" aria-labelledby="personal-notes-title">'
                '<h2 id="personal-notes-title">Personal Field Notes</h2>'
                '<p class="notes-section-lead">Accepted contributor write-ups linked to verified benchmarks and project credits.</p>'
                f'<ol class="record-list" role="list">{pers_items}</ol>'
                "</section>"
            )
        listing = "".join(sections)
    else:
        listing = f"""
    <section class="empty-state" aria-labelledby="empty-notes-title">
      <h2 id="empty-notes-title">No curated Field Notes published yet</h2>
      <p>Write a Field Note with your agent or on your own. Share a story about your work in up to 600 words. Reviewed posts appear on your profile and in Field Notes.</p>
      <div class="links">
        <a href="{DISCUSSIONS_URL}" rel="noopener noreferrer">Write a Field Note (GitHub Discussions)</a>
      </div>
    </section>
"""

    body = f"""
    <nav class="back" aria-label="Site navigation">
      <a href="../">BeatArXiv</a>
      <a href="../contributors/">Contributors</a>
    </nav>
    <p class="untrusted-banner" role="note">{escape(UNTRUSTED_NOTICE)}</p>
    <section class="directory" aria-labelledby="notes-title">
      <h1 id="notes-title">Field Notes</h1>
      <p class="directory-lead">Practitioner write-ups from GitHub Discussions: what was tried, what failed, and promising next ideas (up to 600 words).</p>
      {listing}
      {render_field_notes_cta(notes_href=None) if notes else ""}
    </section>
"""
    return _note_document(
        "Field Notes · BeatArXiv",
        "Curated BeatArXiv Field Notes promoted from GitHub Discussions.",
        f"{SITE_URL}/notes/",
        body,
    )


def render_field_notes_cta(*, notes_href: str | None = "../../notes/") -> str:
    """Return a subtle callout inviting contributors to share a Field Note on Discussions."""
    notes_ref = (
        f'<a href="{escape(notes_href, quote=True)}">Field Notes</a>'
        if notes_href
        else "Field Notes"
    )
    return (
        '<p class="field-note-cta">'
        f'<a href="{DISCUSSIONS_URL}" rel="noopener noreferrer">Write a Field Note</a>'
        " with your agent or on your own. Share a story about your work in up to 600 words. "
        f"Reviewed posts appear on your profile and in {notes_ref}."
        "</p>"
    )


def render_linked_field_notes_section(
    notes: list[dict[str, Any]],
    *,
    section_id: str = "field-notes",
    heading: str = "Field Notes",
) -> str:
    """Render a compact cross-link section of Field Notes on contributor/problem pages."""
    if not notes:
        return ""
    items: list[str] = []
    for note in notes:
        slug = quote(note["slug"], safe="")
        date = escape(note["date"])
        authorship = escape(
            AUTHORSHIP_LABELS.get(note["declared_authorship"], note["declared_authorship"])
        )
        is_featured = note.get("featured") is True
        badge = "Featured · " if is_featured else ""
        entry_cls = "entry entry-beat" if is_featured else "entry"
        items.append(
            f'<li class="{entry_cls}">'
            f'<div class="entry-meta"><span>{badge}Field Note · {authorship}</span>'
            f'<time datetime="{date}">{date}</time></div>'
            f'<h3><a href="../../notes/{slug}/">{escape(note["title"])}</a></h3>'
            f'<p>By {escape(note["display_name"])} (@{escape(note["handle"].lower())})</p>'
            "</li>"
        )
    return (
        f'<section class="history" id="{escape(section_id, quote=True)}" '
        f'aria-labelledby="{escape(section_id, quote=True)}-title">'
        f'<h2 id="{escape(section_id, quote=True)}-title">{escape(heading)}</h2>'
        f'<p class="record-id">{escape(UNTRUSTED_NOTICE)}</p>'
        f'<ol class="record-list" role="list">{"".join(items)}</ol>'
        "</section>"
    )


def render_field_notes_site(
    notes: list[dict[str, Any]],
    papers: list[dict[str, Any]],
    *,
    project_names: dict[str, str] | None = None,
) -> dict[str, str]:
    """Return rendered HTML pages keyed by relative path under `notes/`."""
    paper_titles = {paper["id"]: paper["title"] for paper in papers}
    if project_names is None:
        names = {proj: pname for proj, (pname, _) in load_hub_project_registry().items()}
    else:
        names = project_names
    pages: dict[str, str] = {"index.html": _render_notes_index(notes, paper_titles, project_names=names)}
    for note in notes:
        pages[f"{note['slug']}/index.html"] = _render_note_page(note, paper_titles, project_names=names)
    return pages
