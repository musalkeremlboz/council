"""Session history: read an assistant's session files on this computer and turn each into a short record.

Standalone, standard library only, Python 3.9+: it is copied next to ``hook.py`` and must work on a computer that
has only the hook (no ``council`` package, the memory far away). So it imports nothing from the package.

A record holds the session's facts and, of the conversation, only the owner's own first request, masked and cut
to one line. The whole conversation never leaves the computer: ``render`` prints it here, nothing uploads it.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import platform
import re
import sys
import tempfile
import time
from pathlib import Path
from typing import Callable, NamedTuple

ASSISTANT = "claude-code"
FIRST_REQUEST_MAX = 200
TITLE_MAX = 120
TITLE_FROM_REQUEST = 60
FINAL_AFTER = 1800  # seconds a session file stays unchanged before the session counts as over
HIDDEN = "[hidden]"
NAMES = {ASSISTANT: "Claude Code"}  # as the memory writes it in a record's heading (council/history.py)
BATCH = 200  # records in one request at most: the memory writes one commit per request
CATCH_UP_EVERY = 600  # seconds between two background runs started at session start
RETRY_UNSUPPORTED = 86400  # seconds before a memory that keeps no session records is asked again
PENDING_MAX_BYTES = 5_000_000  # a first-seen file larger than this is left to the background run
TAIL = 65536  # bytes at the end of a known session's file searched for its latest title

# Copies of the hook's patterns (council/hook.py): this file may not import the hook. The test
# test_typed_matches_the_hooks_own_reading keeps the two in step.
MACHINE_EVENT = re.compile(r"\s*<[a-z][a-z-]*-(?:notification|event)>")
HOST_BLOCK = re.compile(r"<(openbot_[a-z_]+|system-reminder)>.*?</\1>", re.S)
HOST_FORWARD = "--- collaborator message ---"


def typed(text: str) -> str:
    """The words a person typed, without what the app wraps around them; "" for a message the app itself sent
    (a finished background task, a CI event). The hook's ``machine_sent`` and ``user_words`` in one."""
    unwrapped = HOST_BLOCK.sub(" ", text)
    if MACHINE_EVENT.match(unwrapped):
        return ""
    if HOST_FORWARD in unwrapped:
        unwrapped = unwrapped.rsplit(HOST_FORWARD, 1)[1]
    return unwrapped.strip()


# What looks like a secret. In doubt a word is masked: a lost word in a one-line summary costs little.
_SECRETS = [
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)", re.S), HIDDEN),
    (re.compile(r"\b(?:ghp_|gho_|ghu_|ghs_|github_pat_)[A-Za-z0-9_\-]{6,}"), HIDDEN),
    # ``sk-`` and ``xox?-`` also begin ordinary names (``yalova-ornek-sk-sitesi``): not after a letter, digit, ``_`` or ``-``.
    (re.compile(r"(?<![A-Za-z0-9_\-])(?:sk-|xox[a-z]-)[A-Za-z0-9_\-]{6,}"), HIDDEN),
    (re.compile(r"\bAKIA[0-9A-Z]{12,}"), HIDDEN),
    (re.compile(r"\bAIza[0-9A-Za-z_\-]{20,}"), HIDDEN),
    (re.compile(r"\beyJ[A-Za-z0-9_\-]*\.[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+"), HIDDEN),  # a JWT
    (re.compile(r"(?i)\b(Bearer\s+)\S+"), r"\1" + HIDDEN),
    # ``Basic`` is also an ordinary word: its value is masked after ``Authorization`` on the same line, or when it
    # looks like base64 (8+ characters with a digit, ``+``, ``/`` or ``=``).
    (re.compile(r"(?i)(\bAuthorization\b[^\n]*?\bBasic[ \t]+)[^\s\"']+"), r"\1" + HIDDEN),
    (re.compile(r"(?i)\b(Basic[ \t]+)(?=[^\s\"']{8})(?=[^\s\"']*[0-9+/=])[^\s\"']+"), r"\1" + HIDDEN),
    (re.compile(r"(://[^\s/:@]+:)[^\s/@]+@"), r"\1" + HIDDEN + "@"),  # the password in a URL
    # The keyword may follow ``_``, as in an environment variable (``DB_PASSWORD=``), but not a letter or digit.
    # It may carry a suffix, as Turkish words do (``şifresi:``, ``parolası=``); the value is on the same line.
    (re.compile(r"(?i)(?<![^\W_])((?:password|passwd|pwd|pw|şifre|sifre|parola|token|secret|api[ _]?key|anahtar)\w*)"
                r"([ \t]*[:=][ \t]*)[^\s]+"), r"\1\2" + HIDDEN),
    # A word after a password word (``şifrem Kedi2024!``), when it holds a digit or a symbol inside it.
    (re.compile(r"(?i)(?<![^\W_])((?:password|passwd|pwd|şifre|sifre|parola)\w*[ \t]+)(?=\S*\d|\S*[^\w\s]\S)\S+"),
     r"\1" + HIDDEN),
    # ``-p<password>`` on a MySQL or MariaDB command line (``-P`` is the port).
    (re.compile(r"(\b(?i:mysql|mysqldump|mariadb)\b[^\n]*?[ \t]-p)\S+"), r"\1" + HIDDEN),
]
_RUN = re.compile(r"[A-Za-z0-9+/=_\-]+")
_PIECE = re.compile(r"[^/_\-]+")
_LETTER, _DIGIT = re.compile(r"[A-Za-z]"), re.compile(r"[0-9]")


