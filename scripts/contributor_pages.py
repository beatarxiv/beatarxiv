"""Build shareable contributor pages from paper credits and identity profiles."""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
import datetime
from enum import Enum
from hashlib import sha256
from html import escape
import json
from pathlib import PurePosixPath
from typing import Any
from urllib.parse import quote, urlsplit

from site_theme import THEME_HEAD
from validate import (
    DOI_RE,
    ID_RE,
    JSON_PATH_RE,
    PROFILE_HANDLE_RE,
    PROFILE_LINK_MAX_LENGTHS,
    PROFILE_LINK_PATTERNS,
    Improvement,
    github_link_matches_handle,
    index_improvements,
    is_valid_orcid,
    is_valid_profile_website,
)

SITE_URL = "https://beatarxiv.org"
ONEBETTER_URL = "https://onebetter.beatarxiv.org"
SEED42_URL = "https://seed42.beatarxiv.org"
REPO_URL = "https://github.com/beatarxiv/beatarxiv"
PAPERS_URL = f"{REPO_URL}/blob/main/papers"
MAX_TOOLCHAIN_CHIPS = 5


class Kind(Enum):
    BEAT = ("Verified improvement", "Verified improvements")
    LITERATURE = ("Literature report", "Literature reports")
    SCOUT = ("Benchmark scouted", "Benchmarks scouted")
    FORMALIZER = ("Benchmark formalized", "Benchmarks formalized")
    AUDIT = ("Benchmark audited", "Benchmarks audited")
    PROVENANCE = ("Earliest source reported", "Early sources reported")
    RELATION = ("Benchmark relation reported", "Relations reported")
    FAMILY_SOURCE = ("Family source reported", "Family sources reported")
    SEARCH = ("Search reported", "Searches reported")


class SearchScope(Enum):
    """What a contributor says a search without a new result covered. Values match the schema."""

    COMPLETE = "complete"
    PARTIAL = "partial"

    @property
    def label(self) -> str:
        return "Reported complete" if self is SearchScope.COMPLETE else "Partial search"


@dataclass(frozen=True)
class Contribution:
    kind: Kind
    target: str
    date: str
    details: tuple[str, ...] = ()
    links: tuple[tuple[str, str], ...] = ()
    relation: tuple[str, str] | None = None
    built_on_by: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class BreakerStats:
    records_held: int = 0
    benchmarks_beaten: int = 0
    first_bloods: int = 0
    beats: int = 0


@dataclass(frozen=True)
class Achievement:
    paper_id: str
    metric_name: str
    baseline: Any
    metric_value: Any
    date: str
    is_active_record: bool


def _is_better_bound(direction: str, candidate: float, current: float) -> bool:
    return candidate > current if direction == "maximize" else candidate < current


# Results dated this close together count as independent.
INDEPENDENT_WINDOW = datetime.timedelta(days=2)


def already_published(paper: dict[str, Any], improvement: dict[str, Any]) -> dict[str, Any] | None:
    """Return the earliest literature record that is at least as good and clearly came before the improvement.

    Such an improvement stays in the history. It is not a beaten benchmark, a First Blood or a record.
    """
    direction = (paper.get("bound") or {}).get("direction", "maximize")
    earlier = [
        rec for rec in paper.get("literature_records") or []
        if datetime.date.fromisoformat(improvement["date"]) - datetime.date.fromisoformat(rec["date"]) > INDEPENDENT_WINDOW
        and not _is_better_bound(direction, improvement["metric_value"], rec["metric_value"])
    ]
    return min(earlier, key=lambda rec: rec["date"], default=None)


def already_published_note(paper: dict[str, Any], improvement: dict[str, Any]) -> str:
    """Say in plain text which earlier publication an improvement follows, or return an empty string."""
    earlier = already_published(paper, improvement)
    if earlier is None:
        return ""
    value = earlier["metric_value"]
    kind = "The same value" if value == improvement["metric_value"] else f"A better value, {value},"
    return f"{kind} was already public. {earlier['author']} published it on {earlier['date']}."


def first_blood_index(paper: dict[str, Any]) -> int | None:
    """Return index of the earliest verified improvement, by (date, index), that was new when it was made."""
    improvements = paper.get("verified_improvements") or []
    new = [i for i, imp in enumerate(improvements) if already_published(paper, imp) is None]
    return min(new, key=lambda i: (str(improvements[i].get("date") or "9999-99-99"), i), default=None)


def active_record_index(paper: dict[str, Any]) -> int | None:
    """Return index of the verified improvement holding bound.best_verified, or None.

    Returns None when a literature record holds or beats best_verified, or when no
    verified improvement strictly improves on paper_baseline and equals best_verified.
    """
    imps = paper.get("verified_improvements") or []
    if not imps:
        return None
    bound = paper.get("bound") or {}
    direction = bound.get("direction", "maximize")
    base = bound.get("paper_baseline")
    lits = paper.get("literature_records") or []

    best = bound.get("best_verified")
    if best is None:
        if base is None:
            return None
        best = base
        for rec in (*lits, *imps):
            val = rec.get("metric_value")
            if val is not None and _is_better_bound(direction, val, best):
                best = val

    if base is not None and not _is_better_bound(direction, best, base):
        return None

    for rec in lits:
        val = rec.get("metric_value")
        if val is not None and (val == best or _is_better_bound(direction, val, best)):
            return None

    matching = [i for i, imp in enumerate(imps) if imp.get("metric_value") == best]
    if not matching:
        return None
    return min(matching, key=lambda i: (str(imps[i].get("date") or "9999-99-99"), i))


@dataclass
class Contributor:
    slug: str
    handle: str
    name: str
    profile: dict[str, Any]
    history: list[Contribution]
    breaker: BreakerStats = BreakerStats()
    toolchains: tuple[str, ...] = ()
    profile_stem: str | None = None
    highlight: Achievement | None = None

    @property
    def counts(self) -> list[tuple[str, int]]:
        benchmarks = {credit.target for credit in self.history if credit.kind != Kind.FAMILY_SOURCE}
        base = [("Contributions", len(self.history)), ("Benchmarks", len(benchmarks))]
        if self.breaker.records_held:
            base.append(("Records Held", self.breaker.records_held))
        return base


