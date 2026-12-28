"""Language 3 with two operations more, for lists: ``O`` (a l) puts a in front of l, ``P`` (l) takes the head off.

See ``lists.c``. Every program of language 3 means the same here. ``lang3`` hands texts with an O or a P over to this
module, so one judge serves both languages.
"""

from __future__ import annotations

import ctypes
import functools
import hashlib
import os
import subprocess
import tempfile
from pathlib import Path

import numpy as np

LETTERS = "ABCKLDEFGHIJNMOP"
ARITY = dict(zip(LETTERS, (0, 0, 0, 0, 0, 2, 2, 2, 2, 2, 3, 3, 5, 2, 2, 1), strict=True))
CODE = {letter: k for k, letter in enumerate(LETTERS)}
PLACES = len(LETTERS) * 5 + 2
I32, I64, P = ctypes.c_int32, ctypes.c_int64, ctypes.c_void_p


@functools.cache
def lib() -> ctypes.CDLL:
    source = Path(__file__).with_name("lists.c")
    parts = [source.with_name(name).read_bytes() for name in ("lists.c", "workshop.c", "lang3.c")]
    made = (
        Path(tempfile.gettempdir())
        / f"aether-lists-{os.getuid()}-{hashlib.sha256(b''.join(parts)).hexdigest()[:16]}.so"
    )
    if not made.exists():
        part = made.with_suffix(f".{os.getpid()}")
        subprocess.run(["cc", "-O3", "-w", "-shared", "-fPIC", "-o", str(part), str(source), "-lm"], check=True)
        part.replace(made)
    found = ctypes.CDLL(str(made))
    found.run4.restype, found.run4.argtypes = I64, [P, I32, I32, I64, P]
    found.lists_run.argtypes = [P, P, P, I32, P, I32, I64, I64, ctypes.c_uint64, P, I32, P]
    return found


def valid(text: str, most: int = 200) -> bool:
    height = 0
    for letter in text:
        if letter not in ARITY or height < ARITY[letter]:
            return False
        height += 1 - ARITY[letter]
    return height == 1 and len(text) <= most


def values(text: str, count: int, per_term: int) -> list[int]:
    out, code = np.empty(count, np.int64), np.array([CODE[c] for c in text], np.int32)
    lib().run4(code.ctypes.data, len(code), count, per_term, out.ctypes.data)
    return out.tolist()