def _random_piece(piece: re.Match) -> str:
    text = piece.group()
    return HIDDEN if len(text) >= 24 and _LETTER.search(text) and _DIGIT.search(text) else text


def _random_run(run: re.Match) -> str:
    """A long random-looking run: base64 (40+ with ``+`` or ``=``), or a piece of 24+ holding letters and digits.
    Paths, dated file names and session ids are split at ``/``, ``-`` and ``_`` into short pieces, so they stay."""
    text = run.group()
    if len(text) >= 40 and ("+" in text or "=" in text):
        return HIDDEN
    return _PIECE.sub(_random_piece, text)


def mask(text: str) -> str:
    """Replace what looks like a password, key or token with ``[hidden]``, keeping the words around it."""
    for pattern, replacement in _SECRETS:
        text = pattern.sub(replacement, text)
    return _RUN.sub(_random_run, text)


def one_line(text: str, limit: int) -> str:
    """White space collapsed to single spaces, at most ``limit`` characters, ``…`` as the last one when cut."""
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


def folder_of(cwd: str, home: str) -> str:
    """The folder with the home written as ``~`` and forward slashes, for POSIX and Windows paths alike.
    Windows paths compare without case, as Windows does."""
    folder, root = cwd.replace("\\", "/"), home.replace("\\", "/").rstrip("/")
    windows = "\\" in cwd or re.match(r"[A-Za-z]:", cwd) is not None
    same = (lambda a, b: a.lower() == b.lower()) if windows else (lambda a, b: a == b)
    if root and same(folder, root):
        return "~"
    if root and same(folder[: len(root) + 1], root + "/"):
        return "~" + folder[len(root):]
    return folder


def session_files(home: Path) -> list[Path]:
    """Claude Code's session files: one per session, one folder per project. Sub-agent files lie deeper."""
    return sorted((home / ".claude" / "projects").glob("*/*.jsonl"))


def _local(stamp) -> str | None:
    """A UTC time as Claude Code writes it (``2026-12-19T11:53:07.123Z``) as local time with its offset."""
    found = re.match(r"(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(?:\.\d+)?(Z|[+-]\d\d:\d\d)?$", str(stamp or ""))
    if not found:
        return None
    zone = found.group(2) if found.group(2) not in (None, "Z") else "+00:00"
    try:
        return dt.datetime.fromisoformat(found.group(1) + zone).astimezone().isoformat(timespec="seconds")
    except ValueError:  # a date that does not exist
        return None