def contributor_handle(raw: Any) -> str | None:
    """Return the URL slug for a recorded handle, including legacy free-form handles."""
    if not isinstance(raw, str) or not 1 <= len(raw) <= 64:
        return None
    folded = raw.casefold()
    if folded.isascii() and folded[0].isalnum() and all(ch.isalnum() or ch in "-_" for ch in folded):
        return folded
    # A prefix outside the regular handle alphabet keeps the two slug spaces disjoint.
    return "~" + sha256(folded.encode("utf-8", errors="surrogatepass")).hexdigest()


def avatar_html(handle: Any, size: int = 64, css_class: str | None = None) -> str:
    """Render a lazy-loaded GitHub avatar when handle matches PROFILE_HANDLE_RE."""
    if not isinstance(handle, str) or not PROFILE_HANDLE_RE.fullmatch(handle):
        return ""
    cls = css_class or ("avatar avatar-sm" if size <= 44 else "avatar")
    safe_handle = quote(handle, safe="")
    return (
        f'<img class="{escape(cls, quote=True)}" '
        f'src="https://github.com/{safe_handle}.png?size=96" '
        f'width="{size}" height="{size}" loading="lazy" alt="">'
    )


def profile_aliases(profile: dict[str, Any]) -> tuple[str, ...]:
    """Return validated, deduplicated display aliases from a contributor profile."""
    raw = profile.get("aliases")
    if not isinstance(raw, list) or not (1 <= len(raw) <= 3):
        return ()
    out: list[str] = []
    seen: set[str] = set()
    for item in raw:
        if (
            not isinstance(item, str)
            or "\n" in item
            or "\r" in item
            or len(item) > 80
        ):
            continue
        cleaned = item.strip()
        if not (2 <= len(cleaned) <= 80):
            continue
        key = " ".join(cleaned.split()).casefold()
        if key in seen:
            continue
        seen.add(key)
        out.append(cleaned)
    return tuple(out)


def safe_json_ld(obj: Any) -> str:
    """Serialize JSON-LD safely for inline <script> blocks (escapes </, <, >, &, line seps)."""
    return (
        json.dumps(obj, ensure_ascii=False, allow_nan=False)
        .replace("</", "<\\/")
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def render_person_json_ld(name: str, canonical: str, profile: dict[str, Any]) -> str:
    """Render a schema.org Person JSON-LD script tag for contributor search discoverability."""
    person: dict[str, Any] = {
        "@context": "https://schema.org",
        "@type": "Person",
        "name": name,
        "url": canonical,
    }
    aliases = list(profile_aliases(profile))
    if aliases:
        person["alternateName"] = aliases
    affiliation = profile.get("affiliation")
    if isinstance(affiliation, str) and affiliation.strip():
        person["affiliation"] = {"@type": "Organization", "name": affiliation.strip()}
    same_as = [url for _, url in profile_identity_links(profile)]
    if same_as:
        person["sameAs"] = same_as
    return f'<script type="application/ld+json">{safe_json_ld(person)}</script>'


def authenticated_onebetter_handles(
    papers: list[dict[str, Any]],
    families: dict[str, dict[str, Any]] | None = None,
) -> set[str]:
    """Return lowercase handles with >= 1 authenticated non-withdrawn OneBetter credit."""
    handles: set[str] = set()
    paper_credits = (credit for paper in papers for credit, _ in _credits(paper))
    family_credits = (
        _provenance_credit(source, family, Kind.FAMILY_SOURCE)[0]
        for family, record in (families or {}).items()
        if (source := record.get("first_stated_in")) is not None
    )
    for credits in (paper_credits, family_credits):
        for credit in credits:
            if credit.get("attribution") == "claimed" or credit.get("status") == "withdrawn":
                continue
            raw = credit.get("handle")
            if isinstance(raw, str) and PROFILE_HANDLE_RE.fullmatch(raw):
                handles.add(raw.lower())
    return handles


def render_profiles_json(
    profiles: dict[str, dict[str, Any]],
    allowed_handles: set[str],
) -> str:
    """Serialize deterministic v1 `profiles.json` gated strictly to authenticated handles."""
    norm_allowed = {h.lower() for h in allowed_handles}
    by_slug: dict[str, dict[str, Any]] = {}
    for _, profile in sorted(profiles.items()):
        if not isinstance(profile, dict):
            continue
        raw_handle = profile.get("handle")
        if not isinstance(raw_handle, str) or not PROFILE_HANDLE_RE.fullmatch(raw_handle):
            continue
        slug = raw_handle.lower()
        if slug not in norm_allowed:
            continue
        item: dict[str, Any] = {
            "handle": raw_handle,
            "display_name": profile["display_name"],
            "profile_url": f"{SITE_URL}/contributors/{slug}/",
        }
        affiliation = profile.get("affiliation")
        if isinstance(affiliation, str) and affiliation.strip():
            item["affiliation"] = affiliation
        bio = profile.get("bio")
        if isinstance(bio, str) and bio.strip():
            item["bio"] = bio
        aliases = list(profile_aliases(profile))
        if aliases:
            item["aliases"] = aliases
        item["links"] = profile.get("links") if isinstance(profile.get("links"), dict) else {}
        by_slug[slug] = item

    entries = [by_slug[slug] for slug in sorted(by_slug.keys())]
    payload = {
        "schema_version": 1,
        "count": len(entries),
        "profiles": entries,
    }
    return json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False) + "\n"


def profile_identity_links(profile: dict[str, Any]) -> Iterator[tuple[str, str]]:
    """Yield the labels and URLs of links allowed by the profile schema."""
    links = profile.get("links", {})
    if not isinstance(links, dict):
        return
    handle = profile.get("handle")
    for key, pattern in PROFILE_LINK_PATTERNS.items():
        value = links.get(key)
        max_len = PROFILE_LINK_MAX_LENGTHS.get(key)
        if (
            isinstance(value, str)
            and pattern.fullmatch(value)
            and (max_len is None or len(value) <= max_len)
        ):
            if key == "orcid":
                if is_valid_orcid(value):
                    yield "ORCID", f"https://orcid.org/{value}"
            elif key == "website":
                if is_valid_profile_website(value) and (safe_url := http_url(value)):
                    host = (urlsplit(safe_url).hostname or "").removeprefix("www.")
                    yield (f"Website · {host}" if host else "Website"), safe_url
            elif key == "github":
                if not isinstance(handle, str) or github_link_matches_handle(value, handle):
                    yield "GitHub", value
            else:
                yield key.title(), value


