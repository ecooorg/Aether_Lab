"""The file of a series of lives: JSON, as `island.trial` writes it, kept gzipped in the private store."""

import gzip
import json
from pathlib import Path


def read(path) -> list:
    data = Path(path).read_bytes()
    return json.loads(gzip.decompress(data) if data[:2] == b"\x1f\x8b" else data)
