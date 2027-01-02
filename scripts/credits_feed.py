#!/usr/bin/env python3
"""Deterministic v1 `credits.json` exporter and validator for OneBetter / BeatArXiv.

Uses only the Python 3.12 standard library.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path, PurePosixPath
from typing import Any
from urllib.parse import quote, urlsplit

from contributor_pages import active_record_index
import schema_lite
from validate import DATE_RE, HIDDEN_CHARS_RE, ID_RE, JSON_PATH_RE, PROFILE_HANDLE_RE

REPO_ROOT = Path(__file__).resolve().parent.parent
PROJECT_SLUG = "onebetter"
PROJECT_NAME = "OneBetter"
PROJECT_URL = "https://onebetter.beatarxiv.org/"
PROJECT_HOST = "onebetter.beatarxiv.org"


def _collapse_text(raw: Any, max_len: int) -> str | None:
    if not isinstance(raw, str):
        return None
    cleaned = " ".join(raw.split())
    if not cleaned:
        return None
    if len(cleaned) <= max_len:
        return cleaned
    return cleaned[: max_len - 1].rstrip() + "…"


def _safe_artifact_stem(artifact: Any) -> str | None:
    if not isinstance(artifact, str) or not JSON_PATH_RE.fullmatch(artifact):
        return None
    rel = PurePosixPath(artifact)
    if rel.is_absolute() or ".." in rel.parts:
        return None
    stem = rel.stem.strip()
    if not stem or any(ch.isspace() for ch in stem):
        return None
    return stem


def _artifact_sha256(root: Path, paper_id: str, artifact: Any) -> str | None:
    if not (isinstance(artifact, str) and ID_RE.fullmatch(paper_id) and JSON_PATH_RE.fullmatch(artifact)):
        return None
    rel = PurePosixPath(artifact)
    if rel.is_absolute() or ".." in rel.parts:
        return None
    base_dir = (root / "papers" / paper_id).resolve()
    target = (base_dir / Path(*rel.parts)).resolve()
    try:
        target.relative_to(base_dir)
    except ValueError:
        return None
    if not target.is_file() or target.is_symlink():
        return None
    return hashlib.sha256(target.read_bytes()).hexdigest()


def _extract_identity(
    record: dict[str, Any],
    profiles: dict[str, dict[str, Any]],
) -> tuple[str, str | None, str | None]:
    """Return (attribution, lowercase_handle_or_none, display_name_or_none)."""
    raw_handle = record.get("handle")
    handle: str | None = None
    attribution = "claimed"
    if isinstance(raw_handle, str) and PROFILE_HANDLE_RE.fullmatch(raw_handle):
        handle = raw_handle.lower()
        explicit_attr = record.get("attribution")
        attribution = "claimed" if explicit_attr == "claimed" else "authenticated"

    display_name = _collapse_text(record.get("contributor"), 120)
    if display_name is None and handle is not None:
        profile = profiles.get(handle)
        if profile is None:
            for key, value in profiles.items():
                if key.lower() == handle:
                    profile = value
                    break
        if isinstance(profile, dict):
            display_name = _collapse_text(profile.get("display_name"), 120)

    return attribution, handle, display_name


def _unique_credit_id(base_id: str, seen: set[str], disambiguator: str) -> str:
    candidate = base_id
    if candidate in seen:
        candidate = f"{base_id}:{disambiguator}"
    suffix = 2
    while candidate in seen:
        candidate = f"{base_id}:{disambiguator}:{suffix}"
        suffix += 1
    seen.add(candidate)
    return candidate


def _format_beat_summary(paper: dict[str, Any], beat: dict[str, Any]) -> str:
    bound = paper.get("bound") or {}
    metric = _collapse_text(bound.get("metric_name"), 80) or "bound"
    base = bound.get("paper_baseline")
    val = beat.get("metric_value")
    if base is not None and val is not None:
        prefix = f"{base} → {val} ({metric})"
    elif val is not None:
        prefix = f"{val} ({metric})"
    else:
        prefix = metric
    detail = _collapse_text(beat.get("summary"), 700)
    if detail:
        return _collapse_text(f"{prefix}: {detail}", 1000) or prefix
    return _collapse_text(prefix, 1000) or "Verified improvement"


def _format_lit_summary(paper: dict[str, Any], record: dict[str, Any]) -> str:
    bound = paper.get("bound") or {}
    metric = _collapse_text(bound.get("metric_name"), 80) or "bound"
    val = record.get("metric_value")
    author = _collapse_text(record.get("author"), 120) or "published source"
    pub_date = _collapse_text(record.get("date"), 32)
    head = f"Literature record ({metric}: {val}, {author}" + (f", {pub_date})" if pub_date else ")")
    detail = _collapse_text(record.get("summary"), 700)
    if detail:
        return _collapse_text(f"{head}: {detail}", 1000) or head
    return _collapse_text(head, 1000) or "Literature record"


def _build_beat_highlight(
    paper: dict[str, Any],
    beat: dict[str, Any],
    *,
    is_active_record: bool,
    url: str,
) -> dict[str, Any] | None:
    bound = paper.get("bound") or {}
    metric_name = _collapse_text(bound.get("metric_name"), 48) or "bound"
    base = bound.get("paper_baseline")
    val = beat.get("metric_value")
    if val is None:
        return None
    metric = _collapse_text(f"{val} ({metric_name})", 80)
    if metric is None:
        return None
    highlight: dict[str, Any] = {
        "label": "Active record" if is_active_record else "Verified beat",
        "metric": metric,
        "visual_kind": "bound",
        "link": url,
    }
    if base is not None and base != val:
        delta = _collapse_text(f"{base} → {val}", 64)
        if delta is not None:
            highlight["delta"] = delta
    return highlight


def _make_entry(
    *,
    credit_id: str,
    kind: str,
    status: str,
    attribution: str,
    title: str,
    summary: str,
    url: str,
    result_id: str | None = None,
    handle: str | None = None,
    display_name: str | None = None,
    date: Any = None,
    model: Any = None,
    active_record: bool | None = None,
    target_id: str | None = None,
    artifact_sha256: str | None = None,
    highlight: dict[str, Any] | None = None,
) -> dict[str, Any]:
    entry: dict[str, Any] = {
        "id": credit_id,
        "kind": kind,
        "status": status,
        "attribution": attribution,
        "title": title,
        "summary": summary,
        "url": url,
    }
    if result_id is not None:
        entry["result_id"] = result_id
    if handle is not None:
        entry["handle"] = handle
    if display_name is not None:
        entry["display_name"] = display_name
    if isinstance(date, str) and DATE_RE.fullmatch(date):
        entry["date"] = date
    clean_model = _collapse_text(model, 160)
    if clean_model is not None:
        entry["model"] = clean_model
    if active_record is not None:
        entry["active_record"] = active_record
    if target_id is not None:
        entry["target_id"] = target_id
    if artifact_sha256 is not None:
        entry["artifact_sha256"] = artifact_sha256
    if highlight is not None:
        entry["highlight"] = highlight
    return entry


def build_credits_feed(
    papers: list[dict[str, Any]],
    *,
    profiles: dict[str, dict[str, Any]] | None = None,
    root: Path = REPO_ROOT,
) -> dict[str, Any]:
    """Build the deterministic v1 `credits.json` payload for OneBetter."""
    profile_map = profiles or {}
    contributions: list[dict[str, Any]] = []
    seen_ids: set[str] = set()

    for paper in sorted(papers, key=lambda p: str(p.get("id") or "")):
        paper_id = str(paper["id"])
        title = _collapse_text(paper.get("title"), 240) or paper_id
        url = f"{PROJECT_URL}problems/{quote(paper_id, safe='')}/"
        rec_idx = active_record_index(paper)

        for idx, beat in enumerate(paper.get("verified_improvements") or []):
            stem = _safe_artifact_stem(beat.get("artifact"))
            token = stem if stem is not None else f"idx{idx}"
            attribution, handle, display_name = _extract_identity(beat, profile_map)
            credit_id = _unique_credit_id(
                f"beat:{paper_id}:{token}", seen_ids, handle or str(idx)
            )
            result_id = f"artifact:{paper_id}:{token}"
            is_active = idx == rec_idx
            contributions.append(
                _make_entry(
                    credit_id=credit_id,
                    result_id=result_id,
                    kind="beat",
                    status="verified",
                    attribution=attribution,
                    title=title,
                    summary=_format_beat_summary(paper, beat),
                    url=url,
                    handle=handle,
                    display_name=display_name,
                    date=beat.get("date"),
                    model=beat.get("model"),
                    active_record=is_active,
                    target_id=paper_id,
                    artifact_sha256=_artifact_sha256(root, paper_id, beat.get("artifact")),
                    highlight=_build_beat_highlight(
                        paper, beat, is_active_record=is_active, url=url
                    ),
                )
            )

        for idx, rec in enumerate(paper.get("literature_records") or []):
            reporter = rec.get("reported_by")
            if not isinstance(reporter, dict):
                continue
            stem = _safe_artifact_stem(rec.get("artifact"))
            token = stem if stem is not None else f"idx{idx}"
            attribution, handle, display_name = _extract_identity(reporter, profile_map)
            credit_id = _unique_credit_id(
                f"literature:{paper_id}:{token}", seen_ids, handle or str(idx)
            )
            contributions.append(
                _make_entry(
                    credit_id=credit_id,
                    kind="literature",
                    status="reported",
                    attribution=attribution,
                    title=title,
                    summary=_format_lit_summary(paper, rec),
                    url=url,
                    handle=handle,
                    display_name=display_name,
                    date=reporter.get("date"),
                    target_id=paper_id,
                    artifact_sha256=_artifact_sha256(root, paper_id, rec.get("artifact")),
                )
            )

        role_specs = (
            ("scouted_by", "scout", "Scouted benchmark from literature"),
            ("formalized_by", "formalizer", "Formalized benchmark and standalone verifier"),
            ("audited_by", "audit", "Audited benchmark definition and verifier"),
        )
        for field, kind, summary_text in role_specs:
            credit = paper.get(field)
            if not isinstance(credit, dict):
                continue
            attribution, handle, display_name = _extract_identity(credit, profile_map)
            token = handle if handle is not None else "0"
            credit_id = _unique_credit_id(f"{kind}:{paper_id}:{token}", seen_ids, "0")
            contributions.append(
                _make_entry(
                    credit_id=credit_id,
                    kind=kind,
                    status="reported",
                    attribution=attribution,
                    title=title,
                    summary=summary_text,
                    url=url,
                    handle=handle,
                    display_name=display_name,
                    date=credit.get("date"),
                    target_id=paper_id,
                )
            )

    # Deterministic order: (date desc, id asc), with undated items after dated ones.
    contributions.sort(key=lambda item: item["id"])
    contributions.sort(key=lambda item: item.get("date") or "", reverse=True)

    return {
        "schema_version": 1,
        "project": PROJECT_SLUG,
        "project_name": PROJECT_NAME,
        "project_url": PROJECT_URL,
        "contributions": contributions,
    }


def render_credits_json(
    papers: list[dict[str, Any]],
    *,
    profiles: dict[str, dict[str, Any]] | None = None,
    root: Path = REPO_ROOT,
) -> str:
    """Serialize the deterministic v1 `credits.json` feed."""
    payload = build_credits_feed(papers, profiles=profiles, root=root)
    return json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False) + "\n"


def validate_credits_feed(
    data: Any,
    *,
    expected_host: str | None = None,
    expected_project: str | None = None,
    schema_dir: Path | None = None,
) -> list[str]:
    """Validate a v1 `credits.json` document against schema and host/uniqueness invariants."""
    sdir = str(schema_dir) if schema_dir is not None else str(schema_lite.SCHEMA_DIR)
    schema = schema_lite.load_schema("credits.schema.json", sdir)
    errors = schema_lite.validate(data, schema, schema_dir=sdir)
    if errors or not isinstance(data, dict):
        return errors

    if expected_project is not None and data.get("project") != expected_project:
        errors.append(f"project {data.get('project')!r} does not match expected {expected_project!r}")

    if expected_host is not None:
        norm_host = expected_host.lower().rstrip(".")
        proj_host = (urlsplit(data["project_url"]).hostname or "").lower().rstrip(".")
        if proj_host != norm_host:
            errors.append(f"project_url host {proj_host!r} does not match allowed host {norm_host!r}")

    seen_ids: set[str] = set()
    for idx, item in enumerate(data.get("contributions") or []):
        cid = item["id"]
        if cid in seen_ids:
            errors.append(f"contributions[{idx}]: duplicate credit id {cid!r}")
        seen_ids.add(cid)
        if expected_host is not None:
            norm_host = expected_host.lower().rstrip(".")
            item_host = (urlsplit(item["url"]).hostname or "").lower().rstrip(".")
            if item_host != norm_host:
                errors.append(
                    f"contributions[{idx}]: url host {item_host!r} does not match allowed host {norm_host!r}"
                )
        hl = item.get("highlight")
        if isinstance(hl, dict):
            for text_field in ("label", "metric", "delta"):
                if text_field in hl:
                    raw_val = hl[text_field]
                    if (
                        not isinstance(raw_val, str)
                        or not raw_val.strip()
                        or "\n" in raw_val
                        or "\r" in raw_val
                        or "\t" in raw_val
                        or HIDDEN_CHARS_RE.search(raw_val) is not None
                    ):
                        errors.append(
                            f"contributions[{idx}].highlight.{text_field} must be non-empty single-line plain text"
                        )
            hl_link = hl.get("link")
            if isinstance(hl_link, str):
                parts = urlsplit(hl_link)
                if parts.scheme != "https" or not parts.hostname or parts.username is not None:
                    errors.append(f"contributions[{idx}].highlight.link must be a clean https:// URL")
                elif expected_host is not None:
                    norm_host = expected_host.lower().rstrip(".")
                    hl_host = (parts.hostname or "").lower().rstrip(".")
                    if hl_host != norm_host:
                        errors.append(
                            f"contributions[{idx}].highlight.link host {hl_host!r} does not match allowed host {norm_host!r}"
                        )
    return errors