def http_url(raw: Any) -> str | None:
    """Return a usable HTTP(S) link from untrusted record data."""
    if not isinstance(raw, str) or any(ord(ch) < 33 or ch == "\\" for ch in raw):
        return None
    try:
        parts = urlsplit(raw)
        if parts.scheme in {"http", "https"} and parts.hostname and parts.username is None:
            return raw
    except ValueError:
        return None
    return None


def _claim_profile_url(slug: str, display_name: str) -> str:
    clean_name = " ".join(display_name.split())[:80] or slug
    template = {
        "handle": slug,
        "display_name": clean_name,
        "links": {
            "github": f"https://github.com/{slug}",
        },
    }
    payload = json.dumps(template, indent=2, ensure_ascii=False) + "\n"
    return (
        f"{REPO_URL}/new/main"
        f"?filename=profiles/{quote(slug, safe='')}.json"
        f"&value={quote(payload, safe='')}"
    )


def _source_links(record: dict[str, Any], url_field: str = "source_url") -> Iterator[tuple[str, str]]:
    if url := http_url(record.get(url_field)):
        yield "Source", url
    doi = record.get("doi")
    if isinstance(doi, str) and DOI_RE.fullmatch(doi):
        yield "DOI", f"https://doi.org/{quote(doi)}"


def result_links(paper: str, record: dict[str, Any]) -> Iterator[tuple[str, str]]:
    """Yield safe links to the evidence and sources for a result."""
    yield from _source_links(record)
    artifact = record.get("artifact")
    if isinstance(artifact, str) and JSON_PATH_RE.fullmatch(artifact):
        path = PurePosixPath(artifact)
        if ID_RE.fullmatch(paper) and not path.is_absolute() and ".." not in path.parts:
            yield "Witness", f"{PAPERS_URL}/{paper}/{path}"
    for label, field in (("Pull request", "pr_url"), ("Code", "code_url")):
        if url := http_url(record.get(field)):
            yield label, url


def _provenance_credit(
    source: dict[str, Any], target: str, kind: Kind,
) -> tuple[dict[str, Any], Contribution]:
    reporter = source["reported_by"]
    details = (f"{source['citation']} ({source['year']})",)
    if note := source.get("note"):
        details += (note,)
    return reporter, Contribution(
        kind, target, reporter["date"], details, tuple(_source_links(source, "url"))
    )


def earlier_records(
    record: dict[str, Any], improvements: dict[tuple[str, str], Improvement],
) -> list[Improvement]:
    """Return the verified improvements that a record says it builds on."""
    keys = [(ref["target"], ref["artifact"]) for ref in record.get("builds_on") or []]
    return [improvements[key] for key in keys if key in improvements]


def improvement_link(item: Improvement, home: str) -> tuple[str, str]:
    """Label and link one record, naming its benchmark when that is not `home`."""
    label = f"{item.record['contributor']} ({item.record['metric_value']})"
    if item.benchmark != home:
        label += f" on {item.benchmark}"
    return label, f"../../problems/{quote(item.benchmark, safe='')}/#verified_improvements-{item.position + 1}"


def render_record_links(links: Iterable[tuple[str, str]]) -> str:
    return ", ".join(f'<a href="{escape(url)}">{escape(label)}</a>' for label, url in links)


def _built_on_by_others(papers: list[dict[str, Any]]) -> dict[tuple[str, int], list[tuple[str, str]]]:
    """Map (benchmark, position) to later records by other people. This is credit, never a score."""
    improvements = index_improvements(papers)
    later: dict[tuple[str, int], list[tuple[str, str]]] = defaultdict(list)
    for paper in papers:
        for position, record in enumerate(paper.get("verified_improvements") or []):
            for earlier in earlier_records(record, improvements):
                if contributor_handle(record.get("handle")) != contributor_handle(earlier.record.get("handle")):
                    link = improvement_link(Improvement(paper["id"], position, record), earlier.benchmark)
                    later[earlier.benchmark, earlier.position].append(link)
    return later


def _credits(
    paper: dict[str, Any], built_on_by: dict[tuple[str, int], list[tuple[str, str]]] | None = None,
) -> Iterator[tuple[dict[str, Any], Contribution]]:
    paper_id = paper["id"]
    metric = paper.get("bound", {}).get("metric_name", "Value")
    for field, kind in (
        ("scouted_by", Kind.SCOUT),
        ("formalized_by", Kind.FORMALIZER),
        ("audited_by", Kind.AUDIT),
    ):
        if credit := paper.get(field):
            yield credit, Contribution(kind, paper_id, credit["date"])

    for position, beat in enumerate(paper.get("verified_improvements", [])):
        details = (f"{metric} {beat['metric_value']}", beat["summary"])
        if model := beat.get("model"):
            details += (f"Toolchain: {model}",)
        if note := already_published_note(paper, beat):
            details += (note,)
        yield beat, Contribution(
            Kind.BEAT, paper_id, beat["date"], details, tuple(result_links(paper_id, beat)),
            built_on_by=tuple((built_on_by or {}).get((paper_id, position), ())),
        )

    for record in paper.get("literature_records", []):
        if reporter := record.get("reported_by"):
            details = (
                f"{metric} {record['metric_value']}",
                f"Published by {record['author']} on {record['date']}",
                record["summary"],
            )
            yield reporter, Contribution(
                Kind.LITERATURE, paper_id, reporter["date"], details,
                tuple(result_links(paper_id, record)),
            )

    if source := paper.get("first_stated_in"):
        yield _provenance_credit(source, paper_id, Kind.PROVENANCE)

    for relation in paper.get("relations", []):
        reporter = relation["reported_by"]
        details = (relation["note"],) if relation.get("note") else ()
        yield reporter, Contribution(
            Kind.RELATION, paper_id, reporter["date"], details, tuple(_source_links(relation)),
            relation=(relation["type"].replace("_", " "), relation["target"]),
        )

    for search in paper.get("searches", []):
        details = (SearchScope(search["scope"]).label, search["summary"])
        yield search, Contribution(
            Kind.SEARCH, paper_id, search["date"], details, tuple(_source_links(search, "evidence_url")),
        )


