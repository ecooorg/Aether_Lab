"""Keep the twin experiment's finished attempts and comparisons in the private data repository.

The loop sends them as JSON in ``RECORDS``. They are added to ``lab/twin-history/history.jsonl`` of
Aether-data; a record already there (same ``id``) is not added again.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import store  # noqa: E402

NAME, FILE = "twin-history", "history.jsonl"


def merge(text: str, records: list[dict]) -> str:
    known = {json.loads(line)["id"] for line in text.splitlines() if line.strip()}
    for record in records:
        if record["id"] not in known:
            known.add(record["id"])
            text += json.dumps(record, sort_keys=True) + "\n"
    return text


def main() -> int:
    records = json.loads(os.environ["RECORDS"])
    if not isinstance(records, list) or not all(isinstance(r, dict) and isinstance(r.get("id"), str) for r in records):
        raise SystemExit("RECORDS must be a list of objects with an id")
    for attempt in range(1, 5):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / NAME
            store.get(NAME, folder)
            path = folder / FILE
            text = path.read_text(encoding="utf-8") if path.is_file() else ""
            path.write_text(merge(text, records), encoding="utf-8")
            if store.put(NAME, folder, f"twin history: {len(records)} records") == 0:
                return 0
        time.sleep(attempt * 5)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
