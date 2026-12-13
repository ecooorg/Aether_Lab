"""Deterministic serialization, a small JSON-schema validator and schema migrations (standard library only)."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

SCHEMA_DIR = Path(__file__).resolve().parents[2] / "state" / "schemas"
# A guard against a corrupt or hostile file, not a size budget. The world model is rewritten with indent=2 and reached 1.99 MB at
# ledger entry ~290 (5458 states, 2529 prediction records); the finalizer then refused every run. It grows about 7 KB per entry (3000 entries ~ 23 MB).
MAX_JSON_BYTES = 50_000_000


class SchemaError(ValueError):
    pass


def canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def digest(value: Any) -> str:
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def pretty(value: Any) -> str:
    return json.dumps(value, indent=2, sort_keys=True, ensure_ascii=True) + "\n"


def read_json(path: Path) -> Any:
    if path.stat().st_size > MAX_JSON_BYTES:
        raise SchemaError(f"{path.name} is too large")
    return json.loads(path.read_text(encoding="utf-8"))


def load_schema(name: str) -> dict[str, Any]:
    return json.loads((SCHEMA_DIR / f"{name}.schema.json").read_text(encoding="utf-8"))


_TYPES: dict[str, Any] = {"object": dict, "array": list, "string": str, "integer": int, "number": (int, float), "boolean": bool, "null": type(None)}


def _is(value: Any, name: str) -> bool:
    if name in ("integer", "number") and isinstance(value, bool):
        return False
    return isinstance(value, _TYPES[name])


def check(schema: dict[str, Any], value: Any, path: str = "$") -> list[str]:
    """Validate ``value``; supports type, enum, const, required, properties, additionalProperties, items, pattern,
    minimum, maximum, minLength, maxLength, minItems, maxItems. Returns a list of problems."""
    errors: list[str] = []
    wanted = schema.get("type")
    if wanted is not None:
        names = wanted if isinstance(wanted, list) else [wanted]
        if not any(_is(value, name) for name in names):
            return [f"{path}: expected {'/'.join(names)}"]
    if "enum" in schema and value not in schema["enum"]:
        errors.append(f"{path}: not one of the allowed values")
    if "const" in schema and value != schema["const"]:
        errors.append(f"{path}: must equal {schema['const']!r}")
    if isinstance(value, str):
        if "pattern" in schema and not re.search(schema["pattern"], value):
            errors.append(f"{path}: does not match the required pattern")
        if len(value) < schema.get("minLength", 0) or len(value) > schema.get("maxLength", 10**9):
            errors.append(f"{path}: bad length")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            errors.append(f"{path}: below minimum")
        if "maximum" in schema and value > schema["maximum"]:
            errors.append(f"{path}: above maximum")
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0) or len(value) > schema.get("maxItems", 10**9):
            errors.append(f"{path}: bad item count")
        if "items" in schema:
            for index, item in enumerate(value):
                errors.extend(check(schema["items"], item, f"{path}[{index}]"))
    if isinstance(value, dict):
        for key in schema.get("required", []):
            if key not in value:
                errors.append(f"{path}: missing {key}")
        properties = schema.get("properties", {})
        for key, item in value.items():
            if key in properties:
                errors.extend(check(properties[key], item, f"{path}.{key}"))
            elif schema.get("additionalProperties") is False:
                errors.append(f"{path}: unexpected property {key}")
            elif isinstance(schema.get("additionalProperties"), dict):
                errors.extend(check(schema["additionalProperties"], item, f"{path}.{key}"))
    return errors


def validate(name: str, value: Any) -> list[str]:
    return check(load_schema(name), value)


def require_valid(name: str, value: Any) -> None:
    problems = validate(name, value)
    if problems:
        raise SchemaError(f"{name}: " + "; ".join(problems[:5]))


MIGRATIONS: dict[str, dict[int, Any]] = {}  # schema family -> {from_version: function}


def migrate(family: str, version: int, data: dict[str, Any], target: int) -> dict[str, Any]:
    """Apply registered migrations step by step; an unknown path is an error, never a guess."""
    current = version
    while current < target:
        step = MIGRATIONS.get(family, {}).get(current)
        if step is None:
            raise SchemaError(f"no migration for {family} v{current}")
        data = step(data)
        current += 1
    if current > target:
        raise SchemaError(f"{family} v{current} is newer than supported v{target}")
    return data