def _benchmark_link(paper_id: str, title: str) -> str:
    if not ID_RE.fullmatch(paper_id):
        return escape(title)
    return f'<a href="../../problems/{paper_id}/">{escape(title)}</a>'


def _render_contribution(
    credit: Contribution,
    titles: dict[str, str],
    aliases: dict[str, str],
    family_titles: dict[str, str],
) -> str:
    if credit.kind == Kind.FAMILY_SOURCE:
        heading = escape(family_titles[credit.target])
        identifier = f"Problem family · {credit.target}"
    else:
        heading = _benchmark_link(credit.target, titles[credit.target])
        identifier = credit.target
    relation = ""
    if credit.relation:
        label, target = credit.relation
        target = aliases.get(target, target)
        target_title = titles.get(target, target)
        relation = f'<p>{escape(label.capitalize())} {_benchmark_link(target, target_title)}</p>'
    details = "".join(f"<p>{escape(detail)}</p>" for detail in credit.details)
    if credit.built_on_by:
        details += f"<p>Built on by {render_record_links(credit.built_on_by)}.</p>"
    links = "".join(f'<a href="{escape(url)}">{label}</a>' for label, url in credit.links)
    evidence = f'<div class="links">{links}</div>' if links else ""
    kind_cls = " entry-beat" if credit.kind == Kind.BEAT else ""
    return (
        f'<li class="entry{kind_cls}">'
        f'<div class="entry-meta"><span>{credit.kind.value[0]}</span>'
        f'<time datetime="{escape(credit.date)}">{escape(credit.date)}</time></div>'
        f'<h3>{heading}</h3><p class="record-id">{escape(identifier)}</p>'
        f"{relation}{details}{evidence}</li>"
    )


