#!/usr/bin/env python3
"""Validate all BeatArXiv papers, SHA-256 baseline pins, verifier self-tests, and privacy rules.

    python3 scripts/validate.py                    # every check except running the verifiers
    python3 scripts/validate.py --verifiers <id>   # also replay one benchmark
    python3 scripts/validate.py --verifiers        # also replay every benchmark, as CI does (minutes)

Zero third-party dependencies (Python 3.10+ standard library only).
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import math
import re
import subprocess
import sys
from collections.abc import Iterable
from pathlib import Path
from typing import Any, NamedTuple
from urllib.parse import urlsplit

import schema_lite

REPO_ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = REPO_ROOT / "schemas" / "paper.schema.json"
PROFILE_SCHEMA_PATH = REPO_ROOT / "schemas" / "profile.schema.json"


def _load_schema_enums(schema_path: Path = SCHEMA_PATH) -> dict[str, set[str]]:
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    props = schema["properties"]
    return {
        "statuses": set(props["status"]["enum"]),
        "difficulties": set(props["difficulty"]["enum"]),
        "directions": set(props["bound"]["properties"]["direction"]["enum"]),
        "verif_kinds": set(props["verification"]["properties"]["kind"]["enum"]),
    }


def _load_profile_rules(
    schema_path: Path = PROFILE_SCHEMA_PATH,
) -> tuple[re.Pattern[str], dict[str, re.Pattern[str]], dict[str, Any], dict[str, Any]]:
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    handle_re = re.compile(schema["properties"]["handle"]["pattern"])
    link_res = {
        k: re.compile(v["pattern"])
        for k, v in schema["properties"]["links"]["properties"].items()
    }
    return handle_re, link_res, schema["properties"]["bio"], schema["properties"]["aliases"]


def _load_profile_link_max_lengths(schema_path: Path = PROFILE_SCHEMA_PATH) -> dict[str, int]:
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    return {
        k: int(v["maxLength"])
        for k, v in schema["properties"]["links"]["properties"].items()
        if "maxLength" in v
    }


def _load_profile_lab_rules(schema_path: Path = PROFILE_SCHEMA_PATH) -> tuple[re.Pattern[str], dict[str, Any]]:
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    props = schema["properties"]
    return re.compile(props["featured_problem"]["pattern"]), props["agents"]


_ENUMS = _load_schema_enums()
VALID_STATUSES = _ENUMS["statuses"]
VALID_DIFFICULTIES = _ENUMS["difficulties"]
VALID_DIRECTIONS = _ENUMS["directions"]
VALID_VERIF_KINDS = _ENUMS["verif_kinds"]
PROFILE_HANDLE_RE, PROFILE_LINK_PATTERNS, PROFILE_BIO_RULE, PROFILE_ALIASES_RULE = _load_profile_rules()
PROFILE_LINK_MAX_LENGTHS = _load_profile_link_max_lengths()
PROFILE_FEATURED_PROBLEM_RE, PROFILE_AGENTS_RULE = _load_profile_lab_rules()

PLACEHOLDER_WEBSITE_HOSTS = frozenset({
    "example.com",
    "example.org",
    "example.net",
    "localhost",
})
PLACEHOLDER_WEBSITE_SUFFIXES = (
    ".example.com",
    ".example.org",
    ".example.net",
    ".example",
    ".invalid",
    ".local",
    ".localhost",
    ".test",
)


def is_valid_orcid(orcid: Any) -> bool:
    """Validate ORCID syntax and ISO 7064 Mod 11-2 checksum, rejecting all-zero placeholders."""
    pat = PROFILE_LINK_PATTERNS.get("orcid")
    if not isinstance(orcid, str) or (pat is not None and not pat.fullmatch(orcid)):
        return False
    digits = orcid.replace("-", "")
    if digits[:-1] == "0" * 15:
        return False
    total = 0
    for ch in digits[:-1]:
        total = (total + int(ch)) * 2
    result = (12 - (total % 11)) % 11
    expected = "X" if result == 10 else str(result)
    return digits[-1] == expected


def is_valid_profile_website(url: Any) -> bool:
    """Validate profile website HTTPS URL, length cap, and reject placeholder/local domains."""
    pat = PROFILE_LINK_PATTERNS.get("website")
    max_len = PROFILE_LINK_MAX_LENGTHS.get("website")
    if not isinstance(url, str):
        return False
    if pat is not None and not pat.fullmatch(url):
        return False
    if max_len is not None and len(url) > max_len:
        return False
    try:
        host = (urlsplit(url).hostname or "").lower().rstrip(".")
    except ValueError:
        return False
    if not host or host in PLACEHOLDER_WEBSITE_HOSTS:
        return False
    if any(host.endswith(suffix) for suffix in PLACEHOLDER_WEBSITE_SUFFIXES):
        return False
    return True


def github_link_matches_handle(url: Any, handle: Any) -> bool:
    """Return True iff links.github matches the profile handle (case-insensitive)."""
    pat = PROFILE_LINK_PATTERNS.get("github")
    if not isinstance(url, str) or not isinstance(handle, str) or not handle:
        return False
    if pat is not None and not pat.fullmatch(url):
        return False
    try:
        login = urlsplit(url).path.strip("/")
    except ValueError:
        return False
    return bool(login) and login.casefold() == handle.casefold()

ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{2,63}$")
ARXIV_ID_RE = re.compile(r"^[0-9]{4}\.[0-9]{4,5}(v[0-9]+)?$")
ARXIV_URL_RE = re.compile(r"^https://arxiv\.org/abs/[0-9]{4}\.[0-9]{4,5}(v[0-9]+)?$")
CAT_RE = re.compile(r"^[a-z-]+(\.[A-Za-z-]+)?$")
TAG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,31}$")
URL_RE = re.compile(r"^https?://\S+$")
HTTPS_URL_RE = re.compile(r"^https://\S+$")
DOI_RE = re.compile(r"^10\.[0-9]{4,9}/\S+$")
DATE_RE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
PY_PATH_RE = re.compile(r"^[A-Za-z0-9_./-]+\.py$")
JSON_PATH_RE = re.compile(r"^[A-Za-z0-9_./-]+\.json$")
METRIC_ARG_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_,.=-]{0,63}$|^--[a-z][a-z0-9-]{0,31}$")

FORBIDDEN_PRIVACY_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("personal Linux home path", re.compile(r"/" + "home" + r"/[a-z0-9_.-]+", re.IGNORECASE)),
    ("personal macOS home path", re.compile(r"/" + "Users" + r"/[a-z0-9_.-]+")),
    ("HPC scratch path", re.compile(r"/" + "scratch" + r"/[a-z0-9_.-]+", re.IGNORECASE)),
    ("GitHub personal token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9_]{20,}\b")),
    ("OpenAI/Anthropic API key", re.compile(r"\bsk-(?:proj-|ant-)?[A-Za-z0-9_-]{20,}\b")),
    ("private key header", re.compile(r"-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----")),
]

# Control characters, and the invisible and text-direction marks that can make text read differently from its source.
# Zero-width joiners are allowed, because real names use them.
HIDDEN_CHARS_RE = re.compile("[\x00-\x08\x0b-\x1f\x7f-\x9f\u200b\u200e\u200f\u2028-\u202e\u2060-\u2069\ufeff]")

TEXT_EXTENSIONS = {
    ".md", ".txt", ".json", ".jsonl", ".csv", ".tsv", ".yaml", ".yml",
    ".py", ".html", ".css", ".js", ".cff", ".toml", ".sh", "",
}


class StrictJSONError(ValueError):
    """Raised on duplicate JSON keys or non-finite numbers."""


def _no_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj: dict[str, Any] = {}
    for k, v in pairs:
        if k in obj:
            raise StrictJSONError(f"duplicate JSON key {k!r}")
        obj[k] = v
    return obj


def _reject_nonfinite_constant(token: str) -> Any:
    raise StrictJSONError(f"non-standard JSON numeric constant {token!r}")


def _parse_finite_float(token: str) -> float:
    val = float(token)
    if not math.isfinite(val):
        raise StrictJSONError(f"non-finite JSON float {token!r}")
    return val


def load_json_strict(text: str) -> Any:
    """Parse JSON while rejecting duplicate keys and NaN/Infinity/overflow floats."""
    return json.loads(
        text,
        object_pairs_hook=_no_duplicate_keys,
        parse_constant=_reject_nonfinite_constant,
        parse_float=_parse_finite_float,
    )


def _is_num(x: Any) -> bool:
    if isinstance(x, bool):
        return False
    if isinstance(x, int):
        return True
    if isinstance(x, float):
        return math.isfinite(x)
    return False


def _is_valid_date(val: Any) -> bool:
    if not isinstance(val, str) or not DATE_RE.match(val):
        return False
    try:
        datetime.date.fromisoformat(val)
    except ValueError:
        return False
    return True


def _is_safe_rel_json(val: Any) -> bool:
    if not isinstance(val, str) or not JSON_PATH_RE.match(val):
        return False
    p = Path(val)
    return not p.is_absolute() and ".." not in p.parts


def _safe_relpath(rel: str, pdir: Path) -> Path | None:
    p = Path(rel)
    if p.is_absolute() or ".." in p.parts:
        return None
    resolved = (pdir / p).resolve()
    try:
        resolved.relative_to(pdir.resolve())
    except ValueError:
        return None
    return resolved


def validate_paper_data(data: Any, expected_id: str, check_frontier_fields: bool = True) -> list[str]:
    """Validate a paper record. With check_frontier_fields=False, skip check_frontier."""
    if not isinstance(data, dict):
        return ["root must be a JSON object"]

    schema_dir = str(SCHEMA_PATH.parent)
    schema = schema_lite.load_schema("paper.schema.json", schema_dir)
    errors: list[str] = schema_lite.validate(data, schema, "", schema, schema_dir)

    pid = data.get("id")
    if not isinstance(pid, str) or not ID_RE.match(pid):
        errors.append(f"invalid id: {pid!r}")
    elif pid != expected_id:
        errors.append(f"id {pid!r} does not match folder name {expected_id!r}")

    aid = data.get("arxiv_id")
    aurl = data.get("arxiv_url")
    if isinstance(aid, str) and isinstance(aurl, str) and not aurl.endswith(aid):
        errors.append(f"arxiv_url {aurl!r} does not match arxiv_id {aid!r}")

    pdate = data.get("published_date")
    if not _is_valid_date(pdate):
        errors.append(f"published_date must be a valid YYYY-MM-DD calendar date, got {pdate!r}")

    status = data.get("status")
    if not isinstance(status, str) or status not in VALID_STATUSES:
        errors.append(f"invalid status: {status!r}")

    diff = data.get("difficulty")
    if diff is not None and (not isinstance(diff, str) or diff not in VALID_DIFFICULTIES):
        errors.append(f"invalid difficulty: {diff!r} (expected one of {sorted(VALID_DIFFICULTIES)})")

    bound = data.get("bound")
    if isinstance(bound, dict):
        direction = bound.get("direction")
        if not isinstance(direction, str) or direction not in VALID_DIRECTIONS:
            errors.append(f"bound.direction invalid: {direction!r}")
        for nk in ("paper_baseline", "best_verified", "next_target"):
            if nk in bound and not _is_num(bound[nk]):
                errors.append(f"bound.{nk} must be a finite number")
        opp = bound.get("opposite_bound")
        if opp is not None:
            if not _is_num(opp):
                errors.append("bound.opposite_bound must be a finite number")
            elif _is_num(bound.get("best_verified")):
                if direction == "maximize" and opp < bound["best_verified"]:
                    errors.append("bound.opposite_bound must be >= best_verified for maximize")
                elif direction == "minimize" and opp > bound["best_verified"]:
                    errors.append("bound.opposite_bound must be <= best_verified for minimize")
        step = bound.get("target_step")
        if step is not None and (not _is_num(step) or step <= 0):
            errors.append("bound.target_step must be a positive finite number")

    verif = data.get("verification")
    if isinstance(verif, dict):
        margs = verif.get("metric_args")
        if margs is not None and (
            not isinstance(margs, list) or any(not isinstance(a, str) or not METRIC_ARG_RE.match(a) for a in margs)
        ):
            errors.append("verification.metric_args must be a list of simple CLI tokens")
        vkind = verif.get("kind")
        if not isinstance(vkind, str) or vkind not in VALID_VERIF_KINDS:
            errors.append(f"verification.kind invalid: {vkind!r}")
        if verif.get("pins") is not None and not _is_safe_rel_json(verif["pins"]):
            errors.append(f"verification.pins invalid: {verif.get('pins')!r}")
        if verif.get("witness_example") is not None and not _is_safe_rel_json(verif["witness_example"]):
            errors.append(f"verification.witness_example invalid: {verif.get('witness_example')!r}")

    tags = data.get("tags")
    if (
        not isinstance(tags, list)
        or not (1 <= len(tags) <= 10)
        or any(not isinstance(t, str) or not TAG_RE.match(t) for t in tags)
        or len(set(tags)) != len(tags)
    ):
        errors.append("tags must be 1..10 unique kebab-case strings")

    for role_field in ("scouted_by", "formalized_by", "audited_by"):
        rc = data.get(role_field)
        if rc is not None:
            if not isinstance(rc, dict) or set(rc.keys()) != {"contributor", "handle", "date"}:
                errors.append(f"{role_field} must have keys contributor, handle, date")
            elif not _is_valid_date(rc.get("date")):
                errors.append(f"{role_field}.date must be a valid YYYY-MM-DD calendar date")

    fsi = data.get("first_stated_in")
    if isinstance(fsi, dict):
        rb = fsi.get("reported_by")
        if isinstance(rb, dict) and not _is_valid_date(rb.get("date")):
            errors.append("first_stated_in.reported_by.date must be a valid YYYY-MM-DD calendar date")

    rels = data.get("relations")
    if isinstance(rels, list):
        for idx, rel in enumerate(rels):
            if isinstance(rel, dict):
                rb = rel.get("reported_by")
                if isinstance(rb, dict) and not _is_valid_date(rb.get("date")):
                    errors.append(f"relations[{idx}].reported_by.date must be a valid YYYY-MM-DD calendar date")

    anote = data.get("author_note")
    if isinstance(anote, dict):
        if not _is_valid_date(anote.get("date")):
            errors.append("author_note.date must be a valid YYYY-MM-DD calendar date")
        atext = anote.get("text")
        if isinstance(atext, str) and (not atext.strip() or len(atext) > 500):
            errors.append("author_note.text must be non-empty plain text (<= 500 chars)")
        aurl = anote.get("url")
        if aurl is not None and (not isinstance(aurl, str) or not HTTPS_URL_RE.match(aurl)):
            errors.append("author_note.url must be an https:// URL")
        ahandle = anote.get("handle")
        if ahandle is not None and (not isinstance(ahandle, str) or not PROFILE_HANDLE_RE.match(ahandle)):
            errors.append(f"author_note.handle invalid: {ahandle!r}")

    sources = data.get("sources")
    if isinstance(sources, list):
        valid_kinds = {"arxiv", "zenodo", "doi", "journal", "preprint", "oeis", "other"}
        for idx, src in enumerate(sources):
            if not isinstance(src, dict):
                continue
            skind = src.get("kind")
            if not isinstance(skind, str) or skind not in valid_kinds:
                errors.append(f"sources[{idx}].kind invalid: {skind!r}")

    seen_artifacts: set[str] = set()  # One witness file backs one record.
    lit = data.get("literature_records")
    if isinstance(lit, list):
        seen_lit_doi_val: set[tuple[str, Any]] = set()
        seen_lit_url_val: set[tuple[str, Any]] = set()
        seen_lit_author_date_val: set[tuple[str, str, Any]] = set()
        for idx, rec in enumerate(lit):
            if not isinstance(rec, dict):
                continue
            if not _is_num(rec.get("metric_value")):
                errors.append(f"literature_records[{idx}].metric_value must be a finite number")
            if not _is_valid_date(rec.get("date")):
                errors.append(f"literature_records[{idx}].date must be a valid YYYY-MM-DD calendar date")
            if rec.get("source_url") is not None and (
                not isinstance(rec["source_url"], str) or not URL_RE.match(rec["source_url"])
            ):
                errors.append(f"literature_records[{idx}].source_url invalid")
            if rec.get("doi") is not None and (not isinstance(rec["doi"], str) or not DOI_RE.match(rec["doi"])):
                errors.append(f"literature_records[{idx}].doi invalid")
            rb = rec.get("reported_by")
            if rb is not None and (
                not isinstance(rb, dict)
                or set(rb.keys()) != {"contributor", "handle", "date"}
                or not _is_valid_date(rb.get("date"))
            ):
                errors.append(f"literature_records[{idx}].reported_by invalid")
            has_url = isinstance(rec.get("source_url"), str) and bool(rec["source_url"].strip())
            has_doi = isinstance(rec.get("doi"), str) and bool(rec["doi"].strip())
            if not has_url and not has_doi:
                errors.append(f"literature_records[{idx}] needs a source_url or doi")
            art = rec.get("artifact")
            if not _is_safe_rel_json(art):
                errors.append(f"literature_records[{idx}] needs an artifact (a replayable relative JSON witness file)")
            else:
                norm_art = Path(art).as_posix()
                if norm_art in seen_artifacts:
                    errors.append(f"literature_records[{idx}] duplicates artifact {norm_art!r}")
                else:
                    seen_artifacts.add(norm_art)
            mval = rec.get("metric_value")
            if _is_num(mval):
                if has_doi:
                    key_doi = (rec["doi"].strip().lower(), mval)
                    if key_doi in seen_lit_doi_val:
                        errors.append(f"literature_records[{idx}] duplicates existing record for doi {rec['doi']!r} and value {mval}")
                    else:
                        seen_lit_doi_val.add(key_doi)
                if has_url:
                    key_url = (rec["source_url"].strip(), mval)
                    if key_url in seen_lit_url_val:
                        errors.append(f"literature_records[{idx}] duplicates existing record for source_url {rec['source_url']!r} and value {mval}")
                    else:
                        seen_lit_url_val.add(key_url)
                if isinstance(rec.get("author"), str) and isinstance(rec.get("date"), str):
                    key_ad = (rec["author"].strip().lower(), rec["date"], mval)
                    if key_ad in seen_lit_author_date_val:
                        errors.append(f"literature_records[{idx}] duplicates existing record for author/date/value {key_ad!r}")
                    else:
                        seen_lit_author_date_val.add(key_ad)

    vi = data.get("verified_improvements")
    if isinstance(vi, list):
        for idx, item in enumerate(vi):
            if not isinstance(item, dict):
                continue
            if not _is_num(item.get("metric_value")):
                errors.append(f"verified_improvements[{idx}].metric_value must be a finite number")
            if not _is_valid_date(item.get("date")):
                errors.append(f"verified_improvements[{idx}].date must be a valid YYYY-MM-DD calendar date")
            if item.get("code_url") is not None and (
                not isinstance(item["code_url"], str) or not HTTPS_URL_RE.match(item["code_url"])
            ):
                errors.append(f"verified_improvements[{idx}].code_url must be an https:// URL")
            art = item.get("artifact")
            if not _is_safe_rel_json(art):
                errors.append(f"verified_improvements[{idx}] needs an artifact (a replayable witness file)")
            else:
                norm_art = Path(art).as_posix()
                if norm_art in seen_artifacts:
                    errors.append(f"verified_improvements[{idx}] uses artifact {norm_art!r}, which already backs another record")
                seen_artifacts.add(norm_art)

    searches = data.get("searches")
    if isinstance(searches, list):
        for idx, item in enumerate(searches):
            if isinstance(item, dict) and not _is_valid_date(item.get("date")):
                errors.append(f"searches[{idx}].date must be a valid YYYY-MM-DD calendar date")

    if "problem" not in data:
        errors.append("missing problem (family + params); see docs/rfcs/0002-problem-identity.md")

    errors = list(dict.fromkeys(errors))
    if not errors and check_frontier_fields:
        errors.extend(check_frontier(data))
    return errors


# --- Problem identity (RFC 0002) -------------------------------------------------

# Fields checked against their paper.schema.json subschemas by schema_lite.
IDENTITY_FIELDS = ("problem", "aliases", "xrefs", "first_stated_in", "relations")


def validate_identity_fields(data: dict[str, Any], schema_dir: Path = SCHEMA_PATH.parent) -> list[str]:
    """Validate the identity fields of one paper record against the paper schema."""
    schema = schema_lite.load_schema("paper.schema.json", str(schema_dir))
    errors: list[str] = []
    if "problem" not in data:
        errors.append("missing problem (family + params); see docs/rfcs/0002-problem-identity.md")
    for field in IDENTITY_FIELDS:
        if field in data:
            errors.extend(schema_lite.validate(data[field], schema["properties"][field], field, schema, str(schema_dir)))
    return errors


def _is_string_param(p: dict[str, Any]) -> bool:
    return p.get("type") == "string" or "enum" in p


def derive_problem_id(problem: dict[str, Any], family: dict[str, Any]) -> str:
    """<family>-<name><int>-<enum>... in the family's declared parameter order."""
    parts = [family["family"]]
    for p in family["params"]:
        val = problem["params"][p["name"]]
        parts.append(str(val) if _is_string_param(p) else f"{p['name']}{val}")
    return "-".join(parts)


