"""Markdown vault: the single source of truth.

Every note is a UTF-8 Markdown file under ``<data>/vault``. Writes are guarded by
a file lock and optimistic concurrency (sha of the version the writer read), and
each change is committed to a git repository inside the vault for history.
"""

from __future__ import annotations

import contextlib
import datetime as dt
import hashlib
import json
import logging
import os
import re
import subprocess
import sqlite3
import threading
import time
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from ._process import run_hidden
from .index import Index, note_paths
from .shelf import EMPTY as EMPTY_SHELF, SHELF

try:
    import fcntl
except ImportError:  # Windows
    fcntl = None
    import msvcrt

log = logging.getLogger("council.store")

CORE = "core.md"
RULES = "rules.md"
THREADS = "threads.md"
SESSIONS = "sessions.md"
LOG_DIR = "log"
SESSION_ARCHIVE = "sessions"
BACKUP_REMOTE = "backup"  # git remote of the vault that `backup()` pushes to
DATE_GIT_TIMEOUT = 3  # seconds: a date is not worth stalling a message over
DATE_BUILD_TIMEOUT = 30  # seconds for the one full pass over the history, off the message path
DATE_RETRY = 60  # seconds before a failed build is tried again
BACKUP_GRACE = 2 * 86400  # a backup that has not succeeded for this long is reported at session start
# Files of the data folder that are worth keeping but are not notes. The backup pushes only the vault, so a
# copy of each is kept in this folder of the vault. Its name starts with a dot: nothing in it is listed,
# indexed or served as a note.
MIRROR_DIR = ".council"
MIRRORED = ("questions.json", "flags.json")
KEEP_CARDS = 10  # sessions.md holds this many cards; older ones move to sessions/<YYYY-MM>.md

SEED = {
    CORE: "# Core\n\nWho the user is, how we work together, lasting preferences.\n",
    RULES: "# Rules\n\nUser corrections that apply to every task, one dated line each.\n"
    "Project-specific rules live in `projects/<name>/rules.md`.\n",
    THREADS: "# Threads\n\n## Active\n\n## Closed\n",
    SESSIONS: "# Sessions\n\nNewest card first. Each agent session owns exactly one card.\n",
    SHELF: EMPTY_SHELF,
}


class StoreError(Exception):
    """A request the store refuses; the message is safe to show to the agent."""


class Conflict(StoreError):
    """The note changed since the caller read it."""


@dataclass
class Note:
    path: str
    text: str
    sha: str


