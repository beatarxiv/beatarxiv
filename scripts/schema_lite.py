#!/usr/bin/env python3
"""A small, stdlib-only validator for the JSON Schema subset BeatArXiv schemas use.

Supported keywords: type, enum, const, pattern, minLength, maxLength, minimum, maximum,
exclusiveMinimum, required, properties, additionalProperties (bool or schema), items,
minItems, maxItems, uniqueItems, anyOf, and local "$ref" ("#/..." or "<file>#/...",
resolved against the schemas/ folder). Unknown keywords are ignored, the same as in JSON
Schema, so annotations such as "description" are fine.

Zero third-party dependencies (Python 3.10+ standard library only).
"""

from __future__ import annotations

import json
import math
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

SCHEMA_DIR = Path(__file__).resolve().parent.parent / "schemas"

_TYPES: dict[str, tuple[type, ...]] = {
    "object": (dict,),
    "array": (list,),
    "string": (str,),
    "boolean": (bool,),
    "null": (type(None),),
    "integer": (int,),
    "number": (int, float),
}


@lru_cache(maxsize=None)
def load_schema(name: str, schema_dir: str = str(SCHEMA_DIR)) -> dict[str, Any]:
    return json.loads((Path(schema_dir) / name).read_text(encoding="utf-8"))


@lru_cache(maxsize=None)
def _compile(pattern: str) -> re.Pattern[str]:
    """In JSON Schema a closing "$" matches only the very end. In Python it also allows a final newline.

    After an odd number of backslashes the "$" is escaped. It is then a literal dollar and stays as it is.
    """
    body = pattern.removesuffix("$")
    escaped = (len(body) - len(body.rstrip("\\"))) % 2 == 1
    return re.compile(pattern if body == pattern or escaped else body + r"\Z")


def _is_type(value: Any, name: str) -> bool:
    if name in ("integer", "number") and isinstance(value, bool):
        return False
    if name == "number" and isinstance(value, float) and not math.isfinite(value):
        return False
    return isinstance(value, _TYPES[name])


def _json_equal(a: Any, b: Any) -> bool:
    """JSON Schema equality: bools never equal numbers; mathematically equal numbers match."""
    if isinstance(a, bool) or isinstance(b, bool):
        return isinstance(a, bool) and isinstance(b, bool) and a is b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        if isinstance(a, float) and not math.isfinite(a):
            return False
        if isinstance(b, float) and not math.isfinite(b):
            return False
        return a == b
    if type(a) is not type(b):
        return False
    if isinstance(a, list):
        return len(a) == len(b) and all(_json_equal(x, y) for x, y in zip(a, b))
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(_json_equal(a[k], b[k]) for k in a)
    return a == b


def _canonical_key(value: Any) -> Any:
    """Hashable canonical key consistent with _json_equal for uniqueItems checks."""
    if isinstance(value, bool):
        return ("bool", value)
    if value is None:
        return ("null", None)
    if isinstance(value, int):
        return ("num", value)
    if isinstance(value, float):
        if not math.isfinite(value):
            return ("nonfinite", repr(value), id(value))
        return ("num", int(value) if value.is_integer() else value)
    if isinstance(value, str):
        return ("str", value)
    if isinstance(value, list):
        return ("list", tuple(_canonical_key(x) for x in value))
    if isinstance(value, dict):
        return ("dict", tuple(sorted((k, _canonical_key(v)) for k, v in value.items())))
    return ("other", type(value).__name__, id(value))


def _resolve(ref: str, root: dict[str, Any], schema_dir: str) -> tuple[dict[str, Any], dict[str, Any]]:
    file_part, _, pointer = ref.partition("#")
    doc = load_schema(file_part, schema_dir) if file_part else root
    node: Any = doc
    for part in [p for p in pointer.split("/") if p]:
        node = node[part]
    return node, doc


def validate(instance: Any, schema: dict[str, Any], path: str = "", root: dict[str, Any] | None = None,
             schema_dir: str = str(SCHEMA_DIR)) -> list[str]:
    """Return a list of human-readable errors; empty means valid."""
    root = schema if root is None else root
    where = path or "<root>"
    if "$ref" in schema:
        target, doc = _resolve(schema["$ref"], root, schema_dir)
        return validate(instance, target, path, doc, schema_dir)

    errors: list[str] = []
    if "type" in schema:
        names = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        if not any(_is_type(instance, n) for n in names):
            return [f"{where}: expected {' or '.join(names)}, got {type(instance).__name__}"]
    if "enum" in schema and not any(_json_equal(instance, item) for item in schema["enum"]):
        errors.append(f"{where}: {instance!r} is not one of {schema['enum']}")
    if "const" in schema and not _json_equal(instance, schema["const"]):
        errors.append(f"{where}: must equal {schema['const']!r}")

    if isinstance(instance, str):
        if "pattern" in schema and not _compile(schema["pattern"]).search(instance):
            errors.append(f"{where}: {instance!r} does not match {schema['pattern']}")
        if len(instance) < schema.get("minLength", 0):
            errors.append(f"{where}: shorter than {schema['minLength']} characters")
        if "maxLength" in schema and len(instance) > schema["maxLength"]:
            errors.append(f"{where}: longer than {schema['maxLength']} characters")

    if _is_type(instance, "number"):
        if "minimum" in schema and instance < schema["minimum"]:
            errors.append(f"{where}: {instance} < minimum {schema['minimum']}")
        if "maximum" in schema and instance > schema["maximum"]:
            errors.append(f"{where}: {instance} > maximum {schema['maximum']}")
        if "exclusiveMinimum" in schema and instance <= schema["exclusiveMinimum"]:
            errors.append(f"{where}: {instance} must be > {schema['exclusiveMinimum']}")

    if isinstance(instance, dict):
        for key in schema.get("required", []):
            if key not in instance:
                errors.append(f"{where}: missing required key {key!r}")
        props = schema.get("properties", {})
        extra = schema.get("additionalProperties", True)
        for key, value in instance.items():
            sub = f"{path}.{key}" if path else key
            if key in props:
                errors.extend(validate(value, props[key], sub, root, schema_dir))
            elif extra is False:
                errors.append(f"{where}: unexpected key {key!r}")
            elif isinstance(extra, dict):
                errors.extend(validate(value, extra, sub, root, schema_dir))

    if isinstance(instance, list):
        if len(instance) < schema.get("minItems", 0):
            errors.append(f"{where}: fewer than {schema['minItems']} items")
        if "maxItems" in schema and len(instance) > schema["maxItems"]:
            errors.append(f"{where}: more than {schema['maxItems']} items")
        if schema.get("uniqueItems"):
            seen: set[Any] = set()
            has_dup = False
            for x in instance:
                key = _canonical_key(x)
                if key in seen:
                    has_dup = True
                    break
                seen.add(key)
            if has_dup:
                errors.append(f"{where}: items must be unique")
        if "items" in schema:
            for idx, item in enumerate(instance):
                errors.extend(validate(item, schema["items"], f"{path}[{idx}]", root, schema_dir))

    if "anyOf" in schema and not any(not validate(instance, alt, path, root, schema_dir) for alt in schema["anyOf"]):
        errors.append(f"{where}: does not match any allowed form")
    return errors