def _of_file(seconds: float) -> str:
    return dt.datetime.fromtimestamp(seconds).astimezone().isoformat(timespec="seconds")


def _lines(path: Path, wanted: tuple = ()):
    """The file's JSON objects, read line by line. A line holding none of the ``wanted`` bytes is not parsed, nor
    one with a tool result (typed text cannot hold those bytes unescaped): those are most of a large file. A line
    that does not parse (cut off while being written, bytes that are not UTF-8) is skipped."""
    with path.open("rb") as f:
        for raw in f:
            if (wanted and not any(w in raw for w in wanted)) or b'"type":"tool_result"' in raw:
                continue
            try:
                line = json.loads(raw)
            except ValueError:
                continue
            if isinstance(line, dict):
                yield line


def _text_of(line: dict) -> str:
    message = line.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(b["text"] for b in content
                         if isinstance(b, dict) and b.get("type") == "text" and isinstance(b.get("text"), str))
    return ""


def _human_words(line: dict) -> str:
    """What a person typed on this main-thread user line; "" when the app or an agent sent it. Lines of older
    Claude Code, which carry neither ``origin`` nor ``turnOrigin``, count as typed."""
    if line.get("type") != "user" or line.get("isSidechain") or line.get("isMeta") or line.get("isCompactSummary"):
        return ""
    if "origin" in line:
        origin = line["origin"]
        if not (isinstance(origin, dict) and origin.get("kind") == "human"):
            return ""
    elif "turnOrigin" in line and line["turnOrigin"] != "human":
        return ""
    return typed(_text_of(line))


def read_session(path: Path, home: Path, now: float | None = None, computer: str | None = None) -> dict | None:
    """The record of one session, or None when it is not one the owner started and typed into, or cannot be
    read. A row copied in from a parent session (a fork) is the parent's, so it does not count; an OpenBot
    agent's session never does. ``ended`` and ``requests`` stay None until the file has rested ``FINAL_AFTER``;
    ``ended`` is then the file's last change, which is the session's last line without reading to the end."""
    try:
        changed = path.stat().st_mtime
        first, last, count, title = None, None, 0, None
        for line in _lines(path, (b'"type":"user"', b'"type": "user"', b"custom-title")):
            if line.get("type") == "custom-title" and isinstance(line.get("customTitle"), str):
                title = line["customTitle"]
                continue
            if line.get("type") != "user":
                continue
            if line.get("entrypoint") == "openbot":
                return None
            words = "" if "rowSource" in line else _human_words(line)
            if words:
                first = first or (line, words)
                last, count = line, count + 1
    except (OSError, ValueError):
        return None
    if first is None:
        return None
    request = one_line(mask(first[1]), FIRST_REQUEST_MAX)
    final = (time.time() if now is None else now) - changed >= FINAL_AFTER
    return {
        "id": path.stem,
        "assistant": ASSISTANT,
        "started": _local(first[0].get("timestamp")) or _of_file(changed),
        "ended": _of_file(changed) if final else None,
        "requests": count if final else None,
        "title": one_line(mask(title), TITLE_MAX) if title and title.strip() else one_line(request, TITLE_FROM_REQUEST),
        "first_request": request,
        "folder": folder_of(str(last.get("cwd") or ""), str(home)),
        "branch": str(last.get("gitBranch") or ""),
        "computer": computer or platform.node().split(".")[0],
    }


