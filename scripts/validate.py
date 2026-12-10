#!/usr/bin/env python3
"""Validate all BeatArXiv papers, SHA-256 baseline pins, verifier self-tests, and privacy rules.

Zero third-party dependencies (Python 3.10+ standard library only).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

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


def _load_profile_rules(schema_path: Path = PROFILE_SCHEMA_PATH) -> tuple[re.Pattern[str], dict[str, re.Pattern[str]]]:
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    handle_re = re.compile(schema["properties"]["handle"]["pattern"])
    link_res = {
        k: re.compile(v["pattern"])
        for k, v in schema["properties"]["links"]["properties"].items()
    }
    return handle_re, link_res


_ENUMS = _load_schema_enums()
VALID_STATUSES = _ENUMS["statuses"]
VALID_DIFFICULTIES = _ENUMS["difficulties"]
VALID_DIRECTIONS = _ENUMS["directions"]
VALID_VERIF_KINDS = _ENUMS["verif_kinds"]
PROFILE_HANDLE_RE, PROFILE_LINK_PATTERNS = _load_profile_rules()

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

TEXT_EXTENSIONS = {
    ".md", ".txt", ".json", ".jsonl", ".csv", ".tsv", ".yaml", ".yml",
    ".py", ".html", ".css", ".js", ".cff", ".toml", ".sh", "",
}


def _is_num(x: Any) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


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

    required = {
        "id", "title", "authors", "published_date",
        "category", "status", "summary", "bound", "verification", "tags",
        "source_attribution", "verified_improvements",
    }
    allowed = required | {
        "arxiv_id", "arxiv_url", "primary_doi", "difficulty", "sources",
        "literature_records", "non_claims", "scouted_by",
        "formalized_by", "audited_by", *IDENTITY_FIELDS,
    }
    errors: list[str] = []

    missing = sorted(required - set(data.keys()))
    extra = sorted(set(data.keys()) - allowed)
    if missing:
        errors.append(f"missing required keys: {missing}")
    if extra:
        errors.append(f"unexpected extra keys: {extra}")

    pid = data.get("id")
    if not isinstance(pid, str) or not ID_RE.match(pid):
        errors.append(f"invalid id: {pid!r}")
    elif pid != expected_id:
        errors.append(f"id {pid!r} does not match folder name {expected_id!r}")

    aid = data.get("arxiv_id")
    aurl = data.get("arxiv_url")
    if aid is not None and (not isinstance(aid, str) or not ARXIV_ID_RE.match(aid)):
        errors.append(f"invalid arxiv_id: {aid!r}")
    if aurl is not None and (not isinstance(aurl, str) or not ARXIV_URL_RE.match(aurl)):
        errors.append(f"invalid arxiv_url: {aurl!r}")
    if isinstance(aid, str) and isinstance(aurl, str) and not aurl.endswith(aid):
        errors.append(f"arxiv_url {aurl!r} does not match arxiv_id {aid!r}")
    pdoi = data.get("primary_doi")
    if pdoi is not None and (not isinstance(pdoi, str) or not DOI_RE.match(pdoi)):
        errors.append(f"invalid primary_doi: {pdoi!r}")

    title = data.get("title")
    if not isinstance(title, str) or not (5 <= len(title) <= 180):
        errors.append("title must be 5..180 chars")

    authors = data.get("authors")
    if not isinstance(authors, list) or not authors or any(not isinstance(a, str) or not (2 <= len(a) <= 80) for a in authors):
        errors.append("authors must be a non-empty list of strings")

    pdate = data.get("published_date")
    if not isinstance(pdate, str) or not DATE_RE.match(pdate):
        errors.append(f"published_date must be YYYY-MM-DD, got {pdate!r}")

    cat = data.get("category")
    if not isinstance(cat, str) or not CAT_RE.match(cat):
        errors.append(f"invalid category: {cat!r}")

    if data.get("status") not in VALID_STATUSES:
        errors.append(f"invalid status: {data.get('status')!r}")

    diff = data.get("difficulty")
    if diff is not None and (not isinstance(diff, str) or diff not in VALID_DIFFICULTIES):
        errors.append(f"invalid difficulty: {diff!r} (expected one of {sorted(VALID_DIFFICULTIES)})")

    summary = data.get("summary")
    if not isinstance(summary, str) or not (20 <= len(summary) <= 500):
        errors.append("summary must be 20..500 chars")

    bound = data.get("bound")
    if not isinstance(bound, dict):
        errors.append("bound must be an object")
    else:
        b_req = {"metric_name", "direction", "paper_baseline", "best_verified", "next_target", "baseline_label", "target_description"}
        b_all = b_req | {"opposite_bound", "opposite_bound_label", "known_exact", "target_step"}
        if not b_req.issubset(bound.keys()) or not set(bound.keys()).issubset(b_all):
            errors.append(
                f"bound keys must include {sorted(b_req)} "
                f"(optional: {sorted(b_all - b_req)})"
            )
        else:
            if bound["direction"] not in VALID_DIRECTIONS:
                errors.append(f"bound.direction invalid: {bound['direction']!r}")
            for nk in ("paper_baseline", "best_verified", "next_target"):
                if not _is_num(bound[nk]):
                    errors.append(f"bound.{nk} must be a number")
            if not isinstance(bound["baseline_label"], str) or not (3 <= len(bound["baseline_label"]) <= 160):
                errors.append("bound.baseline_label invalid")
            if not isinstance(bound["target_description"], str) or not (5 <= len(bound["target_description"]) <= 240):
                errors.append("bound.target_description invalid")
            opp = bound.get("opposite_bound")
            if opp is not None:
                if not _is_num(opp):
                    errors.append("bound.opposite_bound must be a number")
                elif _is_num(bound.get("best_verified")):
                    if bound.get("direction") == "maximize" and opp < bound["best_verified"]:
                        errors.append("bound.opposite_bound must be >= best_verified for maximize")
                    elif bound.get("direction") == "minimize" and opp > bound["best_verified"]:
                        errors.append("bound.opposite_bound must be <= best_verified for minimize")
            opp_lbl = bound.get("opposite_bound_label")
            if opp_lbl is not None and (not isinstance(opp_lbl, str) or not (2 <= len(opp_lbl) <= 160)):
                errors.append("bound.opposite_bound_label invalid")
            if bound.get("known_exact") is not None and not isinstance(bound["known_exact"], bool):
                errors.append("bound.known_exact must be a boolean")
            step = bound.get("target_step")
            if step is not None and (not _is_num(step) or step <= 0):
                errors.append("bound.target_step must be a positive number")

    verif = data.get("verification")
    if not isinstance(verif, dict):
        errors.append("verification must be an object")
    else:
        v_req = {"kind", "verifier"}
        v_all = v_req | {"pins", "metric_args", "witness_format", "witness_example"}
        if not v_req.issubset(verif.keys()) or not set(verif.keys()).issubset(v_all):
            errors.append("verification has invalid keys")
        margs = verif.get("metric_args")
        if margs is not None and (
            not isinstance(margs, list) or any(not isinstance(a, str) or not METRIC_ARG_RE.match(a) for a in margs)
        ):
            errors.append("verification.metric_args must be a list of simple CLI tokens")
        if verif.get("kind") not in VALID_VERIF_KINDS:
            errors.append(f"verification.kind invalid: {verif.get('kind')!r}")
        if not isinstance(verif.get("verifier"), str) or not PY_PATH_RE.match(verif["verifier"]):
            errors.append(f"verification.verifier invalid: {verif.get('verifier')!r}")
        if verif.get("pins") is not None and (not isinstance(verif["pins"], str) or not JSON_PATH_RE.match(verif["pins"])):
            errors.append(f"verification.pins invalid: {verif.get('pins')!r}")
        wfmt = verif.get("witness_format")
        if wfmt is not None and (not isinstance(wfmt, str) or not (10 <= len(wfmt) <= 400)):
            errors.append("verification.witness_format must be a 10..400 char string")
        wex = verif.get("witness_example")
        if wex is not None and (not isinstance(wex, str) or not JSON_PATH_RE.match(wex)):
            errors.append(f"verification.witness_example invalid: {wex!r}")

    tags = data.get("tags")
    if not isinstance(tags, list) or not (1 <= len(tags) <= 10) or len(set(tags)) != len(tags) or any(not isinstance(t, str) or not TAG_RE.match(t) for t in tags):
        errors.append("tags must be 1..10 unique kebab-case strings")

    sa = data.get("source_attribution")
    if not isinstance(sa, dict) or set(sa.keys()) != {"origin", "license", "url"}:
        errors.append("source_attribution must have keys origin, license, url")
    else:
        if not isinstance(sa["url"], str) or not URL_RE.match(sa["url"]):
            errors.append("source_attribution.url must be http(s) URL")

    for role_field in ("scouted_by", "formalized_by", "audited_by"):
        rc = data.get(role_field)
        if rc is not None:
            if not isinstance(rc, dict) or set(rc.keys()) != {"contributor", "handle", "date"}:
                errors.append(f"{role_field} must have keys contributor, handle, date")
            elif not isinstance(rc.get("date"), str) or not DATE_RE.match(rc["date"]):
                errors.append(f"{role_field}.date must be YYYY-MM-DD")

    sources = data.get("sources")
    if sources is not None:
        if not isinstance(sources, list):
            errors.append("sources must be a list")
        else:
            valid_kinds = {"arxiv", "zenodo", "doi", "journal", "preprint", "oeis", "other"}
            for idx, src in enumerate(sources):
                if not isinstance(src, dict) or not {"kind", "label", "url"}.issubset(src.keys()):
                    errors.append(f"sources[{idx}] must have kind, label, url")
                    continue
                if src.get("kind") not in valid_kinds:
                    errors.append(f"sources[{idx}].kind invalid: {src.get('kind')!r}")
                if not isinstance(src.get("url"), str) or not URL_RE.match(src["url"]):
                    errors.append(f"sources[{idx}].url invalid")
                if src.get("doi") is not None and (not isinstance(src["doi"], str) or not DOI_RE.match(src["doi"])):
                    errors.append(f"sources[{idx}].doi invalid")

    lit = data.get("literature_records")
    if lit is not None:
        if not isinstance(lit, list):
            errors.append("literature_records must be a list")
        else:
            for idx, rec in enumerate(lit):
                if not isinstance(rec, dict) or not {"author", "date", "metric_value", "summary"}.issubset(rec.keys()):
                    errors.append(f"literature_records[{idx}] must have author, date, metric_value, summary")
                    continue
                if not _is_num(rec.get("metric_value")):
                    errors.append(f"literature_records[{idx}].metric_value must be a number")
                if not isinstance(rec.get("date"), str) or not DATE_RE.match(rec["date"]):
                    errors.append(f"literature_records[{idx}].date must be YYYY-MM-DD")
                if rec.get("doi") is not None and (not isinstance(rec["doi"], str) or not DOI_RE.match(rec["doi"])):
                    errors.append(f"literature_records[{idx}].doi invalid")
                rb = rec.get("reported_by")
                if rb is not None and (not isinstance(rb, dict) or set(rb.keys()) != {"contributor", "handle", "date"} or not DATE_RE.match(str(rb.get("date")))):
                    errors.append(f"literature_records[{idx}].reported_by invalid")
                if not rec.get("source_url") and not rec.get("doi"):
                    errors.append(f"literature_records[{idx}] needs a source_url or doi")

    vi = data.get("verified_improvements")
    if not isinstance(vi, list):
        errors.append("verified_improvements must be a list")
    else:
        for idx, item in enumerate(vi):
            if not isinstance(item, dict):
                errors.append(f"verified_improvements[{idx}] must be an object")
                continue
            r_k = {"contributor", "handle", "date", "metric_value", "summary"}
            a_k = r_k | {"model", "artifact", "doi", "pr_url", "code_url"}
            if not r_k.issubset(item.keys()) or not set(item.keys()).issubset(a_k):
                errors.append(f"verified_improvements[{idx}] has invalid keys")
            if not _is_num(item.get("metric_value")):
                errors.append(f"verified_improvements[{idx}].metric_value must be a number")
            if not isinstance(item.get("date"), str) or not DATE_RE.match(item["date"]):
                errors.append(f"verified_improvements[{idx}].date must be YYYY-MM-DD")
            if item.get("doi") is not None and (not isinstance(item["doi"], str) or not DOI_RE.match(item["doi"])):
                errors.append(f"verified_improvements[{idx}].doi invalid")
            if item.get("pr_url") is not None and (not isinstance(item["pr_url"], str) or not URL_RE.match(item["pr_url"])):
                errors.append(f"verified_improvements[{idx}].pr_url invalid")
            if item.get("code_url") is not None and (not isinstance(item["code_url"], str) or not HTTPS_URL_RE.match(item["code_url"])):
                errors.append(f"verified_improvements[{idx}].code_url must be an https:// URL")
            if not isinstance(item.get("artifact"), str):
                errors.append(f"verified_improvements[{idx}] needs an artifact (a replayable witness file)")

    errors.extend(validate_identity_fields(data))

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


FAMILY_VERSION_RE = re.compile(r"^(?P<base>.+)-v(?P<n>[0-9]+)$")
# The id token v<int> right after a family name means "version", so no parameter may use it.
RESERVED_PARAM_NAMES = frozenset({"v"})


def check_family_versions(families: dict[str, dict[str, Any]]) -> list[str]:
    """A family named <base>-v<N> is version N of <base> and must say what it supersedes.

    A family's definition fixes what its ids mean. When the meaning has to change (a different
    convention, a different quantity), the old family stays and a new one is added as
    <base>-v2, <base>-v3, ..., so its ids read <base>-v2-<params>. Old ids never change meaning.
    """
    errors: list[str] = []
    for name, fam in sorted(families.items()):
        rel = f"families/{name}.json"
        for p in fam["params"]:
            if p["name"] in RESERVED_PARAM_NAMES:
                errors.append(f"{rel}: parameter name {p['name']!r} is reserved for family versions (<family>-v<N>)")
        supersedes = fam.get("supersedes")
        m = FAMILY_VERSION_RE.match(name)
        if m is None:
            if supersedes is not None:
                errors.append(f"{rel}: supersedes is only allowed on a versioned family named <base>-v<N>")
            continue
        base, n = m["base"], int(m["n"])
        if n < 2 or m["n"] != str(n):
            errors.append(f"{rel}: family versions start at -v2 and have no leading zeros (the unversioned name is version 1)")
            continue
        want = base if n == 2 else f"{base}-v{n - 1}"
        if supersedes != want:
            errors.append(f"{rel}: version {n} of {base!r} must set supersedes to {want!r}")
        elif want not in families:
            errors.append(f"{rel}: supersedes {want!r}, which is not a family in families/")
    return errors


def load_families(root: Path = REPO_ROOT) -> tuple[dict[str, dict[str, Any]], list[str]]:
    """Load and validate families/<family>.json files."""
    schema_dir = str(root / "schemas")
    schema = schema_lite.load_schema("family.schema.json", schema_dir)
    families: dict[str, dict[str, Any]] = {}
    errors: list[str] = []
    for path in sorted((root / "families").glob("*.json")):
        rel = path.relative_to(root)
        try:
            fam = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"{rel}: invalid JSON ({exc})")
            continue
        errs = schema_lite.validate(fam, schema, "", schema, schema_dir)
        if not errs and fam["family"] != path.stem:
            errs.append(f"family {fam['family']!r} does not match file name")
        if not errs:
            int_params = {p["name"] for p in fam["params"] if not _is_string_param(p)}
            for idx, c in enumerate(fam.get("constraints") or []):
                if c["param"] not in int_params or c["of"] not in int_params:
                    errs.append(f"constraints[{idx}] must reference integer params in {sorted(int_params)}")
        errors.extend(f"{rel}: {e}" for e in errs)
        if not errs:
            families[fam["family"]] = fam
    errors.extend(check_family_versions(families))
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
        prob = data.get("problem")
        if not isinstance(prob, dict):
            continue
        fam = families.get(prob.get("family"))
        if fam is None:
            errors.append(f"{folder}: unknown problem family {prob.get('family')!r} (add families/<family>.json)")
            continue
        want = [p["name"] for p in fam["params"]]
        params = prob.get("params", {})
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
        for name in [data.get("id"), *data.get("aliases", [])]:
            if name in owner and owner[name] != folder:
                errors.append(f"{folder}: id or alias {name!r} is already used by {owner[name]}")
            owner.setdefault(name, folder)

    seen_xref: dict[tuple[str, str], str] = {}
    for folder, data in papers.items():
        for key, value in (data.get("xrefs") or {}).items():
            other = seen_xref.setdefault((key, value), folder)
            if other != folder:
                errors.append(f"{folder}: xrefs.{key}={value!r} already names {other}; one outside id, one benchmark")
        for idx, rel in enumerate(data.get("relations") or []):
            target = owner.get(rel.get("target"))
            if target is None:
                errors.append(f"{folder}: relations[{idx}].target {rel.get('target')!r} is not a known benchmark")
            elif target == folder:
                errors.append(f"{folder}: relations[{idx}] points at itself")
    return errors


def resolve_paper_id(root: Path, name: str) -> str | None:
    """Map a benchmark id or a former id (alias) to the current folder name."""
    if ID_RE.match(name) and (root / "papers" / name / "paper.json").is_file():
        return name
    for pjson in sorted((root / "papers").glob("*/paper.json")):
        try:
            data = json.loads(pjson.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        if name in (data.get("aliases") or []):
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
    next_target = best + step if direction == "maximize" else best - step
    if data.get("status") == "closed":
        status = "closed"
    else:
        status = "beaten" if best != base else "open"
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
    result recorded on or before its date. `scripts/sync_frontier.py` fixes the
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
        errs.append(
            f"bound.next_target {b['next_target']} != best_verified moved by target_step "
            f"({want['next_target']}){hint}"
        )
    if data["status"] != want["status"]:
        errs.append(f"status {data['status']!r} disagrees with frontier (baseline {base}, best {want['best_verified']}){hint}")

    for idx, imp in enumerate(imps):
        prior = base
        for rec in [*lit, *imps]:
            if rec is not imp and rec["date"] <= imp["date"] and _better(direction, rec["metric_value"], prior):
                prior = rec["metric_value"]
        if not _better(direction, imp["metric_value"], prior):
            errs.append(
                f"verified_improvements[{idx}] value {imp['metric_value']} does not strictly beat "
                f"the best value already recorded on or before {imp['date']} ({prior}); "
                "record it under literature_records instead"
            )
    return errs


def run_verifier(vpath: Path, cwd: Path, args: list[str], timeout: int) -> tuple[int, str, bool]:
    """Run a verifier in isolated mode (-I drops the script directory from sys.path)."""
    try:
        proc = subprocess.run(
            [sys.executable, "-I", "-O", str(vpath), *args],
            cwd=cwd, capture_output=True, text=True, timeout=timeout, check=False,
        )
    except subprocess.TimeoutExpired:
        return -1, "", True
    return proc.returncode, (proc.stdout + proc.stderr).strip(), False


def parse_verifier_metric(output: str) -> tuple[Any, str]:
    """Read the verifier output contract: a JSON object with verified=true and metric_value."""
    start = output.find("{")
    if start < 0:
        return None, "verifier printed no JSON summary"
    try:
        doc, _ = json.JSONDecoder().raw_decode(output[start:])
    except json.JSONDecodeError:
        return None, "verifier output is not valid JSON"
    if not isinstance(doc, dict) or doc.get("verified") is not True:
        return None, "verifier summary lacks verified=true"
    if not _is_num(doc.get("metric_value")):
        return None, "verifier summary lacks a numeric metric_value"
    return doc["metric_value"], ""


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
    data = json.loads((pdir / "paper.json").read_text(encoding="utf-8"))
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
    rc, out, timed_out = run_verifier(vpath, pdir, [*verif.get("metric_args", []), str(witness.resolve())], timeout)
    if timed_out:
        verdict["message"] = f"verifier timed out after {timeout}s"
        return verdict
    if rc != 0:
        verdict["message"] = f"verifier rejected the witness: {out}"
        return verdict
    value, reason = parse_verifier_metric(out)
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
        payload = json.loads(pins_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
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
    allowed = required | {"affiliation"}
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

    for field in ("display_name", "affiliation"):
        val = data.get(field)
        if val is None and field == "affiliation":
            continue
        if not isinstance(val, str) or not (2 <= len(val) <= 80) or "\n" in val or "\r" in val:
            errors.append(f"{field} must be a single-line string (2..80 chars)")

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
                if not isinstance(val, str) or not pat.match(val):
                    errors.append(f"links.{k} invalid: {val!r}")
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
                errors.append(f"{rel}: potential {label} leak ({m.group(0)!r})")
    return errors


def validate_repo(root: Path = REPO_ROOT, run_verifiers: bool = False) -> list[str]:
    errors: list[str] = []
    schema_file = root / "schemas" / "paper.schema.json"
    if not schema_file.is_file():
        errors.append("missing schemas/paper.schema.json")
    else:
        try:
            json.loads(schema_file.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"schemas/paper.schema.json invalid JSON: {exc}")

    papers_dir = root / "papers"
    if not papers_dir.is_dir():
        return errors + ["missing papers/ directory"]

    paper_dirs = sorted(p for p in papers_dir.iterdir() if p.is_dir())
    if not paper_dirs:
        errors.append("no paper directories found under papers/")

    seen_ids: set[str] = set()
    loaded: dict[str, dict[str, Any]] = {}
    for pdir in paper_dirs:
        pjson = pdir / "paper.json"
        readme = pdir / "README.md"
        if not pjson.is_file():
            errors.append(f"{pdir.relative_to(root)}: missing paper.json")
            continue
        if not readme.is_file():
            errors.append(f"{pdir.relative_to(root)}: missing README.md")
        try:
            data = json.loads(pjson.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"{pjson.relative_to(root)}: invalid JSON ({exc})")
            continue

        for err in validate_paper_data(data, pdir.name):
            errors.append(f"{pjson.relative_to(root)}: {err}")
        if isinstance(data, dict):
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
            elif run_verifiers:
                rc, out, timed_out = run_verifier(vpath, pdir, ["--self-test"], timeout=30)
                if timed_out:
                    errors.append(f"{vpath.relative_to(root)} --self-test timed out")
                elif rc != 0:
                    errors.append(f"{vpath.relative_to(root)} --self-test failed: {out}")

        pins_rel = verif.get("pins")
        if isinstance(pins_rel, str):
            errors.extend(check_pins_file(pdir, pins_rel))

        metric_args = verif.get("metric_args") if isinstance(verif.get("metric_args"), list) else []
        wex = verif.get("witness_example")
        if verif.get("kind") == "executable-verifier" and not (isinstance(wex, str) and verif.get("witness_format")):
            errors.append(f"{pdir.relative_to(root)}: executable verifiers need verification.witness_format and witness_example")
        if isinstance(wex, str):
            wpath = _safe_relpath(wex, pdir)
            if wpath is None or not wpath.is_file():
                errors.append(f"{pdir.relative_to(root)}: missing witness_example {wex}")
            elif run_verifiers and vpath is not None and vpath.is_file():
                rc, out, timed_out = run_verifier(vpath, pdir, [*metric_args, str(wpath)], timeout=60)
                if timed_out or rc != 0 or parse_verifier_metric(out)[1]:
                    errors.append(f"{pdir.relative_to(root)}: verifier does not accept witness_example {wex}: {out}")
        for item in list(data.get("verified_improvements", [])) + list(data.get("literature_records", [])):
            art = item.get("artifact")
            if not isinstance(art, str):
                continue
            apath = _safe_relpath(art, pdir)
            if apath is None or not apath.is_file():
                errors.append(f"{pdir.relative_to(root)}: missing verified artifact {art}")
                continue
            if not (run_verifiers and vpath is not None and vpath.is_file()):
                continue
            rc, out, timed_out = run_verifier(vpath, pdir, [*metric_args, str(apath)], timeout=60)
            if timed_out:
                errors.append(f"{vpath.relative_to(root)} timed out on artifact {art}")
                continue
            if rc != 0:
                errors.append(f"{vpath.relative_to(root)} failed on artifact {art}: {out}")
                continue
            verified_value, reason = parse_verifier_metric(out)
            if reason:
                errors.append(f"{pdir.relative_to(root)}: artifact {art}: {reason}")
            elif verified_value != item.get("metric_value"):
                errors.append(
                    f"{pdir.relative_to(root)}: artifact {art} verified {verified_value} != claimed {item.get('metric_value')}"
                )

    families, fam_errors = load_families(root)
    errors.extend(fam_errors)
    errors.extend(check_identity(loaded, families))

    profiles_dir = root / "profiles"
    if profiles_dir.is_dir():
        for prof_file in sorted(profiles_dir.glob("*.json")):
            try:
                pdata = json.loads(prof_file.read_text(encoding="utf-8"))
            except json.JSONDecodeError as exc:
                errors.append(f"{prof_file.relative_to(root)}: invalid JSON ({exc})")
                continue
            for err in validate_profile_data(pdata, prof_file.stem):
                errors.append(f"{prof_file.relative_to(root)}: {err}")

    errors.extend(check_privacy_and_secrets(root))
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate BeatArXiv repository.")
    parser.add_argument("--root", type=Path, default=REPO_ROOT)
    parser.add_argument("--verifiers", action="store_true", help="Run `verify.py --self-test` under python -O.")
    args = parser.parse_args(argv)

    errors = validate_repo(root=args.root, run_verifiers=args.verifiers)
    if errors:
        print(f"VALIDATION FAILED ({len(errors)} error(s)):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    count = len([p for p in (args.root / "papers").iterdir() if p.is_dir()])
    print(f"OK: validated {count} arXiv papers, SHA-256 pins, verifiers, and safety rules.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
