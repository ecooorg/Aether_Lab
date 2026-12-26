"""The board: an append-only list of checked messages. Chains know each other only through it."""

from __future__ import annotations

import gzip
import hashlib
import json
from collections.abc import Callable, Iterable
from pathlib import Path

from world.formats import check


class Board:
    def __init__(self, session: int, steps: Callable[[], int]) -> None:
        self.session, self._steps = session, steps
        self.messages: list[dict] = []

    def post(self, sender: str, kind: str, body: dict, *, to: str | None = None, source: str = "own") -> str:
        """Adds a message and returns its number; a malformed one stops the session."""
        message = {
            "id": f"m-{len(self.messages) + 1:07d}",
            "session": self.session,
            "from": sender,
            "kind": kind,
            "at_step": self._steps(),
            "source": source,
            "body": body,
        }
        if to is not None:
            message["to"] = to
        check(message, "board-message")
        self.messages.append(message)
        return message["id"]

    def of(self, *kinds: str) -> Iterable[dict]:
        return (message for message in self.messages if message["kind"] in kinds)


def text(messages: Iterable[dict]) -> bytes:
    return "".join(json.dumps(m, sort_keys=True, separators=(",", ":")) + "\n" for m in messages).encode()


def digest(messages: Iterable[dict]) -> str:
    return hashlib.sha256(text(messages)).hexdigest()


def store(path: Path, messages: Iterable[dict]) -> None:
    path.write_bytes(gzip.compress(text(messages), mtime=0))


def fetch(path: Path) -> list[dict]:
    return [json.loads(line) for line in gzip.decompress(path.read_bytes()).decode().splitlines()]