def sha_of(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def _plain_name(part: str) -> bool:
    """Whether a path part names the same file on every system (Windows drops a final dot or space)."""
    return ":" not in part and not part.endswith((" ", "."))


def now_local() -> dt.datetime:
    return dt.datetime.now().astimezone()


class Store:
    def __init__(self, data_dir: str | os.PathLike, readonly: bool = False, frozen: bool = False):
        """``readonly`` opens the notes as they are on disk: nothing is seeded and nothing is committed (the
        search index, a cache outside the vault, is still brought in line with the files).

        ``frozen`` writes nothing at all: no folder is created, no git command runs, nothing is seeded and
        the search index is opened read-only and not synced. The data must already exist. Its write methods
        are not guarded; whoever freezes a store does not call them."""
        self.write_guard = None
        self.before_write = self.after_write = None
        self._frozen = frozen
        self.readonly = readonly or frozen
        self._dates: dict[str, str] = {}  # note path -> local day of its last commit, as of _dates_head
        self._dates_head, self._dates_ok, self._dates_building, self._dates_retry_at = "", False, False, 0.0
        self._dates_lock = threading.Lock()  # guards the four fields above; never held while git runs
        self._dates_idle = threading.Event()  # set while no worker is running
        self._dates_idle.set()
        self._dates_error_logged = False
        self.data = Path(data_dir).expanduser().resolve()
        self.vault = self.data / "vault"
        if frozen:
            if not self.vault.is_dir():
                raise StoreError(f"no memory at {self.data}")
            self._lock_path = self.data / ".write.lock"
            try:
                self.index = Index(self.data / "index.sqlite3", readonly=True)
            except FileNotFoundError:
                raise StoreError(f"no search index at {self.data}") from None
            return
        self.vault.mkdir(parents=True, exist_ok=True)
        self._lock_path = self.data / ".write.lock"
        self.index = Index(self.data / "index.sqlite3")
        if readonly:
            with self._locked():
                self.index.sync(self.vault)
            return
        with self._locked():
            self._ensure_git()
            for name, text in SEED.items():
                if not (self.vault / name).exists():
                    (self.vault / name).write_text(text, encoding="utf-8")
            self.index.sync(self.vault)
            self._recover("seed")

    # ---------- paths ----------
    def resolve(self, path: str) -> tuple[str, Path]:
        raw = (path or "").strip().replace("\\", "/").lstrip("/")
        p = PurePosixPath(raw)
        if not raw or any(part in ("", ".", "..") or part.startswith(".") for part in p.parts):
            raise StoreError(f"invalid note path: {path!r}")
        if p.suffix != ".md":
            raise StoreError("only .md notes are allowed")
        full = (self.vault / p).resolve()
        if self.vault not in full.parents:
            raise StoreError(f"path escapes the vault: {path!r}")
        if full != self.vault / p or not all(_plain_name(part) for part in p.parts):
            raise StoreError("use the original note path without aliases")
        return str(p), full

    # ---------- locking / git ----------
    @contextlib.contextmanager
    def _locked(self, name=".write.lock"):
        with open(self.data / name, "a+") as fh:
            if fcntl:
                fcntl.flock(fh, fcntl.LOCK_EX)
            else:
                fh.seek(0)
                while True:
                    try:
                        msvcrt.locking(fh.fileno(), msvcrt.LK_LOCK, 1)  # waits ten seconds, then raises
                        break
                    except OSError:
                        continue
            try:
                yield
            finally:
                if fcntl:
                    fcntl.flock(fh, fcntl.LOCK_UN)
                else:
                    fh.seek(0)
                    msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)

    def _git(self, *args: str, timeout: int = 30) -> subprocess.CompletedProcess:
        # git writes UTF-8; without an explicit encoding Windows decodes it with the system code page
        try:
            return run_hidden(["git", "-C", str(self.vault), *args], capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=timeout,
                              env={**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_LITERAL_PATHSPECS": "1",
                                   "GIT_OPTIONAL_LOCKS": "0", "GIT_CEILING_DIRECTORIES": str(self.data)})
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise StoreError(f"git {args[0]} unavailable or timed out") from exc

    def _checked(self, *args: str) -> str:
        result = self._git(*args)
        if result.returncode:
            raise StoreError(f"git {args[0]} failed (exit {result.returncode})")
        return result.stdout

    def _ensure_git(self) -> None:
        if not (self.vault / ".git").exists():
            self._checked("init", "-q")
            self._checked("config", "user.name", "council")
            self._checked("config", "user.email", "council@localhost")

    def _commit(self, message: str, *paths: str) -> None:
        if not paths:
            return
        # Both the diff and the commit must exclude unrelated staged changes.
        # A staged deletion has already left the index. Adding it twice fails.
        stage = list(paths)
        if any(not (self.vault / path).exists() for path in paths):
            deleted = set(self._checked("diff", "--cached", "--diff-filter=D", "--name-only", "-z",
                                        "--no-renames", "--", *paths).split("\0"))
            stage = [path for path in paths if path not in deleted or (self.vault / path).exists()]
        if stage:
            self._checked("add", "-A", "--", *stage)
        code = self._git("diff", "--cached", "--quiet", "--", *paths).returncode
        if code == 1:
            self._checked("commit", "-q", "--only", "-m", message, "--", *paths)
        elif code:
            raise StoreError(f"git diff failed (exit {code})")

    def _changes(self) -> list[str]:
        status = self._checked("status", "--porcelain=v1", "-z", "--no-renames", "-uall")
        return [item[3:] for item in status.split("\0") if item and item.endswith(".md")
                and not any(part.startswith(".") for part in PurePosixPath(item[3:]).parts)
                and not (self.vault / item[3:]).is_symlink()]

    def _recover(self, message="sync notes") -> None:
        # Reconcile manual edits and interrupted writes without replaying the original operation.
        paths = self._changes()
        while paths:
            batch, size = [], 0
            while paths and size < 12000:
                path = paths.pop()
                size += len(path.encode("utf-8")) + 4
                batch.append(path)
            self._commit(message, *batch)

    def _finish(self, message, rel, content=None, removed=None):
        failed = []
        try:
            if removed:
                self.index.remove_file(removed)
            if content is not None:
                self.index.update_file(rel, content)
        except (OSError, sqlite3.Error):
            self.index.invalidate()
            failed.append("index")
        try:
            paths = [removed] if removed else []
            if content is not None:
                paths.append(rel)
            self._commit(message, *paths)
        except StoreError as exc:
            failed.append(f"history ({exc})")
        self._report(failed)

    @staticmethod
    def _report(failed: list[str]) -> None:
        if failed:
            raise StoreError("Disk change saved. Do not repeat the write. Pending: " + ", ".join(failed)
                             + ". Run council repair.")

    def repair(self):
        with self._locked():
            changed = self.index.sync(self.vault)
            self._recover()
            return changed

    def diagnostics(self):
        """For the authenticated endpoint and CLI only. No paths, commands or note text."""
        report = {"ok": False, "history": "unavailable", "index": "unavailable",
                  "last_backup": (self._backup_status() or {}).get("last_ok")}
        try:
            report["last_commit"] = int(self._checked("log", "-1", "--format=%ct").strip())
            report["history"] = "pending" if self._changes() else "ok"
        except (StoreError, ValueError):
            pass
        try:
            report["index_lag"] = self.index.lag(self.vault)
            report["index"] = "pending" if report["index_lag"] else "ok"
        except (OSError, sqlite3.Error):
            pass
        status = self._backup_status() or {}
        report["backup"] = ("failed" if status.get("error") or self.backup_problem() else
                            "ok" if status.get("last_ok") else "unknown")
        report["state_backup"] = state_backup_status(status)
        report["ok"] = report["history"] == report["index"] == "ok" and report["backup"] != "failed" \
            and report["state_backup"] not in ("failed", "stale")
        return report

    # ---------- reads ----------
    def exists(self, path: str) -> bool:
        return self.resolve(path)[1].is_file()

    def read(self, path: str) -> Note:
        rel, full = self.resolve(path)
        if not full.is_file():
            raise StoreError(f"note not found: {rel}")
        text = full.read_text(encoding="utf-8")
        return Note(rel, text, sha_of(text))

    def _head(self) -> str:
        """The commit HEAD points at, read from the .git files (no process); "" when it cannot be told."""
        git = self.vault / ".git"
        try:
            head = (git / "HEAD").read_text(encoding="utf-8").strip()
            if not head.startswith("ref:"):
                return head
            ref = head[4:].strip()
            try:
                return (git / ref).read_text(encoding="utf-8").strip()
            except OSError:
                for line in (git / "packed-refs").read_text(encoding="utf-8").splitlines():
                    if line.endswith(" " + ref):
                        return line.split(" ", 1)[0]
        except (OSError, UnicodeDecodeError):
            pass
        return ""

    # ---------- dates: last commit day per note ----------
    def _log_days(self, rev: str, timeout: int) -> dict[str, str] | None:
        """{path: local day of its newest commit} over ``rev`` (a commit, or ``old..new``); None when git fails.

        One ``git log --name-only`` pass: commits come newest first, so the first line seen for a path wins."""
        try:
            result = self._git("-c", "core.quotepath=false", "log", "--format=%ct", "--name-only", "--no-renames",
                               rev, timeout=timeout)
        except StoreError:
            return None
        if result.returncode:
            return None
        days: dict[str, str] = {}
        converted: dict[str, str] = {}
        day = ""
        for line in result.stdout.splitlines():
            if not line:
                continue
            if line.isdigit():  # a note path ends in .md, so a bare number is a commit time
                if line not in converted:
                    try:
                        converted[line] = dt.datetime.fromtimestamp(int(line)).astimezone().strftime("%Y-%m-%d")
                    except (ValueError, OverflowError, OSError):
                        converted[line] = ""
                day = converted[line]
            elif day and not line.startswith('"') and line not in days:
                days[line] = day
        return days

    def _start_dates(self, force: bool = False) -> None:
        """Make sure the worker thread is running (it builds the map, then keeps it at HEAD), unless one is
        running or a recent failure is still being waited out (``force`` ignores that wait)."""
        with self._dates_lock:
            if self._dates_building or (not force and time.monotonic() < self._dates_retry_at):
                return
            self._dates_building = True
            self._dates_idle.clear()
        try:
            threading.Thread(target=self._dates_worker, name="council-dates", daemon=True).start()
        except Exception:  # no thread could be started: stay empty, try again later
            self._dates_stopped(failed=True)
            self._log_dates_problem("could not start the thread")

    def _dates_stopped(self, failed: bool) -> None:
        with self._dates_lock:
            self._dates_building = False
            if failed:
                self._dates_retry_at = time.monotonic() + DATE_RETRY
        self._dates_idle.set()

    @staticmethod
    def _log_dates_problem(what: str) -> None:
        log.warning("note dates: %s; dates stay as they are and it will retry", what)

    def _dates_worker(self) -> None:
        """Build the map, or bring it to HEAD, until it is current; always clears its running flag."""
        failed = False
        try:
            for _ in range(4):  # a rewrite during a catch-up turns into a build; never loop for ever
                head = self._head()
                with self._dates_lock:
                    ok, known = self._dates_ok, self._dates_head
                if not head or (ok and known == head):
                    return
                if not ok:
                    failed = not self._build_dates(head)
                else:
                    failed = not self._catch_up(head)
                if failed:
                    return
        except Exception:
            failed = True
            log.warning("note dates: worker failed; dates stay as they are and it will retry", exc_info=True)
        finally:
            self._dates_stopped(failed)

    def _build_dates(self, head: str) -> bool:
        days = self._log_days(head, DATE_BUILD_TIMEOUT)
        if days is None:
            self._log_dates_problem("could not read the git history")
            return False
        with self._dates_lock:
            self._dates, self._dates_head, self._dates_ok = days, head, True
        return True

    def _is_ancestor(self, old: str, new: str) -> bool | None:
        """True/False for the git answer; None when git could not be asked (a timeout: transient)."""
        try:
            code = self._git("merge-base", "--is-ancestor", old, new, timeout=DATE_GIT_TIMEOUT).returncode
        except StoreError:
            return None
        return True if code == 0 else False if code in (1, 128) else None  # 128: a commit that is gone

    def _catch_up(self, head: str) -> bool:
        """Bring the map to ``head`` with the commits since the head it reflects. A head that is no longer HEAD is
        skipped. A real rewrite drops the map (the worker then rebuilds); a git failure keeps it as it is.
        False when it should be retried later."""
        with self._dates_lock:
            known, ok = self._dates_head, self._dates_ok
        if not ok or known == head:
            return True
        ancestor = self._is_ancestor(known, head)
        if ancestor is None:
            self._log_dates_problem("git did not answer")
            return False
        if not ancestor:
            if self._head() != head:  # asked with a head that is no longer HEAD: whoever moved it brings the map
                return True
            with self._dates_lock:
                if self._dates_head == known:  # a rewrite: start over
                    self._dates_ok = False
            return True
        fresh = self._log_days(f"{known}..{head}", DATE_GIT_TIMEOUT)
        if fresh is None:
            self._log_dates_problem("git did not answer")
            return False
        with self._dates_lock:
            if self._dates_head == known:
                self._dates.update(fresh)
                self._dates_head = head
        return True

    def wait_dates(self, timeout: float = 10.0) -> bool:
        """Start the map if needed and wait until it is ready and at HEAD (tests, and one-shot commands that
        print dates). The server never calls it."""
        if self._frozen:
            return False
        end, first = time.monotonic() + timeout, True
        while time.monotonic() < end:
            head = self._head()
            if not head:
                return False
            with self._dates_lock:
                ok, known = self._dates_ok, self._dates_head
            if ok and known == head:
                return True
            self._start_dates(force=first)
            first = False
            self._dates_idle.wait(0.05)
        return False

    def updated(self, path: str) -> str:
        """Local date (YYYY-MM-DD) of the last git commit that touched the note; "" when the note is missing, has
        no commit, or the dates are not ready. Never raises, and never runs git in the calling thread.

        Never the file's mtime (a restore, a clone or an rsync moves it). A map of every note's day is built once
        by a background thread and kept current by it; a call only reads the map. Until it is ready the answer is
        "" (the first message of a process, or after a rewrite); one HEAD behind it serves the map as it is.
        """
        if self._frozen:
            return ""
        try:
            rel, full = self.resolve(path)
            if not full.is_file():
                return ""
            head = self._head()
            if not head:
                return ""
            with self._dates_lock:
                ok, known = self._dates_ok, self._dates_head
            if not ok or known != head:
                self._start_dates()
            with self._dates_lock:
                return self._dates.get(rel, "") if self._dates_ok else ""
        except (StoreError, OSError, ValueError):
            return ""
        except Exception:
            if not self._dates_error_logged:
                self._dates_error_logged = True
                log.warning("note dates: left out after an error", exc_info=True)
            return ""

    def list(self, prefix: str = "") -> list[str]:
        prefix = prefix.strip().lstrip("/")
        return sorted(rel for rel in note_paths(self.vault) if rel.startswith(prefix))

    def skill_paths(self):
        """The notes directly in a skills folder, general ones first. A linked folder or file, a hidden one and a
        name ``resolve`` refuses are left out, so what is listed here can be opened with ``read_listed``."""
        def entries(folder, folders):
            try:
                with os.scandir(self.vault / folder) as listing:
                    return sorted(e.name for e in listing if not e.name.startswith(".") and _plain_name(e.name)
                                  and (e.is_dir(follow_symlinks=False) if folders else
                                       e.name.endswith(".md") and e.is_file(follow_symlinks=False)))
            except (FileNotFoundError, NotADirectoryError):
                return []

        shelves = ["skills"] if "skills" in entries("", True) else []
        if "projects" in entries("", True):
            shelves += [f"projects/{p}/skills" for p in entries("projects", True)
                        if "skills" in entries(f"projects/{p}", True)]
        for shelf in shelves:
            for name in entries(shelf, False):
                yield f"{shelf}/{name}"

    def read_listed(self, rel: str) -> str:
        """The text of a note this store has just listed. ``read`` works out the real path of whatever it is
        given; for a hundred skills with every message that took longer than reading them."""
        return (self.vault / rel).read_text(encoding="utf-8")

    # ---------- writes ----------
    def write(self, path: str, content: str, expected_sha: str = "", reason: str = "", *, validate=None) -> Note:
        """Create a note, or replace it when ``expected_sha`` matches the current version."""
        rel, full = self.resolve(path)
        with self._locked():
            if self.write_guard:
                self.write_guard(rel)
            if full.exists():
                current = sha_of(full.read_text(encoding="utf-8"))
                if not expected_sha:
                    raise Conflict(f"{rel} exists; read it and pass its sha to replace it (sha={current})")
                if expected_sha != current:
                    raise Conflict(f"{rel} changed since you read it (now sha={current}); read it again")
            elif expected_sha:
                raise Conflict(f"{rel} does not exist; omit expected_sha to create it")
            if validate:
                validate(rel, content)
            self._save(rel, full, content, reason or f"write {rel}")
        return Note(rel, content, sha_of(content))

    def edit(self, path: str, edits: list[dict], expected_sha: str = "", reason: str = "", *, validate=None) -> Note:
        """Apply exact-match replacements. Each ``old`` must occur exactly once."""
        rel, full = self.resolve(path)
        if not edits:
            raise StoreError("no edits given")
        with self._locked():
            if self.write_guard and self.write_guard(rel) and not expected_sha:
                raise Conflict("project edits require expected_sha from council_read")
            if not full.is_file():
                raise StoreError(f"note not found: {rel}")
            text = full.read_text(encoding="utf-8")
            if expected_sha and expected_sha != sha_of(text):
                raise Conflict(f"{rel} changed since you read it (now sha={sha_of(text)}); read it again")
            for i, e in enumerate(edits, 1):
                old, new = e.get("old", ""), e.get("new", "")
                if not old:
                    raise StoreError(f"edit {i}: 'old' is empty")
                n = text.count(old)
                if n != 1:
                    raise StoreError(f"edit {i}: 'old' occurs {n} times in {rel}; it must occur exactly once")
                text = text.replace(old, new, 1)
            if validate:
                validate(rel, text)
            self._save(rel, full, text, reason or f"edit {rel}")
        return Note(rel, text, sha_of(text))

    def remove(self, path: str, reason: str = "") -> None:
        """Delete a note; git keeps its history."""
        rel, full = self.resolve(path)
        with self._locked():
            if not full.is_file():
                raise StoreError(f"note not found: {rel}")
            if self.write_guard:
                self.write_guard(rel)
            full.unlink()
            self._finish(reason or f"remove {rel}", rel, removed=rel)

    def move(self, src: str, dst: str, reason: str = "") -> Note:
        """Rename a note without changing its text; refuses to overwrite an existing note."""
        src_rel, src_full = self.resolve(src)
        dst_rel, dst_full = self.resolve(dst)
        with self._locked():
            if not src_full.is_file():
                raise StoreError(f"note not found: {src_rel}")
            if dst_full.exists():
                raise Conflict(f"{dst_rel} already exists; pick another destination")
            text = src_full.read_text(encoding="utf-8")
            if self.write_guard:
                self.write_guard(src_rel)
                self.write_guard(dst_rel)
            dst_full.parent.mkdir(parents=True, exist_ok=True)
            os.replace(src_full, dst_full)
            self._finish(reason or f"move {src_rel} to {dst_rel}", dst_rel, text, src_rel)
        return Note(dst_rel, text, sha_of(text))

    def _write_many(self, files: dict[str, str], reason: str) -> list[str]:
        """Write several notes as one change: each note whose text differs is replaced, one commit covers
        them all. Returns the paths that changed; nothing changed writes nothing.
        For callers that already hold the lock, so that reading, deciding and writing are one step."""
        resolved = [(*self.resolve(path), content) for path, content in files.items()]
        if self.write_guard:
            for rel, _, _ in resolved:
                self.write_guard(rel)
        changed = []
        for rel, full, content in resolved:
            if full.is_file() and full.read_text(encoding="utf-8") == content:
                continue
            full.parent.mkdir(parents=True, exist_ok=True)
            tmp = full.with_name(f".{full.name}.tmp")
            tmp.write_text(content, encoding="utf-8")
            os.replace(tmp, full)
            changed.append((rel, content))
        failed = []
        try:
            for rel, content in changed:
                self.index.update_file(rel, content)
        except (OSError, sqlite3.Error):
            self.index.invalidate()
            failed.append("index")
        try:
            self._commit(reason, *(rel for rel, _ in changed))
        except StoreError as exc:
            failed.append(f"history ({exc})")
        self._report(failed)
        return [rel for rel, _ in changed]

    def _save(self, rel: str, full: Path, content: str, message: str) -> None:
        job = self.write_guard(rel) if self.write_guard else None
        full.parent.mkdir(parents=True, exist_ok=True)
        tmp = full.with_name(f".{full.name}.tmp")
        with tmp.open("w", encoding="utf-8") as stream:
            stream.write(content)
            if job and self.before_write:
                stream.flush()
                os.fsync(stream.fileno())
        if job and self.before_write:
            self.before_write(job, rel, sha_of(content), tmp)
        os.replace(tmp, full)
        self._finish(message, rel, content)
        if self.after_write:
            self.after_write(rel, sha_of(content))

    # ---------- structured writes ----------
    def upsert_session(self, session_id: str, label: str, body: str) -> Note:
        """Write this session's card at the top of sessions.md, replacing only its own card."""
        sid = re.sub(r"[^A-Za-z0-9_-]", "", session_id or "")[:8]
        if not sid:
            raise StoreError("session_id is required")
        label = " ".join((label or "session").split())[:80]
        rel, full = self.resolve(SESSIONS)
        with self._locked():
            text = full.read_text(encoding="utf-8") if full.exists() else SEED[SESSIONS]
            pattern = re.compile(rf"^## [^\n]* · {re.escape(sid)}\n.*?(?=^## |\Z)", re.M | re.S)
            m = pattern.search(text)
            stamp = (m.group(0).split(" · ")[0][3:] if m else now_local().strftime("%Y-%m-%d %H:%M"))
            card = f"## {stamp} · {label} · {sid}\n\n{body.strip()}\n\n"
            if m:
                text = text[: m.start()] + card + text[m.end():]
            else:
                first = re.search(r"^## ", text, re.M)
                if first:
                    text = text[: first.start()] + card + text[first.start():]
                else:
                    text = text.rstrip("\n") + "\n\n" + card
            text = self._archive_old_cards(text)
            self._save(rel, full, text, f"session {sid}: {label}")
        return Note(rel, text, sha_of(text))

    def _archive_old_cards(self, text: str) -> str:
        """Keep the newest KEEP_CARDS cards; append the rest to the archive of the month they were opened."""
        starts = [m.start() for m in re.finditer(r"^## ", text, re.M)]
        if len(starts) <= KEEP_CARDS:
            return text
        cut = starts[KEEP_CARDS]
        for a, b in zip(starts[KEEP_CARDS:], starts[KEEP_CARDS + 1:] + [len(text)]):
            card = text[a:b].strip()
            m = re.match(r"## (\d{4}-\d{2})-", card)
            month = m.group(1) if m else f"{now_local():%Y-%m}"
            rel, full = self.resolve(f"{SESSION_ARCHIVE}/{month}.md")
            old = full.read_text(encoding="utf-8") if full.exists() else f"# Sessions {month}\n"
            self._save(rel, full, old.rstrip("\n") + "\n\n" + card + "\n", f"archive session card to {rel}")
        return text[:cut].rstrip("\n") + "\n"

    def append_log(self, summary: str, refs: list[str], session_id: str = "", agent: str = "") -> str:
        """Record what a session did, with links to the notes it changed."""
        summary = (summary or "").strip()
        if not summary:
            raise StoreError("summary is required")
        clean_refs = []
        for r in refs or []:
            rel, full = self.resolve(r)
            if not full.is_file():
                raise StoreError(f"ref does not exist: {rel}")
            clean_refs.append(rel)
        t = now_local()
        rel, full = self.resolve(f"{LOG_DIR}/{t:%Y-%m}.md")
        with self._locked():
            text = full.read_text(encoding="utf-8") if full.exists() else f"# Log {t:%Y-%m}\n\n"
            who = " · ".join(x for x in (agent, (session_id or "")[:8]) if x)
            entry = f"## {t:%Y-%m-%d %H:%M}{' · ' + who if who else ''}\n\n{summary}\n"
            if clean_refs:
                entry += "\nRefs: " + ", ".join(f"[[{r}]]" for r in clean_refs) + "\n"
            self._save(rel, full, text.rstrip("\n") + "\n\n" + entry, f"log {session_id[:8]}".strip())
            if session_id:
                marks = self.session_logs()
                marks[session_id[:8]] = t.timestamp()
                tmp = self.data / ".session-logs.json.tmp"
                tmp.write_text(json.dumps(marks))
                os.replace(tmp, self.data / "session-logs.json")
        return rel

    def open_thread(self, entry: str, reason: str) -> None:
        """Put ``entry`` (a `### ` block) at the top of the active threads."""
        note = self.read(THREADS)
        marker = "## Active\n"
        text = note.text
        text = text.replace(marker, marker + "\n" + entry, 1) if marker in text else text.rstrip("\n") + "\n\n" + entry
        self.write(THREADS, text, expected_sha=note.sha, reason=reason)

    # ---------- off-site backup ----------
    def backup(self, state_key: Path | None = None, state_daily: bool = False) -> dict:
        """Push the vault history to the ``backup`` git remote and remember how it went."""
        previous = self._backup_status() or {}
        if state_daily and state_key and state_backup_status(previous) == "ok":
            last = (previous.get("state") or {}).get("at")
            if isinstance(last, (int, float)) and 0 <= time.time() - last < 86400:
                state_key = None  # keep pushing the vault on its normal, more frequent schedule
        try:
            if BACKUP_REMOTE not in self._checked("remote").split():
                return {"ok": False, "error": f"no `{BACKUP_REMOTE}` git remote in the vault"}
            self._mirror()
            if state_key is not None:
                from . import portable
                try:
                    state = portable.push(self, state_key)
                except portable.FAILURES as exc:
                    raise StoreError(f"state backup failed ({type(exc).__name__})") from exc
                error = ""
            else:
                r = run_hidden(["git", "-C", str(self.vault), "push", "-q", BACKUP_REMOTE, "HEAD:refs/heads/main"],
                                   capture_output=True, text=True, encoding="utf-8", errors="replace",
                                   timeout=120, env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
                error = "" if r.returncode == 0 else (r.stderr.strip().splitlines() or ["push failed"])[-1][:200]
        except subprocess.TimeoutExpired:
            error = "push timed out"
        except (StoreError, OSError) as exc:
            error = str(exc) if isinstance(exc, StoreError) else "backup incomplete: file or git error"
        status = self._backup_status() or {"first_run": time.time(), "last_ok": None}
        if state_key is not None:
            status["state_error"] = error
            if not error:
                status["state"] = state
        status["error"] = error
        if not error:
            status["last_ok"] = time.time()
        tmp = self.data / ".backup.json.tmp"
        tmp.write_text(json.dumps(status))
        os.replace(tmp, self.data / "backup.json")
        return {"ok": not error, "error": error}

    def _mirror(self) -> None:
        """Bring the vault's copy of each mirrored data file in line with the file and commit that copy alone."""
        with self._locked():
            self._recover()
            for name in MIRRORED:
                src, rel = self.data / name, f"{MIRROR_DIR}/{name}"
                dst = self.vault / rel
                if not src.is_file():
                    continue
                data = src.read_bytes()
                if not dst.is_file() or dst.read_bytes() != data:
                    dst.parent.mkdir(exist_ok=True)
                    tmp = dst.with_suffix(".tmp")
                    tmp.write_bytes(data)
                    os.replace(tmp, dst)
                # A previous attempt may have copied the bytes but failed to commit them.
                self._commit(f"backup copy of {name}", rel)

    def _backup_status(self) -> dict | None:
        try:
            status = json.loads((self.data / "backup.json").read_text())
            if not isinstance(status, dict):
                return None
            for key in ("first_run", "last_ok"):
                stamp = status.get(key)
                if stamp is not None and (type(stamp) not in (int, float) or not 0 <= stamp < 253402214400):
                    return {"error": "invalid backup timestamp"}
            return status
        except (OSError, ValueError):
            return None

    def backup_problem(self) -> str | None:
        """A sentence for the agent when a configured backup has not succeeded for BACKUP_GRACE; else None."""
        status = self._backup_status()
        if not status:
            return None
        since = status.get("last_ok") or status.get("first_run") or 0
        if time.time() - since <= BACKUP_GRACE:
            return None
        when = dt.datetime.fromtimestamp(status["last_ok"]).strftime("%Y-%m-%d") if status.get("last_ok") else "never"
        return (f"The off-site backup of the memory last succeeded: {when} "
                f"({status.get('error') or 'no backup run since'}).")

    def session_logs(self) -> dict[str, float]:
        """Exact time of each session's latest council_log, keyed by the first 8 chars of its id."""
        f = self.data / "session-logs.json"
        try:
            return json.loads(f.read_text())
        except (OSError, ValueError):
            return self._backfill_session_logs()

    def _backfill_session_logs(self) -> dict[str, float]:
        """Rebuild marks from log headers (minute precision, so count to the end of that minute)."""
        marks: dict[str, float] = {}
        tz = now_local().tzinfo
        for f in sorted((self.vault / LOG_DIR).glob("*.md")):
            for m in re.finditer(r"^## (\d{4}-\d{2}-\d{2} \d{2}:\d{2})(?: · [^\n]*)? · ([A-Za-z0-9_-]{1,8})\s*$",
                                 f.read_text(encoding="utf-8"), re.M):
                t = dt.datetime.strptime(m.group(1), "%Y-%m-%d %H:%M").replace(tzinfo=tz).timestamp() + 59
                marks[m.group(2)] = max(marks.get(m.group(2), 0.0), t)
        return marks

def state_backup_status(status: dict) -> str:
    if status.get("state_error"):
        return "failed"
    record = status.get("state")
    if not isinstance(record, dict) or not isinstance(at := record.get("at"), (int, float)):
        return "unknown"
    return "ok" if 0 <= time.time() - at <= BACKUP_GRACE else "stale"