def msc_ancestors(code: str) -> list[str]:
    """MSC2020 hierarchy is positional: 05D10 -> 05Dxx -> 05-XX."""
    if code.endswith("-XX"):
        return []
    top = f"{code[:2]}-XX"
    if code[2] == "-" or code.endswith("xx"):
        return [top]
    return [f"{code[:3]}xx", top]


def load_families(root: Path = REPO_ROOT) -> tuple[dict[str, dict[str, Any]], list[str]]:
    """Load and validate families/<family>.json files."""
    schema_dir = str(root / "schemas")
    schema = schema_lite.load_schema("family.schema.json", schema_dir)
    families: dict[str, dict[str, Any]] = {}
    errors: list[str] = []
    for path in sorted((root / "families").glob("*.json")):
        rel = path.relative_to(root)
        try:
            fam = load_json_strict(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, StrictJSONError) as exc:
            errors.append(f"{rel}: invalid JSON ({exc})")
            continue
        errs = schema_lite.validate(fam, schema, "", schema, schema_dir)
        if not errs and fam["family"] != path.stem:
            errs.append(f"family {fam['family']!r} does not match file name")
        if not errs:
            int_params = {p["name"] for p in fam["params"] if not _is_string_param(p)}
            for idx, c in enumerate(fam.get("constraints") or []):
                refs = [c["param"], c["of"], *c.get("when_equal", [])]
                if any(name not in int_params for name in refs):
                    errs.append(f"constraints[{idx}] must reference integer params in {sorted(int_params)}")
        errors.extend(f"{rel}: {e}" for e in errs)
        if not errs:
            families[fam["family"]] = fam
    return families, errors


