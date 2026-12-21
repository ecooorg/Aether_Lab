"""Merge a chat export (GET /api/export of aether-chat-api) into chat/messages.jsonl of ecooorg/Aether-data.

Records are keyed by their KV key; a newer copy of a record (status changes) replaces the older one, and records
that later vanished from KV stay in the archive for ever. Usage: merge_chat.py EXPORT.json ARCHIVE_DIR
"""

import json
import sys
from pathlib import Path


def merge(export: dict, archive_dir: Path) -> dict:
    path = archive_dir / "chat" / "messages.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    records = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                item = json.loads(line)
                records[item["key"]] = item
    before = len(records)
    for item in export.get("messages", []):
        if isinstance(item, dict) and item.get("key"):
            records[item["key"]] = item
    ordered = sorted(records.values(), key=lambda item: (str(item.get("created_at") or ""), item["key"]))
    path.write_text(
        "".join(json.dumps(item, ensure_ascii=False, sort_keys=True) + "\n" for item in ordered), encoding="utf-8"
    )
    (archive_dir / "chat" / "last-export.json").write_text(
        json.dumps({"exported_at": export.get("exported_at"), "records": len(ordered)}, indent=2) + "\n"
    )
    check(path, before)
    return {"before": before, "after": len(ordered)}


def check(path: Path, before: int) -> None:
    """Validation before the push (Aether-data runs no checks of its own, Core C3): every line parses, keys are
    unique and the archive never loses a record."""
    keys = [json.loads(line)["key"] for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if len(keys) != len(set(keys)):
        raise SystemExit("chat archive: duplicate keys")
    if len(keys) < before:
        raise SystemExit(f"chat archive: {before} records before, {len(keys)} after")


if __name__ == "__main__":
    print(json.dumps(merge(json.loads(Path(sys.argv[1]).read_text()), Path(sys.argv[2]))))
