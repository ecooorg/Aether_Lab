"""Checks messages, journal rows and comparison records against the published formats.

The formats in ``world/schemas/`` are mirrors; the originals are in ecooorg/Aether, ``schemas/world/``. Only the part of
JSON Schema that they use is understood, and an unknown keyword is an error rather than ignored.
"""

from __future__ import annotations

import functools
import json
import math
import re
from pathlib import Path
from typing import Any

BOARD_VERSION = "1"
FOLDER = Path(__file__).with_name("schemas")
SILENT = {"$schema", "$id", "title", "description"}
TYPES = {"object": dict, "array": list, "string": str, "boolean": bool, "null": type(None)}


class FormatError(ValueError):
    """The data does not follow its format."""


@functools.cache
def schema(name: str) -> dict[str, Any]:
    return json.loads((FOLDER / f"{name}.schema.json").read_text(encoding="utf-8"))


def _is(value: Any, kind: str) -> bool:
    if kind == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if kind == "number":
        return isinstance(value, int | float) and not isinstance(value, bool) and math.isfinite(value)
    return isinstance(value, TYPES[kind])


def problems(value: Any, rule: dict[str, Any], where: str = "$") -> list[str]:
    """What is wrong with ``value``; an empty list means nothing."""
    found: list[str] = []
    if "type" in rule and not _is(value, rule["type"]):
        return [f"{where}: not of type {rule['type']}"]
    for key, wanted in rule.items():
        if key in SILENT or key == "type":
            continue
        if key == "const":
            if value != wanted or type(value) is not type(wanted):
                found.append(f"{where}: must be {wanted!r}")
        elif key == "enum":
            if value not in wanted:
                found.append(f"{where}: must be one of {wanted}")
        elif key == "required":
            found += [f"{where}: {name} is missing" for name in wanted if name not in value]
        elif key == "properties":
            for name in sorted(value.keys() & wanted.keys()):
                found += problems(value[name], wanted[name], f"{where}.{name}")
        elif key == "additionalProperties":
            for name in sorted(value.keys() - rule.get("properties", {}).keys()):
                if wanted is False:
                    found.append(f"{where}: {name} is unknown")
                else:
                    found += problems(value[name], wanted, f"{where}.{name}")
        elif key == "items":
            for place, item in enumerate(value):
                found += problems(item, wanted, f"{where}[{place}]")
        elif key in ("minimum", "minItems", "minLength"):
            if (value if key == "minimum" else len(value)) < wanted:
                found.append(f"{where}: below {key} {wanted}")
        elif key in ("maximum", "maxItems", "maxLength"):
            if (value if key == "maximum" else len(value)) > wanted:
                found.append(f"{where}: above {key} {wanted}")
        elif key == "pattern":
            if not re.search(wanted, value):
                found.append(f"{where}: does not look like {wanted}")
        elif key == "anyOf":
            tries = [problems(value, option, where) for option in wanted]
            if all(tries):
                found += min(tries, key=len)
        elif key == "oneOf":  # told apart by their constant ``kind``
            kinds = {option["properties"]["kind"]["const"]: option for option in wanted}
            kind = value.get("kind") if isinstance(value, dict) else None
            if not isinstance(kind, str) or kind not in kinds:
                found.append(f"{where}: unknown kind {kind!r}")
            else:
                found += problems(value, kinds[kind], where)
        else:
            raise FormatError(f"keyword {key!r} is not understood")
    return found


def check(value: Any, name: str) -> None:
    """Raises ``FormatError`` unless ``value`` follows the format ``name``."""
    wrong = problems(value, schema(name))
    if wrong:
        raise FormatError(f"{name}: " + "; ".join(wrong[:5]))