def check_identity(papers: dict[str, dict[str, Any]], families: dict[str, dict[str, Any]]) -> list[str]:
    """Cross-benchmark identity checks.

    papers maps folder name to paper record. Checks that each id is derived from its
    problem, that ids and aliases are globally unique, that each outside identifier names
    at most one benchmark, and that relations point at existing benchmarks.
    """
    errors: list[str] = []
    owner: dict[str, str] = {}  # id or alias -> folder
    for folder, data in papers.items():
        if not isinstance(data, dict):
            continue
        prob = data.get("problem")
        if not isinstance(prob, dict):
            continue
        fam_name = prob.get("family")
        fam = families.get(fam_name) if isinstance(fam_name, str) else None
        if fam is None:
            errors.append(f"{folder}: unknown problem family {fam_name!r} (add families/<family>.json)")
            continue
        want = [p["name"] for p in fam["params"]]
        params = prob.get("params", {})
        if not isinstance(params, dict):
            errors.append(f"{folder}: problem.params must be an object")
            continue
        if sorted(params) != sorted(want):
            errors.append(f"{folder}: params {sorted(params)} must be exactly {want} for family {fam['family']!r}")
            continue
        param_type_err = False
        for p in fam["params"]:
            val = params[p["name"]]
            if _is_string_param(p):
                if not isinstance(val, str) or ("enum" in p and val not in p["enum"]):
                    errors.append(f"{folder}: param {p['name']}={val!r} must be one of {p.get('enum')}")
                    param_type_err = True
            else:
                if not (isinstance(val, int) and not isinstance(val, bool)):
                    errors.append(f"{folder}: param {p['name']}={val!r} must be an integer")
                    param_type_err = True
                    continue
                if "minimum" in p and val < p["minimum"]:
                    errors.append(f"{folder}: param {p['name']}={val} is below its minimum {p['minimum']}")
                parity = p.get("parity")
                if parity == "even" and val % 2 != 0:
                    errors.append(f"{folder}: param {p['name']}={val} must be even (normalized)")
                elif parity == "odd" and val % 2 == 0:
                    errors.append(f"{folder}: param {p['name']}={val} must be odd (normalized)")
        if not param_type_err:
            for c in fam.get("constraints") or []:
                tie = c.get("when_equal")
                if tie and params[tie[0]] != params[tie[1]]:
                    continue
                lhs, rhs = params[c["param"]], params[c["of"]]
                kind = c["kind"]
                ok = (lhs <= rhs) if kind == "lte" else (lhs < rhs) if kind == "lt" else (2 * lhs <= rhs)
                if not ok:
                    note = f" ({c['note']})" if c.get("note") else ""
                    errors.append(
                        f"{folder}: param {c['param']}={lhs} violates constraint {kind} {c['of']}={rhs}{note}"
                    )
            derived = derive_problem_id(prob, fam)
            if data.get("id") != derived:
                errors.append(f"{folder}: id {data.get('id')!r} must be the derived problem id {derived!r}")
        raw_aliases = data.get("aliases")
        alias_names = [a for a in raw_aliases if isinstance(a, str)] if isinstance(raw_aliases, list) else []
        pid_val = data.get("id")
        names = ([pid_val] if isinstance(pid_val, str) else []) + alias_names
        for name in names:
            if name in owner and owner[name] != folder:
                errors.append(f"{folder}: id or alias {name!r} is already used by {owner[name]}")
            owner.setdefault(name, folder)

    seen_xref: dict[tuple[str, str], str] = {}
    for folder, data in papers.items():
        if not isinstance(data, dict):
            continue
        prob = data.get("problem")
        fam_name = prob.get("family") if isinstance(prob, dict) else None
        fam = families.get(fam_name) if isinstance(fam_name, str) else None
        fam_xrefs = (fam.get("xrefs") or {}) if fam else {}
        xrefs = data.get("xrefs")
        if isinstance(xrefs, dict):
            for key, value in xrefs.items():
                if not isinstance(key, str) or not isinstance(value, str):
                    continue
                if fam_xrefs.get(key) == value:
                    errors.append(
                        f"{folder}: xrefs.{key}={value!r} already names the whole family "
                        f"(families/{fam['family']}.json); a benchmark xref must name this one instance"
                    )
                    continue
                other = seen_xref.setdefault((key, value), folder)
                if other != folder:
                    errors.append(f"{folder}: xrefs.{key}={value!r} already names {other}; one outside id, one benchmark")
        rels = data.get("relations")
        if isinstance(rels, list):
            for idx, rel in enumerate(rels):
                if not isinstance(rel, dict):
                    continue
                tval = rel.get("target")
                target = owner.get(tval) if isinstance(tval, str) else None
                if target is None:
                    errors.append(f"{folder}: relations[{idx}].target {tval!r} is not a known benchmark")
                elif target == folder:
                    errors.append(f"{folder}: relations[{idx}] points at itself")
    return errors