PAGE_CSS = """
* { box-sizing: border-box; }
body {
  margin: 0; background: var(--bg); color: var(--text);
  border-top: 3px solid var(--accent);
  font: 1rem/1.62 var(--sans);
  -webkit-font-smoothing: antialiased;
}
main { margin: 0 auto; max-width: 56rem; padding: 2rem 1.25rem 4.5rem; overflow-wrap: anywhere; }
a { color: var(--accent); text-underline-offset: .2em; text-decoration-thickness: 1px; }
a:hover { text-decoration-thickness: 1.5px; }
.back {
  display: flex; flex-wrap: wrap; align-items: center; gap: .35rem 1.1rem;
  margin-bottom: 1.25rem; font-size: .9rem; font-weight: 600;
}
a.back { display: inline-flex; }
a.back, .back a { text-decoration: none; color: var(--muted); }
a.back:hover, .back a:hover { color: var(--accent); text-decoration: underline; }
.hero {
  padding: clamp(1.4rem, 4vw, 2.5rem); border: 1px solid var(--border);
  border-top: 3px solid var(--accent); border-radius: 12px;
  background: var(--panel);
}
.hero-identity {
  display: flex; align-items: center; gap: 1rem; flex-wrap: wrap;
}
.hero-identity-text { min-width: 0; flex: 1 1 14rem; }
.avatar {
  width: 64px; height: 64px; border-radius: 50%; object-fit: cover; flex-shrink: 0;
  border: 1px solid var(--border); background: var(--panel-alt);
}
.avatar-sm { width: 40px; height: 40px; }
h1, h2, h3, p { margin: 0; }
h1, h2 { font-family: var(--serif); letter-spacing: -.018em; }
h1 { font-size: clamp(2rem, 5vw, 3.1rem); line-height: 1.12; font-weight: 700; }
h2 { font-size: 1.35rem; line-height: 1.25; font-weight: 700; }
.handle, .record-id, time {
  color: var(--muted); font-family: var(--mono); font-variant-numeric: tabular-nums;
}
.handle { margin-top: .35rem; font-size: .92rem; }
.aliases { margin-top: .25rem; color: var(--muted); font-size: .88rem; }
.affiliation, .bio { margin-top: .65rem; }
.affiliation { color: var(--muted); font-size: .95rem; }
.bio { max-width: 60ch; }
.links { display: flex; flex-wrap: wrap; gap: .45rem .6rem; margin-top: .95rem; }
.links a {
  display: inline-flex; align-items: center; padding: .3rem .72rem;
  border: 1px solid var(--border); border-radius: 6px;
  background: var(--panel-alt); color: var(--text);
  font-size: .84rem; font-weight: 550; text-decoration: none;
  transition: border-color .15s, color .15s, background .15s;
}
.links a:hover { border-color: var(--accent); color: var(--accent); background: var(--panel); }
.highlight {
  margin-top: 1.15rem; padding: .75rem 1rem;
  border: 1px solid var(--border); border-left: 3px solid var(--accent-2);
  border-radius: 8px; background: var(--panel-alt);
  font-size: .94rem; line-height: 1.5;
}
.highlight strong { color: var(--accent-2); font-family: var(--mono); font-variant-numeric: tabular-nums; }
.profile-cta {
  display: flex; flex-wrap: wrap; align-items: center; gap: .5rem .85rem;
  margin-top: 1rem; padding-top: .9rem; border-top: 1px dashed var(--border);
  font-size: .86rem; color: var(--muted);
}
.profile-action {
  display: inline-flex; align-items: center; padding: .32rem .75rem;
  border: 1px solid var(--border); border-radius: 6px;
  background: var(--panel-alt); color: var(--text);
  font-size: .82rem; font-weight: 600; text-decoration: none;
  transition: border-color .15s, color .15s, background .15s;
}
.profile-action:hover { border-color: var(--accent); color: var(--accent); background: var(--panel); }
.stack {
  margin-top: 1.15rem; padding-top: .95rem; border-top: 1px solid var(--border);
}
.stack-label {
  display: block; color: var(--muted); font-size: .74rem; font-weight: 600;
  text-transform: uppercase; letter-spacing: .045em; margin-bottom: .5rem;
}
.chip-list {
  display: flex; flex-wrap: wrap; gap: .4rem; list-style: none; padding: 0; margin: 0;
}
.chip {
  display: inline-block; max-width: 100%; padding: .22rem .6rem;
  border: 1px solid var(--border); border-radius: 999px;
  background: var(--panel-alt); color: var(--text);
  font-family: var(--mono); font-size: .78rem; line-height: 1.35;
}
.chip-more { color: var(--muted); border-style: dashed; }
.stats {
  display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 7.1rem), 1fr));
  gap: .8rem .9rem; margin: 1.45rem 0 0; padding-top: 1.15rem; border-top: 1px solid var(--border);
}
.stats div { display: flex; flex-direction: column-reverse; justify-content: start; gap: .18rem; }
.stats dt {
  color: var(--muted); font-size: .74rem; font-weight: 600;
  text-transform: uppercase; letter-spacing: .045em;
}
.stats dd {
  margin: 0; font-size: 1.45rem; line-height: 1.2; font-weight: 700;
  font-variant-numeric: tabular-nums;
}
.history { margin-top: 2.25rem; }
.history ol, .record-list {
  display: grid; gap: .8rem; list-style: none; padding: 0; margin: .85rem 0 0;
}
.directory-grid {
  display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 24rem), 1fr));
  gap: .9rem; list-style: none; padding: 0; margin: .85rem 0 0;
}
.entry {
  background: var(--panel); border: 1px solid var(--border);
  border-left: 3px solid var(--border); border-radius: 10px;
  padding: 1.05rem 1.25rem; min-width: 0;
}
.entry-beat { border-left-color: var(--accent-2); }
.entry-lit { border-left-color: var(--accent); }
.entry-meta {
  display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center;
  gap: .35rem 1rem; color: var(--muted); font-size: .8rem;
}
.entry-meta span {
  color: var(--accent); font-family: var(--mono); font-size: .74rem;
  font-weight: 650; text-transform: uppercase; letter-spacing: .04em;
}
.entry-beat .entry-meta span { color: var(--accent-2); }
.entry h3 {
  font-size: 1.12rem; line-height: 1.3; margin-top: .32rem;
  font-variant-numeric: tabular-nums;
}
.entry h3 a { color: var(--text); text-decoration: none; }
.entry h3 a:hover { color: var(--accent); text-decoration: underline; }
.entry p { margin-top: .35rem; font-size: .95rem; }
.record-id { font-size: .8rem; margin-top: .2rem; }
.directory h1 { margin-bottom: .35rem; }
.directory-lead { color: var(--muted); margin-bottom: 1.1rem; font-size: .96rem; max-width: 64ch; }
.card-head { display: flex; align-items: center; gap: .75rem; }
.card-head-text { min-width: 0; }
.directory .entry h2 { font-size: 1.2rem; line-height: 1.25; }
.directory .entry h2 a { color: var(--text); text-decoration: none; }
.directory .entry h2 a:hover { color: var(--accent); text-decoration: underline; }
.directory .entry .handle { margin-top: .15rem; font-size: .84rem; }
.directory .entry .aliases { margin-top: .18rem; font-size: .82rem; }
.directory .entry .affiliation { margin-top: .45rem; font-size: .88rem; }
.directory .entry .bio-snippet { margin-top: .35rem; font-size: .88rem; color: var(--muted); }
.directory .stats { border: 0; padding-top: .35rem; margin-top: .65rem; }
.directory-footer {
  margin-top: 2rem; padding: 1.05rem 1.25rem;
  background: var(--panel-alt); border: 1px solid var(--border); border-radius: 10px;
  color: var(--muted); font-size: .9rem;
}
.directory-footer p + p { margin-top: .5rem; }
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
.editor-badge {
  display: inline-block; padding: .14rem .55rem;
  border: 1px solid var(--accent); border-radius: 999px;
  background: var(--accent); color: var(--panel);
  font-family: var(--mono); font-size: .72rem; font-weight: 650;
  text-transform: uppercase; letter-spacing: .04em;
}
.field-note-cta {
  margin-top: 1.5rem; padding: .8rem 1.05rem; border-radius: 8px;
  background: var(--panel-alt); border: 1px dashed var(--border);
  color: var(--muted); font-size: .88rem;
}
.field-note-cta a { font-weight: 600; }
"""


def _render_stats(counts: list[tuple[str, int]]) -> str:
    items = "".join(f"<div><dt>{label}</dt><dd>{count}</dd></div>" for label, count in counts)
    return f'<dl class="stats">{items}</dl>'


def _render_highlight(highlight: Achievement | None) -> str:
    if highlight is None:
        return ""
    target = _benchmark_link(highlight.paper_id, highlight.metric_name)
    val = escape(str(highlight.metric_value))
    date = escape(highlight.date)
    if highlight.baseline is not None and highlight.baseline != highlight.metric_value:
        metric_summary = f"{escape(str(highlight.baseline))} &rarr; <strong>{val}</strong>"
    else:
        metric_summary = f"<strong>{val}</strong>"
    prefix = "Holds the verified record on" if highlight.is_active_record else "Verified improvement on"
    date_part = f", {date}" if date else ""
    return f'<p class="highlight">{prefix} {target} ({metric_summary}{date_part}).</p>'


def _document(
    title: str,
    description: str,
    canonical: str,
    body: str,
    og_type: str,
    *,
    extra_head: str = "",
) -> str:
    title = escape(title)
    description = escape(description)
    head_extra = f"\n  {extra_head}" if extra_head else ""
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>
  <link rel="canonical" href="{canonical}">
  <meta name="description" content="{description}">
  <meta property="og:type" content="{og_type}">
  <meta property="og:title" content="{title}">
  <meta property="og:description" content="{description}">
  <meta property="og:url" content="{canonical}">
  {THEME_HEAD}{head_extra}
  <style>{PAGE_CSS}</style>
</head>
<body>
  <main>
    {body}
  </main>