def render(path: Path, max_chars: int = 40000) -> str:
    """The conversation as plain text, for the computer it lives on: the person's words and the assistant's, each
    tool call as its name. Thinking, tool results and what the app sent are left out; the whole is masked. Longer
    than ``max_chars``: both ends, with a line saying how much of the middle was left out."""
    parts = []
    for line in _lines(path):
        if line.get("isSidechain"):
            continue
        if line.get("type") == "user":
            words = _human_words(line)
            if words:
                parts.append("User: " + words)
        elif line.get("type") == "assistant":
            message = line.get("message")
            blocks = message.get("content") if isinstance(message, dict) else None
            for block in blocks if isinstance(blocks, list) else []:
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "text" and str(block.get("text") or "").strip():
                    parts.append("Assistant: " + str(block["text"]).strip())
                elif block.get("type") == "tool_use":
                    parts.append(f"[tool: {block.get('name')}]")
    text = mask("\n".join(parts))
    if len(text) <= max_chars:
        return text
    half = max_chars // 2
    left_out = len(text) - 2 * half
    return f"{text[:half]}\n[… {left_out} characters left out …]\n{text[len(text) - half:]}"


class Reader(NamedTuple):
    """One assistant's session files: list them, read one into a record, print one. A second assistant is one
    more entry in ``READERS``."""

    files: Callable[[Path], list[Path]]
    read: Callable[..., dict | None]
    render: Callable[..., str]


READERS: dict[str, Reader] = {ASSISTANT: Reader(session_files, read_session, render)}


# ---------- Sending records to the memory ----------
# A small state file says what was sent: per session the file's size and modification time when it was read and
# the record last sent, so a run reads only files that changed and sends only records that changed.


class Env(NamedTuple):
    """Everything the transfer needs from the hook, so that it reads no config and asks no home folder itself.
    ``post`` answers the memory's dict, None when the memory could not be asked, ``{"unsupported": True}`` when
    the memory keeps no session records (it is older than this file)."""

    home: Path
    state: Path  # the folder that holds history.json
    hook: Path  # the hook file a catch-up starts
    enabled: bool
    post: Callable[[list], dict | None]
    set_enabled: Callable[[bool], None]
    say: Callable[[str], None] = print