# --- Which earlier records a result used ------------------------------------------


class Improvement(NamedTuple):
    """A verified improvement and its place in its benchmark's append-only list."""

    benchmark: str
    position: int
    record: dict[str, Any]


def _improvements(paper: Any) -> list[Improvement]:
    records = paper.get("verified_improvements") if isinstance(paper, dict) else None
    if not isinstance(records, list) or not isinstance(paper.get("id"), str):
        return []
    return [Improvement(paper["id"], i, rec) for i, rec in enumerate(records) if isinstance(rec, dict)]


def index_improvements(papers: Iterable[Any]) -> dict[tuple[str, str], Improvement]:
    """Find each verified improvement by benchmark id (or former id) and artifact path."""
    index: dict[tuple[str, str], Improvement] = {}
    for paper in papers:
        for item in _improvements(paper):
            aliases = paper.get("aliases")
            for name in [item.benchmark, *(aliases if isinstance(aliases, list) else [])]:
                artifact = item.record.get("artifact")
                if isinstance(name, str) and isinstance(artifact, str):
                    index.setdefault((name, artifact), item)
    return index


def check_builds_on(papers: Iterable[Any]) -> list[str]:
    """Check that every builds_on entry names a different, earlier verified improvement."""
    papers = list(papers)
    index = index_improvements(papers)
    errors: list[str] = []
    for paper in papers:
        for item in _improvements(paper):
            refs = item.record.get("builds_on")
            seen: set[tuple[str, int]] = set()
            for n, ref in enumerate(refs if isinstance(refs, list) else []):
                target, artifact = (ref.get("target"), ref.get("artifact")) if isinstance(ref, dict) else (None, None)
                if not isinstance(target, str) or not isinstance(artifact, str):
                    continue  # The schema reports the shape.
                where = f"{item.benchmark}: verified_improvements[{item.position}].builds_on[{n}]"
                found = index.get((target, artifact))
                if found is None:
                    errors.append(f"{where}: {target} has no verified improvement with artifact {artifact!r}")
                    continue
                if found.benchmark == item.benchmark:
                    earlier = found.position < item.position
                else:
                    earlier = str(found.record.get("date")) <= str(item.record.get("date"))
                if not earlier:
                    errors.append(f"{where}: {target} {artifact!r} is not an earlier record")
                if found[:2] in seen:
                    errors.append(f"{where}: {target} {artifact!r} is listed twice")
                seen.add(found[:2])
    return errors