</body>
</html>
"""


def _render_aliases_html(profile: dict[str, Any]) -> str:
    aliases = profile_aliases(profile)
    if not aliases:
        return ""
    joined = ", ".join(escape(alias) for alias in aliases)
    return f'<p class="aliases">Also known as: {joined}</p>'


def _render_profile_cta_html(slug: str, display_name: str, profile_stem: str | None) -> str:
    if profile_stem:
        edit_url = f"{REPO_URL}/edit/main/profiles/{quote(profile_stem, safe='')}.json"
        return (
            '<div class="profile-cta">'
            f'<a class="profile-action" href="{escape(edit_url)}" rel="noopener noreferrer">Edit profile card</a>'
            "</div>"
        )
    if PROFILE_HANDLE_RE.fullmatch(slug):
        claim_url = _claim_profile_url(slug, display_name)
        return (
            '<div class="profile-cta">'
            f'<a class="profile-action" href="{escape(claim_url)}" rel="noopener noreferrer">Claim your bio &amp; links</a>'
            f"<span>Personalize this card via a quick PR (<code>profiles/{escape(slug)}.json</code>, auto-merged via Tier 1).</span>"
            "</div>"
        )
    return ""


def _render_stack_html(toolchains: tuple[str, ...]) -> str:
    if not toolchains:
        return ""
    shown = toolchains[:MAX_TOOLCHAIN_CHIPS]
    overflow = len(toolchains) - len(shown)
    chips = "".join(f'<li class="chip">{escape(tool)}</li>' for tool in shown)
    if overflow > 0:
        chips += f'<li class="chip chip-more">+{overflow} more</li>'
    return (
        '<div class="stack" aria-label="Agent and Solver Stack">'
        '<span class="stack-label">Agent &amp; Solver Stack</span>'
        f'<ul class="chip-list" role="list">{chips}</ul>'
        "</div>"
    )


def _render_page(
    contributor: Contributor,
    titles: dict[str, str],
    aliases: dict[str, str],
    family_titles: dict[str, str],
    field_notes: list[dict[str, Any]] | None = None,
) -> str:
    profile = contributor.profile
    display_name = escape(contributor.name)
    handle = escape(contributor.handle)
    avatar = avatar_html(contributor.handle, size=64)
    aliases_html = _render_aliases_html(profile)
    bio = profile.get("bio")
    bio_html = f'<p class="bio">{escape(bio)}</p>' if bio else ""
    affiliation = profile.get("affiliation")
    affiliation_html = f'<p class="affiliation">{escape(affiliation)}</p>' if affiliation else ""
    identity = "".join(
        f'<a href="{escape(url)}" rel="me noopener noreferrer">{escape(label)}</a>'
        for label, url in profile_identity_links(profile)
    )
    links_html = f'<div class="links">{identity}</div>' if identity else ""
    profile_cta_html = _render_profile_cta_html(
        contributor.slug, contributor.name, contributor.profile_stem
    )
    stack_html = _render_stack_html(contributor.toolchains)

    by_kind = Counter(credit.kind for credit in contributor.history)
    benchmarks = {credit.target for credit in contributor.history if credit.kind != Kind.FAMILY_SOURCE}
    stats: list[tuple[str, int]] = [
        ("Contributions", len(contributor.history)),
        ("Benchmarks", len(benchmarks)),
    ]
    if by_kind[Kind.BEAT]:
        if contributor.breaker.benchmarks_beaten:
            stats.append(("Benchmarks Beaten", contributor.breaker.benchmarks_beaten))
        if contributor.breaker.records_held:
            stats.append(("Records Held", contributor.breaker.records_held))
        stats.append(("Total Beats", by_kind[Kind.BEAT]))
    if later_records := {url for credit in contributor.history for _, url in credit.built_on_by}:
        stats.append(("Built On by Others", len(later_records)))
    stats.extend((kind.value[1], by_kind[kind]) for kind in Kind if kind != Kind.BEAT and by_kind[kind])

    highlight_html = _render_highlight(contributor.highlight)

    from field_notes import render_field_notes_cta, render_linked_field_notes_section

    notes_section = render_linked_field_notes_section(
        field_notes or [],
        section_id="field-notes",
        heading="Field Notes",
    )
    notes_cta = render_field_notes_cta() if PROFILE_HANDLE_RE.fullmatch(contributor.slug) else ""

    records = "".join(
        _render_contribution(credit, titles, aliases, family_titles) for credit in contributor.history
    )
    history_html = f'<ol class="record-list" role="list">{records}</ol>'
    canonical = f"{SITE_URL}/contributors/{contributor.slug}/"
    json_ld = render_person_json_ld(contributor.name, canonical, profile)
    body = f"""
    <nav class="back" aria-label="Site navigation">
      <a href="../../">BeatArXiv</a>
      <a href="../">Contributor directory</a>
    </nav>
    <header class="hero">
      <div class="hero-identity">
        {avatar}
        <div class="hero-identity-text">
          <h1>{display_name}</h1>
          <p class="handle">@{handle}</p>
          {aliases_html}
        </div>
      </div>
      {affiliation_html}{bio_html}{links_html}
      {_render_stats(stats)}
      {highlight_html}
      {stack_html}
      {profile_cta_html}
    </header>
    {notes_section}
    <section class="history" aria-labelledby="history">
      <h2 id="history">Contribution history</h2>
      {history_html}
    </section>
    {notes_cta}