def _sig(record: dict | None) -> str:
    if record is None:
        return ""
    text = json.dumps(record, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8", "replace")).hexdigest()[:16]


def _number(value) -> float:
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else 0.0


def _load(env: Env) -> dict:
    """The state; a missing or unreadable file, or one of another shape, counts as empty."""
    try:
        state = json.loads((env.state / "history.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        state = {}
    if not isinstance(state, dict):
        state = {}
    sessions = state.get("sessions")
    return {"sessions": {k: v for k, v in sessions.items() if isinstance(v, dict)} if isinstance(sessions, dict) else {},
            "synced": _number(state.get("synced")), "unsupported": _number(state.get("unsupported"))}


def _update(env: Env, change: Callable[[dict], None]) -> bool:
    """Read the state afresh, apply ``change``, write it through a temporary file and ``os.replace``: a run or a
    hook that ends at the same moment finds the file whole, either before or after. Returns whether it was
    written."""
    state = _load(env)
    change(state)
    tmp = None
    try:
        env.state.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(prefix="history.", suffix=".tmp", dir=str(env.state))
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False)
        os.replace(tmp, env.state / "history.json")
        return True
    except OSError:
        if tmp:
            try:
                os.unlink(tmp)
            except OSError:
                pass
        return False


def _stale(entry: dict, size: int, mtime: float, now: float) -> bool:
    """Whether a file has to be read again: it changed, or it has rested long enough to count as over."""
    return (entry.get("size") != size or entry.get("mtime") != mtime
            or (not entry.get("final") and now - mtime >= FINAL_AFTER))


def project_of(folder: str) -> str:
    """The name a session's folder is shown by."""
    parts = [x for x in folder.split("/") if x]
    for i in range(1, len(parts)):
        if parts[i] == "scratch-workspaces" and parts[i - 1] == "Claude":
            return "no folder"
    for i in range(1, len(parts) - 2):
        if parts[i] == ".claude" and parts[i + 1] == "worktrees":
            return parts[i - 1]
    return parts[-1] if parts else "-"


def heading(record: dict) -> str:
    """The record's heading line as the memory will write it, for a dry run and for ``list``."""
    started = str(record.get("started") or "")
    project = project_of(str(record.get("folder") or ""))
    return " · ".join([f"{started[:10]} {started[11:16]}", NAMES.get(str(record.get("assistant")), "?"), project,
                       str(record.get("title") or ""), str(record.get("id") or "")[:8]])


def sync(env: Env, dry_run: bool = False, now: float | None = None) -> dict:
    """Send the record of every session on this computer that is new or changed since it was last sent, in
    batches of ``BATCH``. A memory that cannot be asked stops the run and nothing is marked as sent; one that
    keeps no session records is noted, so that the hooks ask it again only a day later. ``dry_run`` reads but
    sends and stores nothing, and says each record's heading."""
    now = time.time() if now is None else now
    result = {"found": 0, "changed": 0, "sent": 0, "total": None, "problem": None}
    if not env.enabled:
        return result
    known = _load(env)["sessions"]
    keep, send = {}, []  # entries to store as they are; (id, entry) to store once the memory has them
    for reader in READERS.values():
        for path in reader.files(env.home):
            try:
                st = path.stat()
            except OSError:
                continue
            sid, entry = path.stem, known.get(path.stem)
            if entry is not None and not _stale(entry, st.st_size, st.st_mtime, now):
                result["found"] += entry.get("record") is not None
                continue
            record = reader.read(path, env.home, now=now)
            if record is None and entry is not None and entry.get("record") is not None:
                result["found"] += 1  # read before, not now (a passing error): kept as it was, tried next run
                continue
            fresh = {"sig": _sig(record), "size": st.st_size, "mtime": st.st_mtime,
                     "final": now - st.st_mtime >= FINAL_AFTER, "record": record}
            if record is None:
                keep[sid] = fresh
                continue
            result["found"] += 1
            if entry is not None and entry.get("sig") == fresh["sig"]:
                keep[sid] = fresh
                continue
            send.append((sid, fresh))
            if dry_run:
                env.say(heading(record))
    result["changed"] = len(send)
    if dry_run:
        return result
    sent, unsupported = {}, False
    for start in range(0, len(send), BATCH):
        batch = send[start:start + BATCH]
        answer = env.post([entry["record"] for _, entry in batch])
        if not isinstance(answer, dict):
            result["problem"] = "the memory could not be reached; nothing was marked as sent"
            break
        if answer.get("unsupported"):
            unsupported = True
            result["problem"] = "the memory does not keep session records yet: it is older than this hook"
            break
        result["sent"] += len(batch) - int(_number(answer.get("rejected")))
        result["total"] = answer.get("total")
        sent.update(batch)

    def change(state: dict) -> None:
        state["sessions"].update(keep)
        state["sessions"].update(sent)
        state["synced"] = now
        if unsupported:
            state["unsupported"] = now

    _update(env, change)
    return result


def detached(argv: list) -> None:
    """Start ``argv`` on its own: no standard streams, a session of its own on POSIX, no window on Windows. The
    caller does not wait for it."""
    import subprocess

    kw: dict = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL,
                "close_fds": True}
    if os.name == "nt":
        kw["creationflags"] = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NO_WINDOW", 0)
    else:
        kw["start_new_session"] = True
    subprocess.Popen(argv, **kw)


def catch_up(env: Env, spawn: Callable[[list], object] | None = None, now: float | None = None) -> bool:
    """At session start: start a background ``sessions sync`` at most once per ``CATCH_UP_EVERY``, and not while
    the memory is known to keep no session records. Does no network work itself. The time is stored before the
    run starts, so two sessions starting together start one run. Returns whether a run was started."""
    now = time.time() if now is None else now
    if not env.enabled:
        return False
    state = _load(env)
    if now - state["synced"] < CATCH_UP_EVERY or now - state["unsupported"] < RETRY_UNSUPPORTED:
        return False
    if not _update(env, lambda s: s.update(synced=now)):
        return False  # a run that cannot be remembered would be started at every session start
    try:
        (spawn or detached)([sys.executable, str(env.hook), "sessions", "sync", "--quiet"])
    except Exception:
        return False
    return True


def _session_path(event: dict, env: Env) -> Path | None:
    """The event's transcript when it is a Claude Code session file of this home (not a sub-agent's, nor
    another assistant's: the hook serves others too)."""
    transcript = event.get("transcript_path")
    if not isinstance(transcript, str) or not transcript:
        return None
    path = Path(transcript)
    try:
        inside = path.resolve().relative_to((env.home / ".claude" / "projects").resolve())
    except (OSError, ValueError, RuntimeError):
        return None
    return path if len(inside.parts) == 2 and path.suffix == ".jsonl" and path.is_file() else None


def _last_title(path: Path, size: int) -> str | None:
    """The latest ``custom-title`` among the file's last ``TAIL`` bytes; None when there is none."""
    with path.open("rb") as f:
        f.seek(max(0, size - TAIL))
        tail = f.read()
    for raw in reversed(tail.split(b"\n")):
        if b"custom-title" not in raw:
            continue
        try:
            line = json.loads(raw)
        except ValueError:
            continue
        if isinstance(line, dict) and line.get("type") == "custom-title" and isinstance(line.get("customTitle"), str):
            return line["customTitle"]
    return None


def pending(event: dict, env: Env) -> dict | None:
    """For the Stop hook, cheap by design: the session's record when it was never sent or its title changed,
    else None. A known session's file is never read whole, only its end for the latest title; a first-seen
    file larger than ``PENDING_MAX_BYTES`` is left to the background run. A first-seen file that gives no record
    (an agent started the session) is remembered as such, so its later Stops read nothing; the background run
    reads it again once it changes, in case the owner types into it after all."""
    if not env.enabled:
        return None
    path = _session_path(event, env)
    if path is None:
        return None
    state = _load(env)
    if time.time() - state["unsupported"] < RETRY_UNSUPPORTED:
        return None
    entry = state["sessions"].get(path.stem)
    try:
        st = path.stat()
        size = st.st_size
        if entry is None:
            if size > PENDING_MAX_BYTES:
                return None
            now = time.time()
            record = read_session(path, env.home, now=now)
            if record is None:
                none = {"sig": "", "size": size, "mtime": st.st_mtime, "final": now - st.st_mtime >= FINAL_AFTER,
                        "record": None}
                _update(env, lambda s: s["sessions"].setdefault(path.stem, none))
                return None
        else:
            record = entry.get("record")
            if not isinstance(record, dict):
                return None
            title = _last_title(path, size)
            if title and title.strip():
                record = dict(record, title=one_line(mask(title), TITLE_MAX))
    except OSError:
        return None
    if record is None or _sig(record) == (entry or {}).get("sig"):
        return None
    return record


def mark_sent(record: dict, env: Env, answered: bool = True) -> None:
    """Remember that the memory has ``record``. ``answered=False``: the memory said nothing about it (it keeps no
    session records), so it is asked again only a day later and the session stays as it was. The file's size
    and time are kept from the last full read, so the next run reads the file again if it changed since."""
    now = time.time()

    def change(state: dict) -> None:
        if not answered:
            state["unsupported"] = now
            return
        old = state["sessions"].get(record.get("id")) or {}
        state["sessions"][record["id"]] = {"sig": _sig(record), "size": old.get("size", -1),
                                           "mtime": old.get("mtime", -1), "final": record.get("ended") is not None,
                                           "record": record}

    _update(env, change)


# ---------- The `sessions` command line ----------


def _list(env: Env, limit: int) -> int:
    """The owner's sessions on this computer, newest first. Files are taken by last change, so only the newest
    few are read; a file the state knows unchanged is not read at all."""
    files = []
    for reader in READERS.values():
        for path in reader.files(env.home):
            try:
                st = path.stat()
            except OSError:
                continue
            files.append((st.st_mtime, st.st_size, path, reader))
    files.sort(key=lambda f: f[0], reverse=True)
    known = _load(env)["sessions"]
    records = []
    for mtime, size, path, reader in files:
        if len(records) >= limit:
            break
        entry = known.get(path.stem)
        fresh = entry is not None and entry.get("size") == size and entry.get("mtime") == mtime
        record = entry.get("record") if fresh else reader.read(path, env.home)
        if isinstance(record, dict):
            records.append(record)
    if not records:
        env.say("No sessions of yours on this computer.")
    records.sort(key=lambda r: str(r.get("started") or ""), reverse=True)
    for r in records:
        started = str(r.get("started") or "")
        project = project_of(str(r.get("folder") or ""))
        env.say(f"{started[:10]} {started[11:16]}  {str(r.get('id'))[:8]}  {project}  {r.get('title')}")
    return 0


def _show(env: Env, wanted: str, max_chars: int) -> int:
    if len(wanted) < 8:
        env.say("Give at least 8 characters of the session id.")
        return 1
    fits = [(path, reader) for reader in READERS.values() for path in reader.files(env.home)
            if path.stem.startswith(wanted)]
    exact = [f for f in fits if f[0].stem == wanted]
    fits = exact or fits
    if not fits:
        env.say(f"Session {wanted} is not on this computer: its record in the memory names the computer it is on.")
        return 1
    if len(fits) > 1:
        env.say(f"{wanted} fits {len(fits)} sessions; give more of the id.")
        return 1
    path, reader = fits[0]
    try:
        env.say(reader.render(path, max_chars=max_chars))
    except OSError as e:
        env.say(f"Session {wanted} could not be read: {e}")
        return 1
    return 0


def _sync(env: Env, dry_run: bool, quiet: bool) -> int:
    if quiet:
        env = env._replace(say=lambda *_: None)
    if not env.enabled:
        env.say("Session history is off on this computer; `sessions on` turns it on.")
        return 0
    r = sync(env, dry_run=dry_run)
    line = f"{r['found']} sessions found"
    if r["problem"]:
        line += f" · {r['changed']} new or changed · {r['problem']}"
    elif not r["changed"]:
        line += " · nothing new"
    elif dry_run:
        line += f" · {r['changed']} new or changed · nothing sent (dry run)"
    else:
        line += f" · {r['changed']} new or changed · {r['sent']} sent"
        if r["sent"] and r["total"] is not None:
            line += f" · the memory holds {r['total']} session records"
    env.say(line)
    return 1 if r["problem"] else 0


def cli(argv: list, env: Env) -> int:
    """``sessions sync|list|show|off|on``: the same commands through ``hook.py`` and ``council``."""
    import argparse

    parser = argparse.ArgumentParser(prog="sessions", description="Short records of your assistant sessions.")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("sync", help="send the records of new and changed sessions to the memory")
    p.add_argument("--dry-run", action="store_true", help="say what would be sent; send nothing")
    p.add_argument("--quiet", action="store_true", help="say nothing")
    p = sub.add_parser("list", help="your sessions on this computer, newest first")
    p.add_argument("--limit", type=int, default=20)
    p = sub.add_parser("show", help="print a whole session of this computer as plain text")
    p.add_argument("id", help="the session id, or 8 or more of its first characters")
    p.add_argument("--max-chars", type=int, default=40000)
    sub.add_parser("off", help="stop sending session records from this computer")
    sub.add_parser("on", help="send session records again")
    try:
        args = parser.parse_args(argv)
    except SystemExit as e:  # a usage error or --help: argparse has said what it had to
        return e.code if isinstance(e.code, int) else 1
    if args.command == "sync":
        return _sync(env, args.dry_run, args.quiet)
    if args.command == "list":
        return _list(env, max(1, args.limit))
    if args.command == "show":
        return _show(env, args.id, args.max_chars)
    env.set_enabled(args.command == "on")
    env.say("Session history is on: session records are sent to the memory." if args.command == "on" else
            "Session history is off: no session records are sent from this computer.")
    return 0