def resolve_paper_id(root: Path, name: str) -> str | None:
    """Map a benchmark id or a former id (alias) to the current folder name."""
    if ID_RE.match(name) and (root / "papers" / name / "paper.json").is_file():
        return name
    for pjson in sorted((root / "papers").glob("*/paper.json")):
        try:
            data = load_json_strict(pjson.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, StrictJSONError):
            continue
        if isinstance(data, dict) and isinstance(data.get("aliases"), list) and name in data["aliases"]:
            return pjson.parent.name
    return None


def _better(direction: str, a: float, b: float) -> bool:
    """True when value a strictly beats value b in the given direction."""
    return a > b if direction == "maximize" else a < b


def derive_frontier(data: dict[str, Any]) -> dict[str, Any]:
    """Derive best_verified, next_target and status from the recorded results.

    best_verified is the best of paper_baseline, literature_records and
    verified_improvements. next_target is best_verified moved by bound.target_step
    (default 1) in the bound's direction. status is "beaten" once best_verified
    differs from the baseline, "open" otherwise; a "closed" status is kept.
    """
    b = data["bound"]
    direction = b["direction"]
    base = b["paper_baseline"]
    best = base
    for rec in [*(data.get("literature_records") or []), *(data.get("verified_improvements") or [])]:
        if _better(direction, rec["metric_value"], best):
            best = rec["metric_value"]
    step = b.get("target_step", 1)
    if data.get("status") == "closed":
        status = "closed"
        next_target = best
    else:
        status = "beaten" if best != base else "open"
        next_target = best + step if direction == "maximize" else best - step
    return {"best_verified": best, "next_target": next_target, "status": status}


def apply_frontier(data: dict[str, Any]) -> bool:
    """Write the derived frontier into a paper record. Returns True if anything changed."""
    want = derive_frontier(data)
    b = data["bound"]
    changed = (b["best_verified"], b["next_target"], data["status"]) != (
        want["best_verified"], want["next_target"], want["status"]
    )
    b["best_verified"] = want["best_verified"]
    b["next_target"] = want["next_target"]
    data["status"] = want["status"]
    return changed


def check_frontier(data: dict[str, Any]) -> list[str]:
    """Check that the published frontier equals the one derived from the records.

    See derive_frontier. Also, each verified improvement must strictly beat every
    verified improvement recorded before it and every literature record already
    known on the board on or before its date (using reported_by.date when present,
    falling back to date). Backfilling an older published record raises
    best_verified and next_target without retroactively invalidating historical
    append-only verified improvements. `scripts/sync_frontier.py` fixes the
    derived fields in place.
    """
    b = data["bound"]
    direction = b["direction"]
    base = b["paper_baseline"]
    lit = data.get("literature_records") or []
    imps = data.get("verified_improvements") or []
    errs: list[str] = []

    want = derive_frontier(data)
    hint = " (run scripts/sync_frontier.py)"
    if b["best_verified"] != want["best_verified"]:
        errs.append(f"bound.best_verified {b['best_verified']} != best recorded value {want['best_verified']}{hint}")
    if b["next_target"] != want["next_target"]:
        if want["status"] == "closed":
            errs.append(
                f"bound.next_target {b['next_target']} != best_verified ({want['next_target']}) for closed benchmark{hint}"
            )
        else:
            errs.append(
                f"bound.next_target {b['next_target']} != best_verified moved by target_step "
                f"({want['next_target']}){hint}"
            )
    if data["status"] != want["status"]:
        errs.append(f"status {data['status']!r} disagrees with frontier (baseline {base}, best {want['best_verified']}){hint}")

    for idx, imp in enumerate(imps):
        prior = base
        for rec in lit:
            intake_date = (rec.get("reported_by") or {}).get("date") or rec["date"]
            if intake_date <= imp["date"] and _better(direction, rec["metric_value"], prior):
                prior = rec["metric_value"]
        for j, other in enumerate(imps):
            if j == idx:
                continue
            if (other["date"] < imp["date"] or (other["date"] == imp["date"] and j < idx)) and _better(
                direction, other["metric_value"], prior
            ):
                prior = other["metric_value"]
        if not _better(direction, imp["metric_value"], prior):
            errs.append(
                f"verified_improvements[{idx}] value {imp['metric_value']} does not strictly beat "
                f"the best value already recorded on or before {imp['date']} ({prior}); "
                "record it under literature_records instead"
            )
    return errs


def run_verifier(vpath: Path, cwd: Path, args: list[str], timeout: int) -> tuple[int, str, str, bool]:
    """Run a verifier in isolated mode (-I drops the script directory from sys.path).

    Returns (returncode, stdout, stderr, timed_out) with stdout and stderr kept separate.
    """
    try:
        proc = subprocess.run(
            [sys.executable, "-I", "-O", str(vpath), *args],
            cwd=cwd, capture_output=True, text=True, timeout=timeout, check=False,
        )
    except subprocess.TimeoutExpired:
        return -1, "", "", True
    return proc.returncode, proc.stdout.strip(), proc.stderr.strip(), False


def parse_verifier_metric(stdout: str) -> tuple[Any, str]:
    """Read the verifier output contract: stdout alone must parse as one JSON object
    with verified=true and a finite numeric metric_value."""
    text = stdout.strip()
    if not text:
        return None, "verifier printed no JSON summary on stdout"
    try:
        doc = load_json_strict(text)
    except (json.JSONDecodeError, StrictJSONError):
        return None, "verifier stdout is not a single valid JSON object"
    if not isinstance(doc, dict) or doc.get("verified") is not True:
        return None, "verifier summary lacks verified=true"
    if not _is_num(doc.get("metric_value")):
        return None, "verifier summary lacks a numeric metric_value"
    return doc["metric_value"], ""


def witness_json_error(witness: Path) -> str:
    """Say why a witness file is not strict JSON, or return an empty string.

    Every witness passes here before its verifier runs, because some verifiers
    accept duplicate keys or non-finite numbers in fields they do not read.
    """
    try:
        load_json_strict(witness.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError) as exc:
        return f"the witness file is not strict JSON: {exc}"
    return ""


def check_frontier_submission(paper_data: dict[str, Any], metric_value: float) -> tuple[bool, str]:
    """Compare a verified candidate's metric_value against the live record.

    The live record is derived from the recorded results (derive_frontier), so a
    stale hand-edited best_verified cannot make a non-improvement look like a beat.
    """
    best = derive_frontier(paper_data)["best_verified"]
    if _better(paper_data["bound"]["direction"], metric_value, best):
        return True, f"Valid witness ({metric_value}) strictly beats current best ({best})."
    return False, f"Valid witness ({metric_value}), but {best} is already known."