"""
    return _document(
        f"{contributor.name} (@{contributor.handle}) · BeatArXiv",
        bio or f"BeatArXiv contribution history for @{contributor.handle}.",
        canonical,
        body,
        "profile",
        extra_head=json_ld,
    )


def render_hub_contributor_page(
    slug: str,
    handle: str,
    display_name: str,
    profile: dict[str, Any],
    *,
    profile_stem: str | None = None,
    toolchains: tuple[str, ...] = (),
    hero_strip_html: str = "",
    portfolio_section_html: str = "",
    extra_css: str = "",
    field_notes: list[dict[str, Any]] | None = None,
) -> str:
    """Render a complete BeatArXiv hub portfolio page for an external-project-only contributor."""
    avatar = avatar_html(handle, size=64)
    aliases_html = _render_aliases_html(profile)
    bio = profile.get("bio")
    bio_html = f'<p class="bio">{escape(bio)}</p>' if isinstance(bio, str) and bio.strip() else ""
    affiliation = profile.get("affiliation")
    affiliation_html = (
        f'<p class="affiliation">{escape(affiliation)}</p>'
        if isinstance(affiliation, str) and affiliation.strip()
        else ""
    )
    identity = "".join(
        f'<a href="{escape(url)}" rel="me noopener noreferrer">{escape(label)}</a>'
        for label, url in profile_identity_links(profile)
    )
    links_html = f'<div class="links">{identity}</div>' if identity else ""
    profile_cta_html = _render_profile_cta_html(slug, display_name, profile_stem)
    stack_html = _render_stack_html(toolchains)

    from field_notes import render_field_notes_cta, render_linked_field_notes_section

    notes_section = render_linked_field_notes_section(
        field_notes or [],
        section_id="field-notes",
        heading="Field Notes",
    )
    notes_cta = render_field_notes_cta() if PROFILE_HANDLE_RE.fullmatch(slug) else ""

    canonical = f"{SITE_URL}/contributors/{slug}/"
    json_ld = render_person_json_ld(display_name, canonical, profile)
    extra_head = json_ld
    if extra_css:
        extra_head += f"\n  <style>{extra_css}</style>"

    body = f"""
    <nav class="back" aria-label="Site navigation">
      <a href="../../">BeatArXiv</a>
      <a href="../">Contributor directory</a>
    </nav>
    <header class="hero">
      <div class="hero-identity">
        {avatar}
        <div class="hero-identity-text">
          <h1>{escape(display_name)}</h1>
          <p class="handle">@{escape(handle)}</p>
          {aliases_html}
        </div>
      </div>
      {affiliation_html}{bio_html}{links_html}
      {hero_strip_html}
      {stack_html}
      {profile_cta_html}
    </header>
    {portfolio_section_html}
    {notes_section}
    {notes_cta}
"""
    return _document(
        f"{display_name} (@{handle}) · BeatArXiv",
        (bio if isinstance(bio, str) and bio.strip() else None)
        or f"BeatArXiv contribution portfolio for @{handle}.",
        canonical,
        body,
        "profile",
        extra_head=extra_head,
    )


def render_hub_directory_card(
    slug: str,
    handle: str,
    display_name: str,
    profile: dict[str, Any],
    *,
    has_verified: bool = False,
    strip_html: str = "",
) -> str:
    """Render a contributor directory card for an external-project-only hub contributor."""
    avatar = avatar_html(handle, size=40)
    aliases_html = _render_aliases_html(profile)
    affiliation = profile.get("affiliation")
    affiliation_html = (
        f'<p class="affiliation">{escape(affiliation)}</p>'
        if isinstance(affiliation, str) and affiliation.strip()
        else ""
    )
    bio = profile.get("bio")
    bio_html = (
        f'<p class="bio-snippet">{escape(bio)}</p>'
        if isinstance(bio, str) and bio.strip()
        else ""
    )
    card_cls = "entry entry-beat" if has_verified else "entry"
    return (
        f'<li class="{card_cls}">'
        '<div class="card-head">'
        f"{avatar}"
        '<div class="card-head-text">'
        f'<h2><a href="{slug}/">{escape(display_name)}</a></h2>'
        f'<p class="handle">@{escape(handle)}</p>'
        f"{aliases_html}"
        "</div>"
        "</div>"
        f"{affiliation_html}{bio_html}"
        f"{strip_html}"
        "</li>"
    )


def _render_directory_card(contributor: Contributor) -> str:
    avatar = avatar_html(contributor.handle, size=40)
    aliases_html = _render_aliases_html(contributor.profile)
    affiliation = contributor.profile.get("affiliation")
    affiliation_html = f'<p class="affiliation">{escape(affiliation)}</p>' if affiliation else ""
    bio = contributor.profile.get("bio")
    bio_html = f'<p class="bio-snippet">{escape(bio)}</p>' if bio else ""
    card_cls = "entry entry-beat" if contributor.breaker.records_held else "entry"
    return (
        f'<li class="{card_cls}">'
        '<div class="card-head">'
        f"{avatar}"
        '<div class="card-head-text">'
        f'<h2><a href="{contributor.slug}/">{escape(contributor.name)}</a></h2>'
        f'<p class="handle">@{escape(contributor.handle)}</p>'
        f"{aliases_html}"
        "</div>"
        "</div>"
        f"{affiliation_html}{bio_html}"
        f"{_render_stats(contributor.counts)}"
        "</li>"
    )


def _render_directory(contributors: list[Contributor]) -> str:
    records = "".join(_render_directory_card(contributor) for contributor in contributors)
    listing = (
        f'<ul class="directory-grid" role="list">{records}</ul>'
        if records else "<p>No contributors recorded yet.</p>"
    )
    body = f"""
    <nav class="back" aria-label="Site navigation"><a href="../">BeatArXiv</a></nav>
    <section class="directory" aria-labelledby="directory-title">
      <h1 id="directory-title">Contributors</h1>
      <p class="directory-lead">Humans and AI toolchains behind verified mathematical bounds, literature recoveries, and benchmark formalizations.</p>
      {listing}
      <aside class="directory-footer" aria-label="Profile cards and related projects">
        <p>Want to add your bio, website, or ORCID? Open your contributor page above and click <strong>Claim your bio &amp; links</strong> to add <code>profiles/&lt;handle&gt;.json</code> (auto-merged via Tier 1).</p>
        <p>Also exploring empirical science? Visit sister project <a href="{SEED42_URL}/" rel="noopener noreferrer">Seed42</a> (empirical data-generating processes, same <code>join.txt</code> model) or the <a href="{SITE_URL}/" rel="noopener noreferrer">BeatArXiv hub</a>.</p>
      </aside>
    </section>
"""
    return _document(
        "Contributors · BeatArXiv",
        "Browse BeatArXiv contributors and their verified results and benchmark credits.",
        f"{SITE_URL}/contributors/",
        body,
        "website",
    )


def contributor_names(papers: list[dict[str, Any]], profiles: dict[str, dict[str, Any]]) -> dict[str, str]:
    """Public name for each lowercase handle: the profile's if there is one, else the credited name."""
    names = {
        credit["handle"].casefold(): credit["contributor"]
        for paper in papers for credit, _ in _credits(paper)
        if isinstance(credit.get("handle"), str) and credit.get("contributor")
    }
    names.update({raw.casefold(): p["display_name"] for raw, p in profiles.items() if p.get("display_name")})
    return names


