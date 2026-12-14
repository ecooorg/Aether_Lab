"""All-or-nothing writes to the ledger directory, with recovery after a crash.

``apply_delta`` used to write the skills, the world model, the chain entry and ``head.json`` one after the other, so a crash
between two writes left skills or a world model without the chain entry that justifies them. A transaction now

1. stages every new file under ``<root>/.tx/files/`` (nothing in the live tree changes yet),
2. writes ``<root>/.tx/manifest.json`` (path and sha256 of every file) by an atomic rename: this is the commit point,
3. moves the staged files into place with atomic renames (``head.json`` last), then removes the files the transaction deletes
   (compaction folds entries into a snapshot: the snapshot is in place before any entry file goes) and removes ``.tx``.

``recover`` finishes a transaction whose manifest exists (roll forward; each staged file is moved or already in place with the
recorded hash) and discards one without a manifest (roll back: the live tree was never touched). Both end with ``.tx`` gone.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
from pathlib import Path

TX_DIR = ".tx"
MANIFEST = "manifest.json"
HEAD = "head.json"  # applied last: the chain entry is visible before the head that names it


class TransactionError(ValueError):
    pass


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _safe(root: Path, relative: str) -> Path:
    """Return ``root / relative`` or raise when the path could reach outside the ledger.

    Lexical checks alone miss symbolic links: a link inside the ledger pointing elsewhere would redirect a write out of
    it. The real (resolved) path must therefore stay inside the real root and must not enter the transaction directory.
    """
    path = Path(relative)
    if path.is_absolute() or ".." in path.parts or not path.parts or path.parts[0] == TX_DIR:
        raise TransactionError(f"unsafe path in a ledger transaction: {relative}")
    target = root / path
    real_root = root.resolve()
    real_target = target.resolve()
    if not real_target.is_relative_to(real_root) or real_target.is_relative_to(real_root / TX_DIR):
        raise TransactionError(f"unsafe path in a ledger transaction (resolves outside the ledger): {relative}")
    return target


def _check_tx_dir(root: Path) -> None:
    if (root / TX_DIR).is_symlink():
        raise TransactionError("the ledger transaction directory is a symbolic link")


def _fsync_dir(path: Path) -> None:
    try:
        descriptor = os.open(path, os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(descriptor)
    except OSError:
        pass
    finally:
        os.close(descriptor)


def pending(root: Path) -> bool:
    return (root / TX_DIR).exists()


class Transaction:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.files: dict[str, bytes] = {}
        self.deletes: list[str] = []

    def put(self, relative: str, text: str) -> None:
        _safe(self.root, relative)
        self.files[relative] = text.encode("utf-8")

    def delete(self, relative: str) -> None:
        _safe(self.root, relative)
        if relative not in self.deletes:
            self.deletes.append(relative)

    def commit(self) -> None:
        if not self.files and not self.deletes:
            return
        _check_tx_dir(self.root)
        if pending(self.root):
            raise TransactionError("an unfinished ledger transaction exists; recover it first")
        staging = self.root / TX_DIR / "files"
        try:
            for relative, data in self.files.items():
                target = staging / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                with open(target, "wb") as stream:
                    stream.write(data)
                    stream.flush()
                    os.fsync(stream.fileno())
            order = sorted(self.files, key=lambda item: (item == HEAD, item))
            manifest = {"files": [{"path": item, "sha256": _sha256(self.files[item])} for item in order], "deletes": sorted(self.deletes)}
            (self.root / TX_DIR).mkdir(parents=True, exist_ok=True)
            temporary = self.root / TX_DIR / (MANIFEST + ".part")
            with open(temporary, "w", encoding="utf-8") as stream:
                stream.write(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
                stream.flush()
                os.fsync(stream.fileno())
            _fsync_dir(self.root / TX_DIR)
            os.replace(temporary, self.root / TX_DIR / MANIFEST)  # the commit point
        except BaseException:
            shutil.rmtree(self.root / TX_DIR, ignore_errors=True)  # nothing live was touched: roll back
            raise
        _roll_forward(self.root)


def _roll_forward(root: Path) -> None:
    _check_tx_dir(root)
    manifest = json.loads((root / TX_DIR / MANIFEST).read_text(encoding="utf-8"))
    staging = root / TX_DIR / "files"
    for item in manifest["files"]:
        relative, expected = item["path"], item["sha256"]
        final = _safe(root, relative)
        staged = staging / relative
        if staged.is_file():
            if _sha256(staged.read_bytes()) != expected:
                raise TransactionError(f"staged file {relative} does not match the manifest")
            final.parent.mkdir(parents=True, exist_ok=True)
            os.replace(staged, final)
            _fsync_dir(final.parent)
        elif not final.is_file() or _sha256(final.read_bytes()) != expected:
            raise TransactionError(f"cannot finish the ledger transaction: {relative} is neither staged nor in place")
    for relative in manifest.get("deletes", []):  # after every new file is in place; deleting a missing file is not an error
        _safe(root, relative).unlink(missing_ok=True)
    shutil.rmtree(root / TX_DIR)


def recover(root: Path) -> str:
    """Finish or discard an interrupted transaction. Returns ``none``, ``rolled_back`` or ``rolled_forward``."""
    if not pending(root):
        return "none"
    _check_tx_dir(root)
    if (root / TX_DIR / MANIFEST).is_file():
        _roll_forward(root)
        return "rolled_forward"
    shutil.rmtree(root / TX_DIR)
    return "rolled_back"