def check_witness(pdir: Path, witness: Path, timeout: int = 60) -> dict[str, Any]:
    """Run a paper's verifier on a witness and compare the result with the live record.

    Returns a verdict dict: verified, metric_value, best_verified, beats_record, message.
    """
    data = load_json_strict((pdir / "paper.json").read_text(encoding="utf-8"))
    verif = data["verification"]
    vpath = _safe_relpath(verif["verifier"], pdir)
    best = derive_frontier(data)["best_verified"]
    verdict: dict[str, Any] = {
        "paper": data["id"],
        "metric_name": data["bound"]["metric_name"],
        "direction": data["bound"]["direction"],
        "verified": False,
        "metric_value": None,
        "best_verified": best,
        "beats_record": False,
    }
    if vpath is None or not vpath.is_file():
        verdict["message"] = f"missing verifier {verif['verifier']!r}"
        return verdict
    if json_error := witness_json_error(witness):
        verdict["message"] = json_error
        return verdict
    rc, stdout, stderr, timed_out = run_verifier(
        vpath, pdir, [*verif.get("metric_args", []), str(witness.resolve())], timeout
    )
    if timed_out:
        verdict["message"] = f"verifier timed out after {timeout}s"
        return verdict
    if rc != 0:
        diag = stderr or stdout
        verdict["message"] = f"verifier rejected the witness: {diag}"
        return verdict
    value, reason = parse_verifier_metric(stdout)
    if reason:
        verdict["message"] = reason
        return verdict
    beats, message = check_frontier_submission(data, value)
    verdict.update(verified=True, metric_value=value, beats_record=beats, message=message)
    return verdict


def check_pins_file(pdir: Path, pins_rel: str) -> list[str]:
    pins_path = _safe_relpath(pins_rel, pdir)
    if pins_path is None or not pins_path.is_file():
        return [f"{pdir.name}: missing or unsafe pins file {pins_rel!r}"]
    try:
        payload = load_json_strict(pins_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, StrictJSONError) as exc:
        return [f"{pdir.name}/{pins_rel}: invalid JSON ({exc})"]
    if not isinstance(payload, dict) or not isinstance(payload.get("files"), dict) or not payload["files"]:
        return [f"{pdir.name}/{pins_rel}: must contain non-empty 'files' mapping"]
    errors: list[str] = []
    for rel_file, exp_sha in payload["files"].items():
        if not isinstance(rel_file, str) or not isinstance(exp_sha, str) or not SHA256_RE.match(exp_sha):
            errors.append(f"{pdir.name}/{pins_rel}: invalid entry {rel_file!r}")
            continue
        target = _safe_relpath(rel_file, pdir)
        if target is None or not target.is_file():
            errors.append(f"{pdir.name}/{pins_rel}: missing or unsafe file {rel_file!r}")
            continue
        act_sha = hashlib.sha256(target.read_bytes()).hexdigest()
        if act_sha != exp_sha:
            errors.append(f"{pdir.name}/{pins_rel}: SHA-256 mismatch for {rel_file}")
    return errors


def validate_profile_data(data: Any, expected_handle: str) -> list[str]:
    if not isinstance(data, dict):
        return ["profile root must be a JSON object"]
    required = {"handle", "display_name", "links"}
    allowed = required | {"affiliation", "bio", "aliases", "featured_problem", "agents"}
    errors: list[str] = []
    missing = sorted(required - set(data.keys()))
    extra = sorted(set(data.keys()) - allowed)
    if missing:
        errors.append(f"missing required keys: {missing}")
    if extra:
        errors.append(f"unexpected extra keys: {extra}")

    handle = data.get("handle")
    if not isinstance(handle, str) or not PROFILE_HANDLE_RE.match(handle):
        errors.append(f"invalid handle: {handle!r}")
    elif handle != expected_handle:
        errors.append(f"handle {handle!r} does not match filename {expected_handle!r}")

    aliases = data.get("aliases")
    for text in (data.get("display_name"), data.get("affiliation"), data.get("bio"),
                 *(aliases if isinstance(aliases, list) else [])):
        if isinstance(text, str) and HIDDEN_CHARS_RE.search(text):
            errors.append(f"{text!r} contains an invisible or text-direction character")

    for field in ("display_name", "affiliation"):
        val = data.get(field)
        if val is None and field == "affiliation":
            continue
        if not isinstance(val, str) or not val.strip() or not (2 <= len(val) <= 80) or "\n" in val or "\r" in val:
            errors.append(f"{field} must be a non-empty single-line string (2..80 chars)")

    if "bio" in data:
        bio = data["bio"]
        max_length = PROFILE_BIO_RULE["maxLength"]
        if not isinstance(bio, str) or not bio.strip() or len(bio) > max_length or not re.fullmatch(PROFILE_BIO_RULE["pattern"], bio):
            errors.append(f"bio must be a nonempty single-line string (at most {max_length} chars)")

    if "aliases" in data:
        aliases = data["aliases"]
        min_items = int(PROFILE_ALIASES_RULE.get("minItems", 1))
        max_items = int(PROFILE_ALIASES_RULE.get("maxItems", 3))
        item_rule = PROFILE_ALIASES_RULE.get("items", {})
        item_min = int(item_rule.get("minLength", 2))
        item_max = int(item_rule.get("maxLength", 80))
        item_pat = str(item_rule.get("pattern", r"^[^\r\n]+$"))
        if not isinstance(aliases, list) or not (min_items <= len(aliases) <= max_items):
            errors.append(f"aliases must be a list of {min_items}..{max_items} unique strings")
        else:
            seen_aliases: set[str] = set()
            for idx, alias in enumerate(aliases):
                if (
                    not isinstance(alias, str)
                    or not alias.strip()
                    or not (item_min <= len(alias.strip()) <= item_max)
                    or len(alias) > item_max
                    or not re.fullmatch(item_pat, alias)
                ):
                    errors.append(
                        f"aliases[{idx}] must be a non-empty single-line string ({item_min}..{item_max} chars)"
                    )
                    continue
                norm_alias = " ".join(alias.split()).casefold()
                if norm_alias in seen_aliases:
                    errors.append(f"aliases[{idx}] duplicates another alias: {alias!r}")
                else:
                    seen_aliases.add(norm_alias)

    if "featured_problem" in data:
        featured_problem = data["featured_problem"]
        if not isinstance(featured_problem, str) or not PROFILE_FEATURED_PROBLEM_RE.fullmatch(featured_problem):
            errors.append(
                f"featured_problem must match benchmark ID pattern ({PROFILE_FEATURED_PROBLEM_RE.pattern}): {featured_problem!r}"
            )

    if "agents" in data:
        agents = data["agents"]
        min_agents = int(PROFILE_AGENTS_RULE.get("minItems", 1))
        max_agents = int(PROFILE_AGENTS_RULE.get("maxItems", 8))
        agent_props = PROFILE_AGENTS_RULE.get("items", {}).get("properties", {})
        allowed_agent_keys = set(agent_props.keys()) or {"name", "role", "model", "bio"}
        if not isinstance(agents, list) or not (min_agents <= len(agents) <= max_agents):
            errors.append(f"agents must be a list of {min_agents}..{max_agents} agent objects")
        else:
            seen_agents: set[str] = set()
            for idx, agent in enumerate(agents):
                if not isinstance(agent, dict):
                    errors.append(f"agents[{idx}] must be an object")
                    continue
                extra_agent_keys = sorted(set(agent.keys()) - allowed_agent_keys)
                if extra_agent_keys:
                    errors.append(f"agents[{idx}] has unexpected keys: {extra_agent_keys}")
                if "name" not in agent:
                    errors.append(f"agents[{idx}] is missing required key 'name'")
                for field in ("name", "role", "model", "bio"):
                    if field not in agent:
                        continue
                    frule = agent_props.get(field, {})
                    fmin = int(frule.get("minLength", 1))
                    fmax = int(frule.get("maxLength", 160))
                    val = agent[field]
                    if (
                        not isinstance(val, str)
                        or not val.strip()
                        or len(val) > fmax
                        or len(val.strip()) < fmin
                        or "\n" in val
                        or "\r" in val
                        or "\t" in val
                        or HIDDEN_CHARS_RE.search(val) is not None
                    ):
                        errors.append(
                            f"agents[{idx}].{field} must be single-line plain text ({fmin}..{fmax} chars, no control characters)"
                        )
                        continue
                    if field == "name":
                        norm_name = " ".join(val.split()).casefold()
                        if norm_name in seen_agents:
                            errors.append(f"agents[{idx}].name duplicates another agent: {val!r}")
                        else:
                            seen_agents.add(norm_name)

    links = data.get("links")
    if not isinstance(links, dict):
        errors.append("links must be an object")
    else:
        bad_keys = sorted(set(links.keys()) - set(PROFILE_LINK_PATTERNS.keys()))
        if bad_keys:
            errors.append(f"unsupported profile link keys: {bad_keys}")
        for k, pat in PROFILE_LINK_PATTERNS.items():
            if k in links:
                val = links[k]
                max_len = PROFILE_LINK_MAX_LENGTHS.get(k)
                if (
                    not isinstance(val, str)
                    or not pat.fullmatch(val)
                    or (max_len is not None and len(val) > max_len)
                ):
                    errors.append(f"links.{k} invalid: {val!r}")
                    continue
                if k == "orcid" and not is_valid_orcid(val):
                    errors.append(f"links.orcid invalid checksum or placeholder: {val!r}")
                elif k == "github" and isinstance(handle, str) and not github_link_matches_handle(val, handle):
                    errors.append(f"links.github {val!r} must match profile handle {handle!r}")
                elif k == "website" and not is_valid_profile_website(val):
                    errors.append(f"links.website rejects placeholder/local host: {val!r}")
    return errors