def render_contributor_site(
    papers: list[dict[str, Any]],
    profiles: dict[str, dict[str, Any]],
    families: dict[str, dict[str, Any]],
    field_notes: list[dict[str, Any]] | None = None,
) -> dict[str, str]:
    """Return contributor directory and profile HTML keyed by path under contributors/."""
    identities: dict[str, tuple[str, str, dict[str, Any]]] = {}
    for raw, profile in sorted(profiles.items()):
        if (slug := contributor_handle(raw)) is not None:
            identities[slug] = (raw, raw.casefold(), profile)

    histories: dict[str, dict[Contribution, tuple[str, str]]] = defaultdict(dict)
    titles = {paper["id"]: paper["title"] for paper in papers}
    aliases = {alias: paper["id"] for paper in papers for alias in paper.get("aliases", [])}
    family_titles = {family: record["title"] for family, record in families.items()}
    built_on_by = _built_on_by_others(papers)
    paper_credits = (pair for paper in papers for pair in _credits(paper, built_on_by))
    family_credits = (
        _provenance_credit(source, family, Kind.FAMILY_SOURCE)
        for family, record in families.items()
        if (source := record.get("first_stated_in")) is not None
    )
    for credits in (paper_credits, family_credits):
        for credit, event in credits:
            raw = credit["handle"]
            if slug := contributor_handle(raw):
                histories[slug].setdefault(event, (raw.casefold(), credit["contributor"]))

    records_held: Counter[str] = Counter()
    first_bloods: Counter[str] = Counter()
    beaten_papers: dict[str, set[str]] = defaultdict(set)
    beat_counts: Counter[str] = Counter()
    toolchain_counts: dict[str, Counter[str]] = defaultdict(Counter)
    toolchain_latest: dict[str, dict[str, str]] = defaultdict(dict)
    achievements: dict[str, list[Achievement]] = defaultdict(list)

    for paper in papers:
        pid = paper["id"]
        bound = paper.get("bound") or {}
        metric_name = bound.get("metric_name") or paper.get("title") or pid
        baseline = bound.get("paper_baseline")
        imps = paper.get("verified_improvements") or []
        fb_idx = first_blood_index(paper)
        rec_idx = active_record_index(paper)
        for idx, imp in enumerate(imps):
            if slug := contributor_handle(imp.get("handle")):
                beat_counts[slug] += 1
                if already_published(paper, imp) is None:
                    beaten_papers[slug].add(pid)
                if idx == fb_idx:
                    first_bloods[slug] += 1
                is_rec = idx == rec_idx
                if is_rec:
                    records_held[slug] += 1
                date = str(imp.get("date") or "")
                achievements[slug].append(
                    Achievement(
                        paper_id=pid,
                        metric_name=metric_name,
                        baseline=baseline,
                        metric_value=imp.get("metric_value"),
                        date=date,
                        is_active_record=is_rec,
                    )
                )
                raw_model = imp.get("model")
                if isinstance(raw_model, str):
                    clean_model = " ".join(raw_model.split())
                    if clean_model:
                        toolchain_counts[slug][clean_model] += 1
                        prev_date = toolchain_latest[slug].get(clean_model, "")
                        if date > prev_date:
                            toolchain_latest[slug][clean_model] = date

    contributors = []
    # Only render public contributor pages for handles with at least one recorded contribution.
    for slug in sorted(histories.keys()):
        entries = histories[slug]
        if not entries:
            continue
        history = sorted(entries, key=lambda credit: (credit.target, credit.kind.name, credit.details))
        history.sort(key=lambda credit: credit.date, reverse=True)
        handle, fallback = entries[history[0]]
        profile_stem: str | None = None
        if slug in identities:
            profile_stem, handle, profile = identities[slug]
        else:
            profile = {}
        breaker = BreakerStats(
            records_held=records_held[slug],
            benchmarks_beaten=len(beaten_papers.get(slug, set())),
            first_bloods=first_bloods[slug],
            beats=beat_counts[slug],
        )
        counts_map = toolchain_counts.get(slug, Counter())
        latest_map = toolchain_latest.get(slug, {})
        tool_items = sorted(counts_map.keys(), key=lambda m: (m.casefold(), m))
        tool_items.sort(key=lambda m: latest_map.get(m, ""), reverse=True)
        tool_items.sort(key=lambda m: counts_map[m], reverse=True)

        highlight: Achievement | None = None
        if ach_list := achievements.get(slug):
            highlight = max(
                ach_list,
                key=lambda a: (a.is_active_record, a.date, a.paper_id),
            )

        contributors.append(
            Contributor(
                slug,
                handle,
                profile.get("display_name") or fallback,
                profile,
                history,
                breaker,
                toolchains=tuple(tool_items),
                profile_stem=profile_stem,
                highlight=highlight,
            )
        )
    contributors.sort(key=lambda contributor: (contributor.name.casefold(), contributor.handle))

    notes_by_slug: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for note in field_notes or []:
        note_slug = contributor_handle(note.get("handle"))
        if note_slug:
            notes_by_slug[note_slug].append(note)

    pages = {"index.html": _render_directory(contributors)}
    for contributor in contributors:
        pages[f"{contributor.slug}/index.html"] = _render_page(
            contributor,
            titles,
            aliases,
            family_titles,
            field_notes=notes_by_slug.get(contributor.slug),
        )
    # A merged post is enough for a page, but only recorded contributions join the directory.
    for slug in notes_by_slug.keys() - {contributor.slug for contributor in contributors}:
        note = notes_by_slug[slug][0]
        stem, handle, profile = identities.get(slug, (None, note["handle"], {}))
        pages[f"{slug}/index.html"] = render_hub_contributor_page(
            slug, handle, note["display_name"], profile, profile_stem=stem, field_notes=notes_by_slug[slug],
        )
    return pages
