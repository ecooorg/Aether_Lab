"""Standard-library Gemini client for the lab proposer: ten keys, two allowed models, bounded requests.

Keys: GEMINI_API_KEY and GEMINI_API_KEY_1 … GEMINI_API_KEY_9 (duplicates dropped). Models: gemini-3.5-flash-lite, then
gemini-3.1-flash-lite (separate quota). The starting key rotates with ``offset`` so that consecutive calls spread over
all keys instead of always hitting the first one (the old lab saw HTTP 429 on 42% of its entries).
429 moves to the next key; 5xx and network errors retry the same key with backoff; 400/401/403/404 stop at once.
Errors are sanitized: no key material and no prompt text are ever reported.
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from typing import Any

KEY_NAMES = ("GEMINI_API_KEY",) + tuple(f"GEMINI_API_KEY_{i}" for i in range(1, 10))
MODELS = ("gemini-3.5-flash-lite", "gemini-3.1-flash-lite")
MAX_REQUESTS_PER_CALL = 14
BACKOFF = (2.0, 6.0)
STOP = {400, 401, 403, 404}
Transport = Callable[[str, bytes, str], dict[str, Any]]


class GeminiError(RuntimeError):
    def __init__(self, message: str, kind: str) -> None:
        super().__init__(message)
        self.kind = kind  # stop | quota | server | network | response


def keys() -> list[str]:
    found: list[str] = []
    for name in KEY_NAMES:
        value = os.environ.get(name, "").strip()
        if value and value not in found:
            found.append(value)
    return found


def _http(url: str, body: bytes, key: str) -> dict[str, Any]:
    request = urllib.request.Request(
        url, data=body, method="POST", headers={"Content-Type": "application/json", "x-goog-api-key": key}
    )
    with urllib.request.urlopen(request, timeout=90) as response:  # noqa: S310 - fixed https host
        return json.loads(response.read().decode("utf-8"))


def text_of(payload: dict[str, Any]) -> str:
    text = payload["candidates"][0]["content"]["parts"][0]["text"].strip()
    if text.startswith("```"):
        lines = text.splitlines()[1:]
        if lines and lines[-1].strip().startswith("```"):
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    return text + "\n"


class Client:
    def __init__(
        self,
        key_list: list[str] | None = None,
        transport: Transport = _http,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.keys = key_list if key_list is not None else keys()
        self.transport = transport
        self.sleep = sleep
        self.usage: dict[str, Any] = {
            "requests": 0,
            "ok": 0,
            "http_429": 0,
            "other_errors": 0,
            "fallback_model": 0,
            "tokens": 0,
            "keys_configured": len(self.keys),
        }

    def complete(self, prompt: str, offset: int = 0) -> str:
        if not self.keys:
            raise GeminiError("no Gemini key configured", "stop")
        body = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
        start = offset % len(self.keys)
        order = self.keys[start:] + self.keys[:start]
        sent = 0
        for index, model in enumerate(MODELS):
            if index:
                self.usage["fallback_model"] += 1
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
            for key in order:
                for attempt in range(len(BACKOFF) + 1):
                    if sent >= MAX_REQUESTS_PER_CALL:
                        raise GeminiError("request cap per call reached", "quota")
                    sent += 1
                    self.usage["requests"] += 1
                    try:
                        payload = self.transport(url, body, key)
                        text = text_of(payload)
                    except urllib.error.HTTPError as error:
                        if error.code == 429:
                            self.usage["http_429"] += 1
                            break  # next key
                        self.usage["other_errors"] += 1
                        if error.code in STOP:
                            raise GeminiError(f"HTTP {error.code}", "stop") from None
                    except (urllib.error.URLError, TimeoutError, OSError):
                        self.usage["other_errors"] += 1
                    except (ValueError, KeyError, IndexError, TypeError):
                        self.usage["other_errors"] += 1
                        raise GeminiError("unusable response", "response") from None
                    else:
                        self.usage["ok"] += 1
                        meta = payload.get("usageMetadata") or {}
                        self.usage["tokens"] += int(meta.get("totalTokenCount", 0) or 0)
                        return text
                    if attempt < len(BACKOFF):
                        self.sleep(BACKOFF[attempt])
        raise GeminiError("every key is rate limited on both models", "quota")
