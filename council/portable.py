"""Versioned, authenticated private state paired with an exact vault commit.

The notes keep their ordinary Git history. Only ciphertext enters the separate
state branch. Credentials, client settings and the encryption key never travel.
"""
from __future__ import annotations

import base64
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
from tempfile import TemporaryDirectory

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from ._process import run_hidden
from .store import BACKUP_REMOTE, MIRRORED, Store, StoreError, now_local

MAGIC = b"COUNCIL-STATE-1\n"
BRANCH = "refs/heads/council-state"
JSON_FILES = ("learning.json", "session-logs.json", "similar.json", "workshop.json", *MIRRORED)
DB = "usage.sqlite3"
OID = re.compile(r"(?:[a-f0-9]{40}|[a-f0-9]{64})")
INVALID = "invalid state archive or recovery key"


def _git(folder, *args, data=None):
    run = run_hidden(["git", "-C", str(folder), *args], input=data, capture_output=True,
                     env={**os.environ, "GIT_TERMINAL_PROMPT": "0"}, timeout=180)
    if run.returncode:
        raise StoreError(f"git {args[0]} failed during state transfer")
    return run.stdout


def _key(file: Path) -> AESGCM:
    if os.name != "nt" and file.stat().st_mode & 0o077:
        raise StoreError("restrict the recovery key to its owner (chmod 600)")
    raw = file.read_bytes()
    if len(raw) != 32:
        raise StoreError("the recovery key must be 32 random bytes")
    return AESGCM(raw)


def _private(file: Path, data: bytes):
    with os.fdopen(os.open(file, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "wb") as f:
        f.write(data)


def _check(name: str, raw: bytes):
    if name == DB:
        return
    obj = json.loads(raw)
    if name == "learning.json":
        if not isinstance(obj, dict) or any(k in obj and not isinstance(obj[k], t)
                                            for k, t in [("skills", dict), ("ledger", list), ("feedback", list)]):
            raise StoreError("invalid learning state")


def _check_db(db):
    if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
        raise StoreError("invalid usage database")
    db.execute("SELECT ts, kind, session, query, chars, top, hits FROM events LIMIT 0")


def _usage(file):
    with TemporaryDirectory() as folder:
        target = Path(folder) / DB
        src = sqlite3.connect(file.as_uri() + "?mode=ro", uri=True)
        try:
            dest = sqlite3.connect(target)
            try:
                src.backup(dest)
                _check_db(dest)
            finally:
                dest.close()
        finally:
            src.close()
        return target.read_bytes()


def seal(store: Store, key: Path) -> tuple[str, bytes]:
    if store.vault in key.resolve().parents:
        raise StoreError("keep the recovery key outside the vault")
    cipher = _key(key)
    files = {}
    with store._locked():
        if store._changes():
            raise StoreError("commit pending changes before taking a snapshot")
        head = store._checked("rev-parse", "HEAD").strip()
        for name in (*JSON_FILES, DB):
            file = store.data / name
            if file.is_symlink():
                raise StoreError("state file may not be a symbolic link")
            if file.is_file():
                raw = _usage(file) if name == DB else file.read_bytes()
                _check(name, raw)
                files[name] = {"sha256": hashlib.sha256(raw).hexdigest(), "data": base64.b64encode(raw).decode()}
    packet = {"schema": 1, "vault": head, "created": now_local().isoformat(), "files": files}
    nonce = os.urandom(12)
    body = gzip.compress(json.dumps(packet).encode(), compresslevel=5)
    return head, MAGIC + nonce + cipher.encrypt(nonce, body, MAGIC)


def snapshot(store, key, output):
    if store.vault in output.resolve().parents:
        raise StoreError("keep state archives outside the vault")
    head, data = seal(store, key)
    _private(output, data)
    return head


def unpack(archive: bytes, key: Path):
    if not archive.startswith(MAGIC) or len(archive) < len(MAGIC) + 28:
        raise StoreError(INVALID)
    msg = archive[len(MAGIC):]
    try:
        packet = json.loads(gzip.decompress(_key(key).decrypt(msg[:12], msg[12:], MAGIC)))
    except InvalidTag:
        raise StoreError(INVALID) from None
    if packet["schema"] != 1 or not OID.fullmatch(packet["vault"]):
        raise StoreError(INVALID)
    files = {}
    for name, item in packet["files"].items():
        if name not in (*JSON_FILES, DB):
            raise StoreError(INVALID)
        raw = base64.b64decode(item["data"], validate=True)
        if hashlib.sha256(raw).hexdigest() != item["sha256"]:
            raise StoreError(INVALID)
        _check(name, raw)
        files[name] = raw
    return packet["vault"], files


def push(store, key):
    """Publish both refs in one fast-forward transaction. A changed key requires an explicit migration."""
    folder = store.vault
    head, encrypted = seal(store, key)
    parent = _git(folder, "ls-remote", BACKUP_REMOTE, BRANCH).split()
    ancestry = []
    if parent:
        _git(folder, "fetch", "--no-tags", BACKUP_REMOTE, BRANCH)
        previous = parent[0].decode()
        _, prior = unpack(_git(folder, "show", previous + ":state.enc"), key)
        _, current = unpack(encrypted, key)
        if (prior.keys() - current.keys()) & {"learning.json", DB, "workshop.json"}:
            raise StoreError("state files are missing since the last backup")
        ancestry = ["-p", previous]
    blob = _git(folder, "hash-object", "-w", "--stdin", data=encrypted).strip()
    tree = _git(folder, "mktree", data=b"100644 blob " + blob + b"\tstate.enc\n").strip().decode()
    revision = _git(folder, "commit-tree", tree, *ancestry, "-m", "Encrypted COUNCIL state").strip().decode()
    _git(folder, "push", "--atomic", BACKUP_REMOTE, f"{head}:refs/heads/main", f"{revision}:{BRANCH}")
    return {"vault": head, "revision": revision, "at": now_local().timestamp()}


def recover(source, key, output, archive=None, revision=None):
    """Build a new, disconnected memory. Never overwrite an existing target or extract arbitrary filenames."""
    if output.exists() or output.is_symlink():
        raise StoreError("choose a new recovery directory")
    if revision and (archive or not OID.fullmatch(revision)):
        raise StoreError("provide an exact state commit, without --archive")
    with TemporaryDirectory(dir=output.parent) as tmp:
        work = Path(tmp)
        vault = work / "vault"
        _git(work, "clone", "--no-checkout", "--no-local", "--", str(source), "vault")
        if archive:
            data = archive.read_bytes()
        else:
            ref = "refs/remotes/origin/council-state"
            if revision:
                _git(vault, "merge-base", "--is-ancestor", revision, ref)
            data = _git(vault, "show", (revision or ref) + ":state.enc")
        head, files = unpack(data, key)
        _git(vault, "checkout", "-q", "-B", "recovered", head)
        _git(vault, "remote", "remove", "origin")
        _git(vault, "config", "user.name", "council")
        _git(vault, "config", "user.email", "council@localhost")
        _git(vault, "fsck", "--full", "--strict")
        for name, raw in files.items():
            _private(work / name, raw)
        if DB in files:
            db = sqlite3.connect((work / DB).resolve().as_uri() + "?mode=ro", uri=True)
            try:
                _check_db(db)
            finally:
                db.close()
        # Reserve the destination exclusively even if another recovery finished in the meantime.
        output.mkdir(mode=0o700)
        for item in list(work.iterdir()):
            item.rename(output / item.name)
    return head


FAILURES = (StoreError, OSError, ValueError, sqlite3.Error, subprocess.TimeoutExpired, KeyError, TypeError, EOFError)
