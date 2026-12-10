#!/usr/bin/env python3
"""Problem identity registry for BeatArXiv (RFC 0002 prototype).

A problem ID is computed from a family and its normalized parameters. This script
is the one place that computes it. It reads

    families/<family>/family.json      current family version
    families/<family>/v<N>.json        frozen older versions
    problems/<problem-id>/problem.json one entry per problem
    papers/<id>/paper.json             the existing benchmarks (read only)

and writes nothing. Python 3.10+ standard library only.

    python3 scripts/problem_id.py check [--base-rev REV]
    python3 scripts/problem_id.py id --family schur --param k=6
    python3 scripts/problem_id.py resolve 2610-31362-schur-s6
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{2,63}$")
VERSION_FILE_RE = re.compile(r"^v([1-9][0-9]*)\.json$")
DIRECTION_OF_TRACK = {"lower": "maximize", "upper": "minimize"}
COMPARATORS = {
    "<=": lambda a, b: a <= b,
    "<": lambda a, b: a < b,
    ">=": lambda a, b: a >= b,
    ">": lambda a, b: a > b,
    "==": lambda a, b: a == b,
    "!=": lambda a, b: a != b,
}


class IdentityError(ValueError):
    """A family or parameter set that cannot be given an ID."""


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


# --------------------------------------------------------------------------
# Reading a tree: the working directory, or a git revision (for --base-rev).
# --------------------------------------------------------------------------

class FsTree:
    """Files under a directory on disk."""

    def __init__(self, root: Path) -> None:
        self.root = root

    def children(self, rel: str) -> list[str]:
        base = self.root / rel
        return sorted(p.name for p in base.iterdir()) if base.is_dir() else []

    def is_file(self, rel: str) -> bool:
        return (self.root / rel).is_file()

    def read_text(self, rel: str) -> str:
        return (self.root / rel).read_text(encoding="utf-8")


class GitTree:
    """Files as they stand at a git revision. Nothing from the revision is executed."""

    TOP = ("families", "problems", "papers", "schemas")

    def __init__(self, root: Path, rev: str) -> None:
        self.root = root
        self.rev = rev
        out = self._git("ls-tree", "-r", "-z", "--name-only", rev, "--", *self.TOP)
        self.paths = {p for p in out.split("\0") if p}

    def _git(self, *args: str) -> str:
        proc = subprocess.run(
            ["git", "-C", str(self.root), *args],
            capture_output=True, text=True, encoding="utf-8", check=False,
        )
        if proc.returncode != 0:
            raise IdentityError(f"git {args[0]} failed for {self.rev}: {proc.stderr.strip()}")
        return proc.stdout

    def children(self, rel: str) -> list[str]:
        prefix = rel.rstrip("/") + "/"
        return sorted({p[len(prefix):].split("/", 1)[0] for p in self.paths if p.startswith(prefix)})

    def is_file(self, rel: str) -> bool:
        return rel in self.paths

    def read_text(self, rel: str) -> str:
        return self._git("show", f"{self.rev}:{rel}")


# --------------------------------------------------------------------------
# A small validator for the JSON Schema subset used by the two schema files.
# --------------------------------------------------------------------------

_TYPES = {
    "object": lambda v: isinstance(v, dict),
    "array": lambda v: isinstance(v, list),
    "string": lambda v: isinstance(v, str),
    "integer": _is_int,
    "boolean": lambda v: isinstance(v, bool),
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "null": lambda v: v is None,
}
_SUPPORTED = {
    "$schema", "$id", "$defs", "$ref", "title", "description", "type", "properties", "required",
    "additionalProperties", "items", "enum", "const", "pattern", "minimum", "maximum",
    "minLength", "maxLength", "minItems", "maxItems", "uniqueItems", "x-xref-dbs",
}


def validate_schema(value: Any, schema: dict[str, Any], root: dict[str, Any], where: str = "$") -> list[str]:
    """Return a list of violations of `schema` by `value` (empty when valid)."""
    unknown = set(schema) - _SUPPORTED
    if unknown:
        return [f"{where}: schema uses unsupported keywords {sorted(unknown)}"]
    if "$ref" in schema:
        ref = schema["$ref"]
        if not ref.startswith("#/$defs/") or ref[8:] not in root.get("$defs", {}):
            return [f"{where}: unsupported $ref {ref!r}"]
        return validate_schema(value, root["$defs"][ref[8:]], root, where)
    errors: list[str] = []
    if "type" in schema:
        names = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        if not any(_TYPES[n](value) for n in names):
            return [f"{where}: expected {' or '.join(names)}"]
    if "enum" in schema and value not in schema["enum"]:
        errors.append(f"{where}: {value!r} is not one of {schema['enum']}")
    if "const" in schema and value != schema["const"]:
        errors.append(f"{where}: must equal {schema['const']!r}")
    if isinstance(value, str):
        if "pattern" in schema and not re.search(schema["pattern"], value):
            errors.append(f"{where}: {value!r} does not match {schema['pattern']}")
        if len(value) < schema.get("minLength", 0):
            errors.append(f"{where}: shorter than {schema['minLength']} characters")
        if "maxLength" in schema and len(value) > schema["maxLength"]:
            errors.append(f"{where}: longer than {schema['maxLength']} characters")
    if _is_int(value) or isinstance(value, float):
        if "minimum" in schema and value < schema["minimum"]:
            errors.append(f"{where}: below minimum {schema['minimum']}")
        if "maximum" in schema and value > schema["maximum"]:
            errors.append(f"{where}: above maximum {schema['maximum']}")
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0):
            errors.append(f"{where}: fewer than {schema['minItems']} items")
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            errors.append(f"{where}: more than {schema['maxItems']} items")
        if schema.get("uniqueItems"):
            seen = [json.dumps(v, sort_keys=True) for v in value]
            if len(seen) != len(set(seen)):
                errors.append(f"{where}: items must be unique")
        if "items" in schema:
            for i, item in enumerate(value):
                errors += validate_schema(item, schema["items"], root, f"{where}[{i}]")
    if isinstance(value, dict):
        props = schema.get("properties", {})
        for key in schema.get("required", []):
            if key not in value:
                errors.append(f"{where}: missing required key {key!r}")
        extra = schema.get("additionalProperties", True)
        for key, item in value.items():
            if key in props:
                errors += validate_schema(item, props[key], root, f"{where}.{key}")
            elif extra is False:
                errors.append(f"{where}: unexpected key {key!r}")
            elif isinstance(extra, dict):
                errors += validate_schema(item, extra, root, f"{where}.{key}")
    return errors


# --------------------------------------------------------------------------
# The ID function: validate, normalize, derive.
# --------------------------------------------------------------------------

def _operand(token: Any, params: dict[str, Any]) -> int:
    if _is_int(token):
        return token
    value = params.get(token)
    if not _is_int(value):
        raise IdentityError(f"constraint operand {token!r} is not an integer parameter")
    return value


def validate_params(family: dict[str, Any], params: Any) -> None:
    """Raise IdentityError unless `params` is a legal parameter set for `family`."""
    if not isinstance(params, dict):
        raise IdentityError("params must be an object")
    declared = [p["name"] for p in family["params"]]
    if set(params) != set(declared):
        raise IdentityError(f"params must be exactly {declared}, got {sorted(params)}")
    for spec in family["params"]:
        value = params[spec["name"]]
        if spec["type"] == "int":
            if not _is_int(value):
                raise IdentityError(f"{spec['name']} must be an integer, got {value!r}")
            if value < spec["min"] or ("max" in spec and value > spec["max"]):
                raise IdentityError(f"{spec['name']}={value} is outside the family's range")
        elif value not in spec["values"]:
            raise IdentityError(f"{spec['name']}={value!r} is not one of {spec['values']}")
    for left, op, right in family.get("constraints", []):
        if not COMPARATORS[op](_operand(left, params), _operand(right, params)):
            raise IdentityError(f"constraint {left} {op} {right} fails for {params}")


def _normalize_once(family: dict[str, Any], params: dict[str, Any]) -> dict[str, Any]:
    out = dict(params)
    for step in family.get("normalize", []):
        op = step["op"]
        if op == "round_up_to_even":
            out[step["param"]] += out[step["param"]] % 2
        elif op == "min_with_complement":
            out[step["param"]] = min(out[step["param"]], out[step["of"]] - out[step["param"]])
        elif op == "sort_group":
            values = sorted(out[name] for name in step["params"])
            for name, value in zip(step["params"], values):
                out[name] = value
        else:
            raise IdentityError(f"unknown normalize op {op!r}")
    return out


def normalize_params(family: dict[str, Any], params: dict[str, Any]) -> dict[str, Any]:
    """Return the canonical parameter set that names the same quantity as `params`."""
    validate_params(family, params)
    out = _normalize_once(family, params)
    validate_params(family, out)
    if _normalize_once(family, out) != out:
        raise IdentityError(f"normalization of {params} is not stable; fix the family's normalize steps")
    return out


def derive_id(family: dict[str, Any], params: dict[str, Any]) -> str:
    """The problem ID for `params` in `family`. Equal quantities give equal IDs."""
    canon = normalize_params(family, params)
    parts = [family["family"]]
    if family["version"] >= 2:
        parts.append(f"v{family['version']}")
    parts += [f"{spec['id_key']}{canon[spec['name']]}" for spec in family["params"]]
    problem_id = "-".join(parts)
    if not ID_RE.match(problem_id):
        raise IdentityError(f"derived ID {problem_id!r} is not a legal ID (3 to 64 of a-z, 0-9, hyphen)")
    return problem_id


SOURCE_PATTERNS = {
    "arxiv": r"^([0-9]{4}\.[0-9]{4,5}|[a-z-]+(\.[A-Z]{2})?/[0-9]{7})(v[0-9]+)?$",
    "doi": r"^10\.[0-9]{4,9}/\S+$",
    "url": r"^https://\S+$",
}


def check_sources(node: Any, where: str = "$") -> list[str]:
    """Every source object under `node` must carry a well-formed reference for its kind."""
    errors: list[str] = []
    if isinstance(node, dict):
        if set(node) >= {"kind", "ref"} and node["kind"] in SOURCE_PATTERNS:
            if not re.search(SOURCE_PATTERNS[node["kind"]], node["ref"]):
                errors.append(f"{where}: {node['ref']!r} is not a valid {node['kind']} reference")
        for key, value in node.items():
            errors += check_sources(value, f"{where}.{key}")
    elif isinstance(node, list):
        for i, value in enumerate(node):
            errors += check_sources(value, f"{where}[{i}]")
    return errors


def check_family_semantics(family: dict[str, Any]) -> list[str]:
    """Checks on a family document that the schema cannot express."""
    errors: list[str] = check_sources(family)
    slug = family["family"]
    if not family["tracks"]:
        errors.append("a family needs at least one track")
    if re.search(r"-v[0-9]+$", slug):
        errors.append("family name must not end in -v<N>; that suffix marks a family version")
    names = [p["name"] for p in family["params"]]
    if len(names) != len(set(names)):
        errors.append("parameter names must be unique")
    by_name = {p["name"]: p for p in family["params"]}
    for spec in family["params"]:
        key = spec["id_key"]
        if key == "v":
            errors.append(f"parameter {spec['name']}: id_key 'v' is reserved for the family version")
        if spec["type"] == "int":
            if not key:
                errors.append(f"parameter {spec['name']}: an integer parameter needs a non-empty id_key")
            if "min" not in spec or "values" in spec:
                errors.append(f"parameter {spec['name']}: integer parameters take min (and max), not values")
            elif spec["min"] < 0:
                errors.append(f"parameter {spec['name']}: min must be >= 0 so the token has no sign")
        elif "values" not in spec or "min" in spec or "max" in spec:
            errors.append(f"parameter {spec['name']}: enum parameters take values, not min or max")
        elif not key and any(not v[0].isalpha() for v in spec["values"]):
            errors.append(f"parameter {spec['name']}: with an empty id_key every value must start with a letter")

    def int_param(name: Any) -> bool:
        return name in by_name and by_name[name]["type"] == "int"

    for left, op, right in family.get("constraints", []):
        if op not in COMPARATORS:
            errors.append(f"constraint comparator {op!r} is not one of {sorted(COMPARATORS)}")
        for token in (left, right):
            if not _is_int(token) and not int_param(token):
                errors.append(f"constraint operand {token!r} is not an integer parameter")
    for step in family.get("normalize", []):
        used = [step.get("param"), step.get("of")] if step["op"] != "sort_group" else list(step.get("params", []))
        need = {"round_up_to_even": ["param"], "min_with_complement": ["param", "of"], "sort_group": ["params"]}
        for key in need[step["op"]]:
            if key not in step:
                errors.append(f"normalize step {step['op']} needs {key!r}")
        for name in used:
            if name is not None and not int_param(name):
                errors.append(f"normalize step {step['op']}: {name!r} is not an integer parameter")
    for name, track in family["tracks"].items():
        cert = track["certificate"]
        if cert["kind"] == "none" and "trust" in cert:
            errors.append(f"track {name}: a track without a certificate has no trust level")
        if cert["kind"] != "none" and "trust" not in cert:
            errors.append(f"track {name}: say whether the certificate is checked against the definition or a theorem")
        if cert.get("trust") == "theorem" and not cert.get("relies_on"):
            errors.append(f"track {name}: a theorem-backed certificate must cite what it relies_on")
    for xref in family.get("xrefs", []):
        if "index_param" in xref and xref["index_param"] not in by_name:
            errors.append(f"xref {xref['db']}:{xref['id']}: index_param is not a parameter")
    if errors:
        return errors
    for example in family.get("id_examples", []):
        try:
            got = derive_id(family, example["params"])
        except IdentityError as exc:
            errors.append(f"id_example {example['params']}: {exc}")
            continue
        if got != example["id"]:
            errors.append(f"id_example {example['params']}: computed {got}, file says {example['id']}")
    return errors


# --------------------------------------------------------------------------
# The registry and its checks.
# --------------------------------------------------------------------------

@dataclass
class Registry:
    families: dict[tuple[str, int], dict[str, Any]] = field(default_factory=dict)
    current: dict[str, int] = field(default_factory=dict)
    problems: dict[str, dict[str, Any]] = field(default_factory=dict)
    aliases: dict[str, str] = field(default_factory=dict)
    papers: dict[str, dict[str, Any]] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)

    def resolve(self, name: str) -> str | None:
        """The current problem ID for an ID or an alias, or None."""
        if name in self.problems:
            return name
        return self.aliases.get(name)

    def family_of(self, problem: dict[str, Any]) -> dict[str, Any] | None:
        return self.families.get((problem.get("family"), problem.get("family_version")))


def _read_json(tree: Any, rel: str, errors: list[str]) -> Any:
    try:
        return json.loads(tree.read_text(rel))
    except (OSError, ValueError, IdentityError) as exc:
        errors.append(f"{rel}: cannot read JSON ({exc})")
        return None


def _load_schema(name: str) -> dict[str, Any]:
    return json.loads((REPO_ROOT / "schemas" / name).read_text(encoding="utf-8"))


def _load_families(tree: Any, reg: Registry) -> None:
    schema = _load_schema("family.schema.json")
    for slug in tree.children("families"):
        files = tree.children(f"families/{slug}")
        if "family.json" not in files:
            reg.errors.append(f"families/{slug}: missing family.json")
            continue
        versions: dict[int, str] = {}
        for name in files:
            match = VERSION_FILE_RE.match(name)
            if match:
                versions[int(match.group(1))] = name
            elif name != "family.json":
                reg.errors.append(f"families/{slug}/{name}: unexpected file")
        loaded: dict[str, dict[str, Any]] = {}
        for name in ["family.json", *versions.values()]:
            rel = f"families/{slug}/{name}"
            doc = _read_json(tree, rel, reg.errors)
            if doc is None:
                continue
            problems = validate_schema(doc, schema, schema) or check_family_semantics(doc)
            if not problems and doc["family"] != slug:
                problems = [f"family is {doc['family']!r} but the folder is {slug!r}"]
            if problems:
                reg.errors += [f"{rel}: {p}" for p in problems]
                continue
            loaded[name] = doc
        if "family.json" not in loaded:
            continue
        current = loaded["family.json"]["version"]
        reg.current[slug] = current
        reg.families[(slug, current)] = loaded["family.json"]
        for number in range(1, current):
            name = versions.get(number)
            if name is None:
                reg.errors.append(f"families/{slug}: version {current} is current but v{number}.json is missing")
            elif name in loaded and loaded[name]["version"] != number:
                reg.errors.append(f"families/{slug}/{name}: version field must be {number}")
            elif name in loaded:
                reg.families[(slug, number)] = loaded[name]
        for number in versions:
            if number >= current:
                reg.errors.append(f"families/{slug}/v{number}.json: only versions below {current} are frozen files")


def _load_papers(tree: Any, reg: Registry) -> None:
    for slug in tree.children("papers"):
        rel = f"papers/{slug}/paper.json"
        if tree.is_file(rel):
            doc = _read_json(tree, rel, reg.errors)
            if isinstance(doc, dict) and isinstance(doc.get("id"), str):
                reg.papers[doc["id"]] = doc


def _paper_for(reg: Registry, name: str) -> dict[str, Any] | None:
    """A benchmark by its id, or by an alias recorded in its paper.json."""
    if name in reg.papers:
        return reg.papers[name]
    for doc in reg.papers.values():
        if name in (doc.get("aliases") or []):
            return doc
    return None


def _parse_ref(ref: str) -> tuple[str, str | None]:
    name, _, track = ref.partition("#")
    return name, (track or None)


def _check_problem(tree: Any, reg: Registry, pid: str, doc: dict[str, Any], dbs: dict[str, Any]) -> list[str]:
    errors: list[str] = check_sources(doc)
    if not doc["tracks"]:
        errors.append("a problem needs at least one track")
    family = reg.family_of(doc)
    if family is None:
        return [f"family {doc['family']!r} version {doc['family_version']} is not defined under families/"]
    try:
        canon = normalize_params(family, doc["params"])
        if canon != doc["params"]:
            errors.append(f"params are not in normal form; store {canon} (ID {derive_id(family, canon)})")
        elif derive_id(family, doc["params"]) != pid:
            errors.append(f"id must be {derive_id(family, doc['params'])} for these params")
    except IdentityError as exc:
        errors.append(str(exc))
    for alias in doc.get("aliases", []):
        if alias == pid:
            errors.append("a problem cannot list its own id as an alias")
    for name, track in doc["tracks"].items():
        fam_track = family["tracks"].get(name)
        if fam_track is None:
            errors.append(f"track {name}: the family defines no such track")
            continue
        legacy = track.get("legacy")
        if track["scoring"] == "literature-only":
            if legacy is not None:
                errors.append(f"track {name}: a literature-only track has no verifier to point at")
            continue
        if fam_track["certificate"]["kind"] == "none":
            errors.append(f"track {name}: the family accepts no certificate for it, so it must be literature-only")
            continue
        if legacy is None:
            errors.append(f"track {name}: a {track['scoring']} track must say which verifier checks it (legacy)")
            continue
        paper = _paper_for(reg, legacy["benchmark"])
        if paper is None:
            errors.append(f"track {name}: legacy benchmark {legacy['benchmark']!r} is not under papers/")
            continue
        if legacy["scored_there"] != (track["scoring"] == "scored"):
            errors.append(f"track {name}: scoring 'scored' and legacy.scored_there must agree")
        if legacy["scored_there"]:
            direction = paper.get("bound", {}).get("direction")
            if direction != DIRECTION_OF_TRACK[name]:
                errors.append(f"track {name}: benchmark {paper['id']} scores direction {direction!r}")
            paper_args = paper.get("verification", {}).get("metric_args", [])
            if legacy.get("metric_args", []) != paper_args:
                errors.append(f"track {name}: metric_args differ from benchmark {paper['id']} ({paper_args})")
    for xref in doc.get("xrefs", []):
        spec = dbs.get(xref["db"])
        label = f"xref {xref['db']}:{xref['id']}"
        if spec is None:
            errors.append(f"{label}: unknown db (known: {sorted(dbs)})")
            continue
        if not re.search(spec["id_pattern"], xref["id"]):
            errors.append(f"{label}: id does not match {spec['id_pattern']}")
        if spec.get("needs_url") and "url" not in xref:
            errors.append(f"{label}: this db needs a url")
        if spec.get("live") and "observed" not in xref:
            errors.append(f"{label}: a live source needs observed.date and observed.value")
        if "track" in xref and xref["track"] not in doc["tracks"]:
            errors.append(f"{label}: track {xref['track']!r} is not a track of this problem")
        for fam_xref in family.get("xrefs", []):
            same = (fam_xref["db"], fam_xref["id"]) == (xref["db"], xref["id"])
            if same and "index_param" in fam_xref and xref.get("index") != str(doc["params"][fam_xref["index_param"]]):
                errors.append(f"{label}: index must be the value of parameter {fam_xref['index_param']}")
    prov = doc.get("provenance", {})
    for key in ("baselines", "literature"):
        for i, claim in enumerate(prov.get(key, [])):
            if claim["track"] not in doc["tracks"]:
                errors.append(f"provenance.{key}[{i}]: track {claim['track']!r} is not a track of this problem")
    for i, rel in enumerate(doc.get("relations", [])):
        label = f"relations[{i}] ({rel['type']})"
        target, target_track = _parse_ref(rel["target"])
        if rel["type"] == "implies_bound_on":
            if rel.get("from_track") not in doc["tracks"]:
                errors.append(f"{label}: from_track must be a track of this problem")
            if target_track is None:
                errors.append(f"{label}: target must name a track, as in <id>#upper")
            if rel.get("carries_bound") and not ("transfer" in rel and tree.is_file(rel["transfer"])):
                errors.append(f"{label}: a bound is carried along an edge only when a transfer verifier file exists")
        elif target_track is not None or "from_track" in rel or rel.get("carries_bound"):
            errors.append(f"{label}: only implies_bound_on edges name tracks or carry bounds")
    return errors


def load_registry(tree: Any) -> Registry:
    """Load families, problems and legacy benchmarks from `tree` and run every check."""
    reg = Registry()
    schema = _load_schema("problem.schema.json")
    dbs = schema["x-xref-dbs"]
    _load_families(tree, reg)
    _load_papers(tree, reg)
    for slug in tree.children("problems"):
        rel = f"problems/{slug}/problem.json"
        if not tree.is_file(rel):
            reg.errors.append(f"problems/{slug}: missing problem.json")
            continue
        doc = _read_json(tree, rel, reg.errors)
        if doc is None:
            continue
        problems = validate_schema(doc, schema, schema)
        if not problems and doc["id"] != slug:
            problems = [f"id is {doc['id']!r} but the folder is {slug!r}"]
        if problems:
            reg.errors += [f"{rel}: {p}" for p in problems]
            continue
        reg.problems[slug] = doc
    # Aliases: unique, and disjoint from the IDs.
    for pid, doc in reg.problems.items():
        for alias in doc.get("aliases", []):
            if alias in reg.problems:
                reg.errors.append(f"problems/{pid}: alias {alias!r} is the id of another problem")
            elif alias in reg.aliases and reg.aliases[alias] != pid:
                reg.errors.append(f"problems/{pid}: alias {alias!r} is already an alias of {reg.aliases[alias]}")
            else:
                reg.aliases[alias] = pid
    seen_params: dict[str, str] = {}
    seen_xrefs: dict[tuple[str, str, str], str] = {}
    scored: dict[str, str] = {}
    for pid, doc in reg.problems.items():
        reg.errors += [f"problems/{pid}: {e}" for e in _check_problem(tree, reg, pid, doc, dbs)]
        key = json.dumps([doc["family"], doc["family_version"], doc["params"]], sort_keys=True)
        if key in seen_params:
            reg.errors.append(f"problems/{pid}: same family, version and params as {seen_params[key]}")
        seen_params[key] = pid
        for xref in doc.get("xrefs", []):
            if xref["match"] != "exact":
                continue
            xkey = (xref["db"], xref["id"], xref.get("index", ""))
            if xkey in seen_xrefs and seen_xrefs[xkey] != pid:
                reg.errors.append(
                    f"problems/{pid}: exact xref {':'.join(xkey)} is also claimed by {seen_xrefs[xkey]}; "
                    "one of the two is a duplicate or a mismatch"
                )
            seen_xrefs[xkey] = pid
        for name, track in doc["tracks"].items():
            legacy = track.get("legacy")
            if legacy and legacy["scored_there"]:
                paper = _paper_for(reg, legacy["benchmark"])
                bench = paper["id"] if paper else legacy["benchmark"]
                if bench in scored:
                    reg.errors.append(f"problems/{pid}#{name}: benchmark {bench} is already scored by {scored[bench]}")
                scored[bench] = f"{pid}#{name}"
        for i, rel in enumerate(doc.get("relations", [])):
            target, target_track = _parse_ref(rel["target"])
            resolved = reg.resolve(target)
            if resolved is None:
                reg.errors.append(f"problems/{pid}: relations[{i}] target {target!r} does not resolve")
            elif resolved == pid:
                reg.errors.append(f"problems/{pid}: relations[{i}] points at the problem itself")
            elif target_track is not None and target_track not in reg.problems[resolved]["tracks"]:
                reg.errors.append(f"problems/{pid}: relations[{i}] target has no track {target_track!r}")
    # Every existing benchmark id must resolve, and to the problem that scores it.
    if reg.problems:
        for bench in sorted(reg.papers):
            resolved = reg.resolve(bench)
            if resolved is None:
                reg.errors.append(f"papers/{bench}: this benchmark id is not an id or alias of any problem")
            elif not scored.get(bench, "").startswith(resolved + "#"):
                reg.errors.append(f"papers/{bench}: resolves to {resolved}, which has no track scored by it")
    return reg


def load_identities(tree: Any) -> Registry:
    """Only the ids, aliases and identity fields at `tree`, with no validation.

    Used for the base revision: whatever resolved there must keep resolving, even if
    the base would not pass today's checks.
    """
    reg = Registry()
    for slug in tree.children("problems"):
        rel = f"problems/{slug}/problem.json"
        doc = _read_json(tree, rel, reg.errors) if tree.is_file(rel) else None
        if not isinstance(doc, dict):
            continue
        reg.problems[slug] = doc
    for pid, doc in reg.problems.items():
        aliases = doc.get("aliases")
        for alias in aliases if isinstance(aliases, list) else []:
            if isinstance(alias, str) and alias not in reg.problems:
                reg.aliases.setdefault(alias, pid)
    return reg


def check_history(base: Registry, head: Registry) -> list[str]:
    """IDs and aliases never retire: everything that resolved at `base` resolves at `head`."""
    errors: list[str] = []
    for pid, old in base.problems.items():
        resolved = head.resolve(pid)
        if resolved is None:
            errors.append(f"{pid}: was a problem id and no longer resolves; keep it as an alias")
        elif resolved == pid:
            new = head.problems[pid]
            if old.get("params") == {} and old.get("family") != new.get("family"):
                # A one-off (parameterless family) promoted into a parametric family
                # under the same id string. Whether the meaning is kept is for review.
                continue
            for key in ("family", "family_version", "params"):
                if old.get(key) != new.get(key):
                    errors.append(f"{pid}: {key} changed; a change of meaning needs a new id")
    for alias, old_target in base.aliases.items():
        resolved = head.resolve(alias)
        if resolved is None:
            errors.append(f"{alias}: was an alias of {old_target} and no longer resolves")
        elif resolved != head.resolve(old_target):
            errors.append(f"{alias}: was an alias of {old_target} and now points at {resolved}")
    return errors


# --------------------------------------------------------------------------
# Command line.
# --------------------------------------------------------------------------

def _parse_param(text: str) -> tuple[str, Any]:
    name, sep, value = text.partition("=")
    if not sep or not name:
        raise IdentityError(f"--param must look like name=value, got {text!r}")
    return name, int(value) if re.fullmatch(r"-?[0-9]+", value) else value


def cmd_check(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    head = load_registry(FsTree(root))
    errors = list(head.errors)
    if args.base_rev and not errors:
        try:
            errors += check_history(load_identities(GitTree(root, args.base_rev)), head)
        except IdentityError as exc:
            errors.append(str(exc))
    if errors:
        for line in errors:
            print(f"ERROR: {line}", file=sys.stderr)
        print(f"FAILED: {len(errors)} problem-identity error(s).", file=sys.stderr)
        return 1
    print(
        f"OK: {len(head.current)} families, {len(head.problems)} problems, {len(head.aliases)} aliases; "
        f"every id matches its family and params, and all {len(head.papers)} benchmark ids resolve."
    )
    return 0


def cmd_id(args: argparse.Namespace) -> int:
    reg = load_registry(FsTree(Path(args.root).resolve()))
    version = args.version or reg.current.get(args.family)
    family = reg.families.get((args.family, version))
    if family is None:
        print(f"ERROR: no family {args.family!r} (version {version})", file=sys.stderr)
        return 1
    try:
        params = dict(_parse_param(p) for p in args.param)
        canon = normalize_params(family, params)
        problem_id = derive_id(family, canon)
    except IdentityError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({
        "id": problem_id,
        "family": args.family,
        "family_version": version,
        "params": canon,
        "normalized": canon != params,
        "registered": problem_id in reg.problems,
    }, indent=2))
    return 0


def cmd_resolve(args: argparse.Namespace) -> int:
    reg = load_registry(FsTree(Path(args.root).resolve()))
    name, track = _parse_ref(args.name)
    resolved = reg.resolve(name)
    if resolved is None:
        print(f"ERROR: {name!r} is not a problem id or alias", file=sys.stderr)
        return 1
    doc = reg.problems[resolved]
    if track is not None and track not in doc["tracks"]:
        print(f"ERROR: {resolved} has no track {track!r}", file=sys.stderr)
        return 1
    print(json.dumps({
        "query": args.name,
        "id": resolved,
        "via": "id" if name == resolved else "alias",
        "family": doc["family"],
        "family_version": doc["family_version"],
        "params": doc["params"],
        "tracks": {k: v for k, v in doc["tracks"].items() if track in (None, k)},
    }, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=str(REPO_ROOT), help="Repository root (default: this checkout).")
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("check", help="Run every identity check.")
    check.add_argument("--base-rev", help="Also require that every id and alias at this git revision still resolves.")
    check.set_defaults(func=cmd_check)
    derive = sub.add_parser("id", help="Compute the ID for a family and parameters.")
    derive.add_argument("--family", required=True)
    derive.add_argument("--version", type=int, help="Family version (default: current).")
    derive.add_argument("--param", action="append", default=[], metavar="NAME=VALUE")
    derive.set_defaults(func=cmd_id)
    resolve = sub.add_parser("resolve", help="Look up an ID, an alias, or <id>#<track>.")
    resolve.add_argument("name")
    resolve.set_defaults(func=cmd_resolve)
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