def recorded_handles(records: Any) -> set[str]:
    """Every handle credited anywhere in the given records, lowercased."""
    found: set[str] = set()
    stack = [records]
    while stack:
        item = stack.pop()
        if isinstance(item, dict):
            handle = item.get("handle")
            if isinstance(handle, str):
                found.add(handle.casefold())
            stack.extend(item.values())
        elif isinstance(item, list):
            stack.extend(item)
    return found


def check_profile_identities(profiles: dict[str, dict[str, Any]], credited: set[str]) -> list[str]:
    """No profile may name itself after another handle or reuse another profile's ORCID or links.

    profiles maps the file stem to its record. Two people can share a display name, so equal
    display names are allowed; an ORCID, a website or an account belongs to one profile.
    """
    errors: list[str] = []
    handles = credited | {stem.casefold() for stem in profiles}
    owner: dict[tuple[str, str], str] = {}
    for stem, data in sorted(profiles.items()):
        own = stem.casefold()
        aliases = data.get("aliases")
        for name in [data.get("display_name"), *(aliases if isinstance(aliases, list) else [])]:
            if not isinstance(name, str):
                continue
            key = " ".join(name.split()).lstrip("@ ").casefold()
            if key != own and key in handles:
                errors.append(f"profiles/{stem}.json: {name!r} is another contributor's handle")
        links = data.get("links")
        for kind, value in (links.items() if isinstance(links, dict) else ()):
            if not isinstance(value, str):
                continue
            link = value.rstrip("/").casefold().replace("https://twitter.com/", "https://x.com/", 1)
            first = owner.setdefault((kind, link), stem)
            if first != stem:
                errors.append(f"profiles/{first}.json and profiles/{stem}.json both use the same links.{kind}")
    return errors


def check_privacy_and_secrets(root: Path) -> list[str]:
    errors: list[str] = []
    skip_dirs = {".git", ".pytest_cache", "__pycache__", ".venv", "venv"}
    for path in sorted(root.rglob("*")):
        if any(part in skip_dirs for part in path.parts) or not path.is_file():
            continue
        if path.suffix.lower() not in TEXT_EXTENSIONS:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        rel = path.relative_to(root)
        for label, pattern in FORBIDDEN_PRIVACY_PATTERNS:
            m = pattern.search(text)
            if m:
                line = text.count("\n", 0, m.start()) + 1
                errors.append(f"{rel}:{line}: potential {label} leak (redacted, {len(m.group(0))} chars)")
    return errors


