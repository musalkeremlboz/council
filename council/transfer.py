"""Session history: read an assistant's session files on this computer and turn each into a short record.

Standalone, standard library only, Python 3.9+: it is copied next to ``hook.py`` and must work on a computer that
has only the hook (no ``council`` package, the memory far away). So it imports nothing from the package.

A record holds the session's facts and, of the conversation, only the owner's own first request, masked and cut
to one line. The whole conversation never leaves the computer: ``render`` prints it here, nothing uploads it.
"""

from __future__ import annotations

import datetime as dt
import json
import platform
import re
import time
from pathlib import Path
from typing import Callable, NamedTuple

ASSISTANT = "claude-code"
FIRST_REQUEST_MAX = 200
TITLE_MAX = 120
TITLE_FROM_REQUEST = 60
FINAL_AFTER = 1800  # seconds a session file stays unchanged before the session counts as over
HIDDEN = "[hidden]"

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
    (re.compile(r"\b(?:sk-|ghp_|gho_|ghu_|ghs_|github_pat_|xox[a-z]-)[A-Za-z0-9_\-]{6,}"), HIDDEN),
    (re.compile(r"\bAKIA[0-9A-Z]{12,}"), HIDDEN),
    (re.compile(r"\bAIza[0-9A-Za-z_\-]{20,}"), HIDDEN),
    (re.compile(r"\beyJ[A-Za-z0-9_\-]*\.[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+"), HIDDEN),  # a JWT
    (re.compile(r"(?i)\b(Bearer\s+)\S+"), r"\1" + HIDDEN),
    (re.compile(r"(://[^\s/:@]+:)[^\s/@]+@"), r"\1" + HIDDEN + "@"),  # the password in a URL
    # The keyword may follow ``_``, as in an environment variable (``DB_PASSWORD=``), but not a letter or digit.
    (re.compile(r"(?i)(?<![^\W_])(password|passwd|şifre|sifre|parola|token|secret|api[ _]?key|anahtar)(\s*[:=]\s*)\S+"),
     r"\1\2" + HIDDEN),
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