def validate_repo(root: Path = REPO_ROOT, run_verifiers: bool = False, only: str | None = None) -> list[str]:
    """Return every problem found. `only` limits the verifier replays to one folder under papers/."""
    errors: list[str] = []
    schema_file = root / "schemas" / "paper.schema.json"
    if not schema_file.is_file():
        errors.append("missing schemas/paper.schema.json")
    else:
        try:
            load_json_strict(schema_file.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, StrictJSONError) as exc:
            errors.append(f"schemas/paper.schema.json invalid JSON: {exc}")

    papers_dir = root / "papers"
    if not papers_dir.is_dir():
        return errors + ["missing papers/ directory"]

    paper_dirs = sorted(p for p in papers_dir.iterdir() if p.is_dir())
    if not paper_dirs:
        errors.append("no paper directories found under papers/")

    seen_ids: set[str] = set()
    loaded: dict[str, dict[str, Any]] = {}
    for index, pdir in enumerate(paper_dirs, start=1):
        replay = run_verifiers and only in (None, pdir.name)
        if replay:
            position = f"[{index}/{len(paper_dirs)}] " if only is None else ""
            print(f"{position}replaying {pdir.name}", file=sys.stderr, flush=True)
        pjson = pdir / "paper.json"
        readme = pdir / "README.md"
        if not pjson.is_file():
            errors.append(f"{pdir.relative_to(root)}: missing paper.json")
            continue
        if not readme.is_file():
            errors.append(f"{pdir.relative_to(root)}: missing README.md")
        try:
            data = load_json_strict(pjson.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, StrictJSONError) as exc:
            errors.append(f"{pjson.relative_to(root)}: invalid JSON ({exc})")
            continue

        for err in validate_paper_data(data, pdir.name):
            errors.append(f"{pjson.relative_to(root)}: {err}")
        if not isinstance(data, dict):
            continue
        loaded[pdir.name] = data

        pid = data.get("id")
        if isinstance(pid, str):
            if pid in seen_ids:
                errors.append(f"duplicate paper id: {pid}")
            seen_ids.add(pid)

        verif = data.get("verification") if isinstance(data.get("verification"), dict) else {}
        vrel = verif.get("verifier")
        vpath: Path | None = None
        if isinstance(vrel, str):
            vpath = _safe_relpath(vrel, pdir)
            if vpath is None or not vpath.is_file():
                errors.append(f"{pdir.relative_to(root)}: missing verifier {vrel}")
            elif replay:
                rc, stdout, stderr, timed_out = run_verifier(vpath, pdir, ["--self-test"], timeout=30)
                if timed_out:
                    errors.append(f"{vpath.relative_to(root)} --self-test timed out")
                elif rc != 0:
                    diag = stderr or stdout
                    errors.append(f"{vpath.relative_to(root)} --self-test failed: {diag}")

        pins_rel = verif.get("pins")
        if verif.get("kind") == "executable-verifier" and not isinstance(pins_rel, str):
            errors.append(f"{pdir.relative_to(root)}: executable verifiers need verification.pins")
        elif isinstance(pins_rel, str):
            errors.extend(check_pins_file(pdir, pins_rel))

        raw_margs = verif.get("metric_args")
        metric_args = [a for a in raw_margs if isinstance(a, str)] if isinstance(raw_margs, list) else []
        wex = verif.get("witness_example")
        if verif.get("kind") == "executable-verifier" and not (isinstance(wex, str) and verif.get("witness_format")):
            errors.append(f"{pdir.relative_to(root)}: executable verifiers need verification.witness_format and witness_example")
        if isinstance(wex, str):
            wpath = _safe_relpath(wex, pdir)
            if wpath is None or not wpath.is_file():
                errors.append(f"{pdir.relative_to(root)}: missing witness_example {wex}")
            elif json_error := witness_json_error(wpath):
                errors.append(f"{wpath.relative_to(root)}: {json_error}")
            elif replay and vpath is not None and vpath.is_file():
                rc, stdout, stderr, timed_out = run_verifier(vpath, pdir, [*metric_args, str(wpath)], timeout=60)
                _, parse_reason = parse_verifier_metric(stdout) if rc == 0 and not timed_out else (None, "")
                if timed_out or rc != 0 or parse_reason:
                    diag = parse_reason or stderr or stdout
                    errors.append(f"{pdir.relative_to(root)}: verifier does not accept witness_example {wex}: {diag}")
        raw_vi = data.get("verified_improvements")
        raw_lit = data.get("literature_records")
        records = [
            item
            for seq in (raw_vi, raw_lit)
            if isinstance(seq, list)
            for item in seq
            if isinstance(item, dict)
        ]
        recorded = {_safe_relpath(a, pdir) for a in [wex, *(r.get("artifact") for r in records)] if isinstance(a, str)}
        for sub in sorted((pdir / "submissions").glob("*.json")):
            if sub.resolve() not in recorded:
                errors.append(
                    f"{sub.relative_to(root)}: no record names this file as its artifact; "
                    "add its verified_improvements or literature_records entry, or remove the file"
                )
        for item in records:
            art = item.get("artifact")
            if not isinstance(art, str):
                continue
            apath = _safe_relpath(art, pdir)
            if apath is None or not apath.is_file():
                errors.append(f"{pdir.relative_to(root)}: missing verified artifact {art}")
                continue
            if json_error := witness_json_error(apath):
                errors.append(f"{apath.relative_to(root)}: {json_error}")
                continue
            if not (replay and vpath is not None and vpath.is_file()):
                continue
            rc, stdout, stderr, timed_out = run_verifier(vpath, pdir, [*metric_args, str(apath)], timeout=60)
            if timed_out:
                errors.append(f"{vpath.relative_to(root)} timed out on artifact {art}")
                continue
            if rc != 0:
                diag = stderr or stdout
                errors.append(f"{vpath.relative_to(root)} failed on artifact {art}: {diag}")
                continue
            verified_value, reason = parse_verifier_metric(stdout)
            if reason:
                errors.append(f"{pdir.relative_to(root)}: artifact {art}: {reason}")
            elif verified_value != item.get("metric_value"):
                errors.append(
                    f"{pdir.relative_to(root)}: artifact {art} verified {verified_value} != claimed {item.get('metric_value')}"
                )

    families, fam_errors = load_families(root)
    errors.extend(fam_errors)
    errors.extend(check_identity(loaded, families))
    errors.extend(check_builds_on(loaded.values()))

    profiles_dir = root / "profiles"
    profiles: dict[str, dict[str, Any]] = {}
    if profiles_dir.is_dir():
        for prof_file in sorted(profiles_dir.glob("*.json")):
            try:
                pdata = load_json_strict(prof_file.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, StrictJSONError) as exc:
                errors.append(f"{prof_file.relative_to(root)}: invalid JSON ({exc})")
                continue
            for err in validate_profile_data(pdata, prof_file.stem):
                errors.append(f"{prof_file.relative_to(root)}: {err}")
            if isinstance(pdata, dict):
                profiles[prof_file.stem] = pdata
    errors.extend(check_profile_identities(profiles, recorded_handles([*loaded.values(), *families.values()])))

    credits_schema_file = root / "schemas" / "credits.schema.json"
    if credits_schema_file.is_file():
        try:
            load_json_strict(credits_schema_file.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, StrictJSONError) as exc:
            errors.append(f"schemas/credits.schema.json invalid JSON: {exc}")

    hub_project_hosts: dict[str, str] | None = None
    hub_projects_file = root / "docs" / "hub-projects.json"
    if hub_projects_file.is_file():
        try:
            hp_data = load_json_strict(hub_projects_file.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, StrictJSONError) as exc:
            errors.append(f"docs/hub-projects.json: invalid JSON ({exc})")
        else:
            if not isinstance(hp_data, dict) or hp_data.get("schema_version") != 1 or not isinstance(hp_data.get("projects"), list):
                errors.append("docs/hub-projects.json: must be an object with schema_version=1 and projects array")
            else:
                hub_project_hosts = {}
                for idx, proj in enumerate(hp_data["projects"]):
                    if not isinstance(proj, dict):
                        errors.append(f"docs/hub-projects.json: projects[{idx}] must be an object")
                        continue
                    for req_key in ("project", "project_name", "project_url", "allowed_host", "maintainer"):
                        if not isinstance(proj.get(req_key), str) or not proj[req_key].strip():
                            errors.append(f"docs/hub-projects.json: projects[{idx}].{req_key} must be a non-empty string")
                    if isinstance(proj.get("project"), str) and isinstance(proj.get("allowed_host"), str):
                        hub_project_hosts[proj["project"].strip()] = proj["allowed_host"].strip().lower().rstrip(".")
                    if "credits_url" in proj:
                        cu = proj["credits_url"]
                        if not isinstance(cu, str) or not HTTPS_URL_RE.fullmatch(cu):
                            errors.append(f"docs/hub-projects.json: projects[{idx}].credits_url must be an HTTPS URL")
                        else:
                            host = (urlsplit(cu).hostname or "").lower()
                            if host != str(proj.get("allowed_host", "")).lower():
                                errors.append(
                                    f"docs/hub-projects.json: projects[{idx}].credits_url host {host!r} != allowed_host"
                                )

    from field_notes import read_posts

    errors.extend(read_posts(root, paper_ids=set(loaded))[1])

    errors.extend(check_privacy_and_secrets(root))
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate BeatArXiv repository.")
    parser.add_argument("--root", type=Path, default=REPO_ROOT)
    parser.add_argument(
        "--verifiers", nargs="?", const=True, default=False, metavar="ID",
        help="Run each `verify.py --self-test` and replay every recorded witness, or only those of benchmark ID.",
    )
    args = parser.parse_args(argv)

    only = None
    if isinstance(args.verifiers, str):
        only = resolve_paper_id(args.root, args.verifiers)
        if only is None:
            parser.error(f"no benchmark with id or former id {args.verifiers!r}")
    errors = validate_repo(root=args.root, run_verifiers=bool(args.verifiers), only=only)
    if errors:
        print(f"VALIDATION FAILED ({len(errors)} error(s)):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    count = len([p for p in (args.root / "papers").iterdir() if p.is_dir()])
    replayed = f"verifier replay for {only}" if only else "verifier replays" if args.verifiers else "no verifier replays"
    print(f"OK: validated {count} arXiv papers, SHA-256 pins, and safety rules ({replayed}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
