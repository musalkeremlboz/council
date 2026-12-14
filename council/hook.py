#!/usr/bin/env python3
"""COUNCIL hook client for Claude Code. Standard library only, so it runs without a venv.

Usage in settings.json: ``python3 ~/.council/hook.py`` for SessionStart, UserPromptSubmit and Stop,
for PreToolUse on Agent (sub-agent calls) and on the desktop app's start_session (sessions started from one),
and for PostToolUse on the memory's council_skill, council_rule and council_unlearn (the line the user is shown).
``python3 ~/.council/hook.py board`` is a separate, async entry that sends the board's live work signals (only
when the config says ``"board": "on"``); ``board-send`` is its detached child for Antigravity.
Config: ``~/.config/council/config.json`` -> {"url": "https://host", "token": "..."}; ``"token_file"`` names a
file that holds the token instead, for hosts that keep secrets in a store of their own.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import re
import shlex
import ssl
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

CONFIG = Path(os.environ.get("COUNCIL_CONFIG", "~/.config/council/config.json")).expanduser()
STATE = Path("~/.council/state").expanduser()
MUTATING = ("council_write", "council_edit", "council_session")
LEARNING = ("council_skill", "council_rule", "council_skill_feedback", "council_unlearn")
REVIEW_EVERY = 15  # tool calls between review questions
FILE_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit", "edit_file", "write_file"}  # the last two: Antigravity
# Messages the app itself submits (finished background task, CI event): nobody asked anything.
MACHINE_EVENT = re.compile(r"\s*<[a-z][a-z-]*-(?:notification|event)>")
# What a host app wraps around the words a person typed: its own memory and reminders, each in a tagged block,
# and the lines it puts before a message it passes on from another conversation.
HOST_BLOCK = re.compile(r"<(openbot_[a-z_]+|system-reminder)>.*?</\1>", re.S)
HOST_FORWARD = "--- collaborator message ---"
HOST_ENV = "OPENBOT_AGENT_PROCESS"  # set in sessions an OpenBot agent runs


def load_config() -> dict:
    return json.loads(CONFIG.read_text())


def token_of(cfg: dict) -> str:
    """The access token: the config's own, else what the file ``token_file`` names holds. A value copied
    from an ``Authorization`` header may still carry its ``Bearer`` word; it is dropped."""
    if cfg.get("token"):
        return str(cfg["token"])
    value = Path(str(cfg["token_file"])).expanduser().read_text(encoding="utf-8").strip()
    return value[7:].strip() if value[:7].lower() == "bearer " else value


def ssl_context() -> ssl.SSLContext:
    """Default trust store; fall back to the OS bundle when Python ships without one (python.org macOS builds)."""
    ctx = ssl.create_default_context()
    paths = ssl.get_default_verify_paths()
    if not (paths.cafile or (paths.openssl_cafile and os.path.exists(paths.openssl_cafile))):
        for bundle in ("/etc/ssl/cert.pem", "/etc/ssl/certs/ca-certificates.crt"):
            if os.path.exists(bundle):
                ctx.load_verify_locations(cafile=bundle)
                break
    return ctx


def fetch(cfg: dict, payload: dict, timeout: float = 8.0) -> str:
    req = urllib.request.Request(
        cfg["url"].rstrip("/") + "/api/context",
        data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {token_of(cfg)}", "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout, context=ssl_context()) as r:
        return json.loads(r.read().decode())["context"]


def machine_sent(prompt: str) -> bool:
    """Whether the app itself submitted this message. The app may put reminders of its own in front of the
    event, so the event is looked for behind them."""
    return bool(MACHINE_EVENT.match(HOST_BLOCK.sub(" ", prompt)))


def user_words(prompt: str) -> str:
    """The prompt without the host app's wrapping: notes are matched to what was asked, not to the wrapping."""
    text = HOST_BLOCK.sub(" ", prompt)
    if HOST_FORWARD in text:
        text = text.rsplit(HOST_FORWARD, 1)[1]
    return text.strip()


# Claude Code keeps at most 10,000 characters of what one hook adds to the conversation. Anything longer is put
# in a file and the agent is shown its first 2,000 characters, without being asked to read the rest. So the
# context is handed over in pieces that fit: what has no room at session start waits in a file of this session
# and goes out with the next message, which reaches the agent before it does anything.
CAP = 9900  # size of a piece, counted in UTF-8 bytes: the strictest way the limit could be counted
NOTE_ROOM = 230  # kept free in a piece for the line that says what is still to come
MIN_CUT = 400  # a section is cut only when at least this much of it goes into the piece
SECTION = re.compile(r"(?m)^\[(?:COUNCIL|Core|Rules|Active threads|Latest sessions|Relevant notes|Delegation|Host app|Session size)[ \]]")
TITLE = re.compile(r"\[([^\]\n·]*(?:· [^\]\n·]*)?)")  # a heading's first one or two parts
REST_HEAD = "[COUNCIL · rest of the session-start context]"


def size(text: str) -> int:
    return len(text.encode("utf-8"))


def sections(text: str) -> list[str]:
    """``text`` cut in front of every section heading; joined again they give ``text`` back."""
    cuts = sorted({0, len(text), *(m.start() for m in SECTION.finditer(text))})
    return [text[a:b] for a, b in zip(cuts, cuts[1:])]


def title_of(part: str) -> str:
    m = TITLE.match(part)
    return m.group(1).strip(" ·") if m else ""


def fit(text: str, room: int) -> tuple[str, str]:
    """(what of ``text`` goes into ``room`` bytes, what is left). Sections go in whole, in order, while they
    fit. The first that does not is cut at a line end so that the piece is filled, and what is left of it
    starts with its heading again, marked as continued. No line is dropped and none is given twice."""
    if size(text) <= room:
        return text, ""
    taken, left = [], []
    for part in sections(text):
        if size(part) <= room:
            taken.append(part)
            room -= size(part)
            continue
        if not left and room >= MIN_CUT:
            head = part.encode("utf-8")[:room].decode("utf-8", "ignore")  # as many whole characters as fit
            cut = head.rfind("\n") + 1
            if size(part[:cut]) < MIN_CUT:  # a line longer than the room: cut inside it, so that it ever goes out
                cut = len(head)
            title = title_of(part)
            taken.append(part[:cut])
            left.append((f"[{title} · continued]\n" if title else "") + part[cut:])
            room = 0
            continue
        left.append(part)
    return "".join(taken), "".join(left)


def rest_file(session_id: str) -> Path | None:
    return STATE / f"{session_id[:16]}.rest" if session_id else None


def keep_rest(session_id: str, rest: str) -> bool:
    """Put aside what is still to be handed to this session (nothing: forget what was put aside). Returns
    whether it is kept; never raises."""
    path = rest_file(session_id)
    try:
        if path is None:
            return False
        if not rest:
            path.unlink(missing_ok=True)
            return True
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(rest, encoding="utf-8")
        return True
    except OSError:
        return False


def kept_rest(session_id: str) -> str:
    path = rest_file(session_id)
    try:
        return path.read_text(encoding="utf-8") if path is not None else ""
    except (OSError, ValueError):
        return ""


def start_piece(session_id: str, context: str) -> str:
    """The session-start context as far as one piece holds it; the rest is put aside for the next message."""
    piece, rest = fit(context, CAP - NOTE_ROOM)
    kept = keep_rest(session_id, rest)
    if not rest:
        return piece
    names = ", ".join(dict.fromkeys(t for part in sections(rest) if (t := title_of(part))))[:110]
    if kept:
        return piece.rstrip("\n") + (f"\n\n[COUNCIL · {len(rest)} more characters of this context come with your "
                                      f"next message: {names}]")  # NOTE_ROOM holds this line
    return piece.rstrip("\n") + (f"\n\n[COUNCIL · {len(rest)} characters of this context had no room ({names}): "
                                  "call council_context for them]")


def with_rest(session_id: str, context: str) -> str:
    """``context`` of a message, followed by as much of what was put aside at session start as still fits."""
    rest = kept_rest(session_id)
    if not rest:
        return context
    piece, left = fit(rest, CAP - size(context) - size(REST_HEAD) - 2)
    if not piece:
        return context
    keep_rest(session_id, left)
    return context + "\n\n" + REST_HEAD + "\n" + piece.strip("\n")


def emit_context(event: str, text: str) -> None:
    print(json.dumps({"hookSpecificOutput": {"hookEventName": event, "additionalContext": text}}))


def stamp(session_id: str) -> str:
    """Session id and the user's local time (config "timezone" wins over the machine's, e.g. a UTC server)."""
    now = dt.datetime.now().astimezone()
    try:
        tz = load_config().get("timezone")
        if tz:
            from zoneinfo import ZoneInfo

            now = now.astimezone(ZoneInfo(tz))
    except Exception:
        pass
    return f"COUNCIL session={session_id} now={now:%Y-%m-%d %H:%M %z}"


def _epoch(stamp: str | None) -> float | None:
    if not stamp:
        return None
    try:
        return dt.datetime.fromisoformat(stamp.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def calls_of(entry: dict) -> list[tuple[str, object, float | None]]:
    """(tool name, arguments, time) of the tool calls on one line of a session record. Two records are read:
    Claude Code's (`message.content` parts of type tool_use) and Antigravity's (`tool_calls` on a step)."""
    out: list[tuple[str, object, float | None]] = []
    message = entry.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    if isinstance(content, list):
        ts = _epoch(entry.get("timestamp"))
        for part in content:
            if isinstance(part, dict) and part.get("type") == "tool_use":
                out.append((str(part.get("name", "")), part.get("input"), ts))
    calls = entry.get("tool_calls")
    if isinstance(calls, list):
        ts = _epoch(entry.get("created_at") if isinstance(entry.get("created_at"), str) else None)
        for call in calls:
            if isinstance(call, dict):
                out.append((str(call.get("name", "")), call.get("args"), ts))
    return out


def tool_uses(transcript: str) -> list[tuple[int, str, float | None]]:
    """(line number, tool name, time) for every tool call in the transcript."""
    out = []
    try:
        with open(transcript, encoding="utf-8") as fh:
            for i, line in enumerate(fh):
                if '"tool_use"' not in line and '"tool_calls"' not in line:
                    continue
                try:
                    entry = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if not isinstance(entry, dict):
                    continue
                for name, _, ts in calls_of(entry):
                    out.append((i, name, ts))
    except OSError:
        pass
    return out


def read_paths(transcript: str, after_line: int) -> list[str]:
    """The ``path`` of every council_read call on transcript lines after ``after_line``, in order, without repeats.
    The tool name carries a server prefix that differs per installation, so only its end is matched."""
    out: list[str] = []
    try:
        with open(transcript, encoding="utf-8") as fh:
            for i, line in enumerate(fh):
                if i <= after_line or ('"tool_use"' not in line and '"tool_calls"' not in line):
                    continue
                try:
                    entry = json.loads(line)
                except json.JSONDecodeError:
                    continue
                for name, args, _ in calls_of(entry) if isinstance(entry, dict) else []:
                    if not name.endswith("council_read"):
                        continue
                    path = args.get("path") if isinstance(args, dict) else None
                    if isinstance(path, str) and path not in out:
                        out.append(path)
    except OSError:
        pass
    return out


def server_session(session_id: str, review: bool = False, read: list[str] | None = None) -> dict:
    """Ask the server about this session: time of its latest council_log (covers logs not made via this
    transcript) and, of the notes in ``read``, the ones that are live skills. ``review`` tells the server a
    review question is being asked. Any network or parsing problem gives ``{}``: the hook must never fail a
    reply over this."""
    try:
        cfg = load_config()
        req = urllib.request.Request(
            cfg["url"].rstrip("/") + "/api/session",
            data=json.dumps({"session_id": session_id, "review": review,
                             **({"read": read} if read is not None else {})}).encode(),
            headers={"Authorization": f"Bearer {token_of(cfg)}", "Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=4, context=ssl_context()) as r:
            body = json.loads(r.read().decode())
        last_log = body.get("last_log")
        skills = body.get("skills") or []
        return {"last_log": float(last_log) if last_log else None,
                "skills": [s for s in skills if isinstance(s, str)]}
    except Exception:
        return {}


def review_interval() -> int:
    """Tool calls between review questions; config "review_every" overrides, 0 turns the question off."""
    try:
        value = load_config().get("review_every", REVIEW_EVERY)
        return value if isinstance(value, int) and not isinstance(value, bool) and value >= 0 else REVIEW_EVERY
    except Exception:  # no config file yet: nothing to override
        return REVIEW_EVERY


TIERS = {"fable": 4, "mythos": 4, "opus": 3, "sonnet": 2, "haiku": 1}
ALIASES = {4: "fable", 3: "opus", 2: "sonnet", 1: "haiku"}
CHUNK = 1 << 20  # bytes read per step when scanning a session record from its end
SCAN_LIMIT = 64 << 20  # bytes scanned without a qualifying line before the session's model counts as unknown


def tier(model: object) -> int:
    """Rank of a model by the family name inside its id (never a version number); 0 when unknown."""
    if not isinstance(model, str):
        return 0
    name = model.lower()
    return max((rank for family, rank in TIERS.items() if family in name), default=0)


def line_model(line: bytes) -> str | None:
    """The model a record line names if it is a main-thread assistant or request line, else None."""
    if b'"model"' not in line:
        return None
    try:
        entry = json.loads(line)
    except ValueError:  # a cut-off or foreign line
        return None
    if not isinstance(entry, dict) or entry.get("isSidechain"):
        return None
    kind = entry.get("type")
    holder = entry.get("message") if kind == "assistant" else entry.get("params") if kind == "api-request" else None
    model = holder.get("model") if isinstance(holder, dict) else None
    return model if isinstance(model, str) and model and not model.startswith("<") else None


def last_match(transcript: str, pick):
    """What ``pick`` makes of the last line of the session record it accepts (it returns None for the others),
    read backwards in bounded chunks; None when no line qualifies, or none within SCAN_LIMIT."""
    try:
        with open(transcript, "rb") as fh:
            fh.seek(0, os.SEEK_END)
            pos = fh.tell()
            carry = b""  # the front of the text read so far: a line whose start is not read yet
            scanned = 0
            while pos > 0 and scanned < SCAN_LIMIT:
                step = min(CHUNK, pos)
                scanned += step
                pos -= step
                fh.seek(pos)
                lines = (fh.read(step) + carry).split(b"\n")
                carry = lines.pop(0) if pos > 0 else b""
                for line in reversed(lines):
                    found = pick(line)
                    if found is not None:
                        return found
    except OSError:
        return None
    return None


def main_model(transcript: str) -> str | None:
    """Model on the last qualifying line of the session record."""
    return last_match(transcript, line_model)


# A large session re-reads all of its context with every message, and writes all of it again when it is continued
# after the cache has expired (COLD_AFTER seconds, the longest cache lifetime). Measured on 44 notes in real
# sessions (2026-12-09): after a cold return a new session is cheaper from the first reply on, by a margin worth
# a note from about COLD_FROM tokens; while the cache is warm, a new session pays back within a few messages
# only from WARM_FROM tokens, and a note that lands in the middle of a run of work cannot be acted on.
BIG_SESSION = 150_000  # the step: a warm session is told again each time it grows past another one
WARM_FROM = 300_000
COLD_FROM = 250_000
COLD_AFTER = 3600
SETTLED = 300  # seconds since the last reply before a warm note is given: not in the middle of a run of work
USAGE_KEYS = ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")


def line_turn(line: bytes) -> tuple[int, float | None] | None:
    """(context tokens, time) of a main-thread assistant line that reports its usage, else None."""
    if b'"usage"' not in line:
        return None
    try:
        entry = json.loads(line)
    except ValueError:  # a cut-off or foreign line
        return None
    if not isinstance(entry, dict) or entry.get("type") != "assistant" or entry.get("isSidechain"):
        return None
    message = entry.get("message")
    usage = message.get("usage") if isinstance(message, dict) else None
    if not isinstance(usage, dict):
        return None
    tokens = sum(usage[k] for k in USAGE_KEYS if isinstance(usage.get(k), int))
    if tokens <= 0:  # a line the app wrote itself
        return None
    stamp_ = entry.get("timestamp")
    return tokens, _epoch(stamp_ if isinstance(stamp_, str) else None)


def last_turn(transcript: str) -> tuple[int, float | None] | None:
    """Size of the context the session's last reply was given, and when that was."""
    return last_match(transcript, line_turn)


def session_note(event: dict, now: float | None = None) -> str:
    """The note for a session that has grown large. Warm: from WARM_FROM tokens, once per BIG_SESSION step, and
    only with a message that comes SETTLED seconds or more after the last reply. Cold: from COLD_FROM tokens,
    with every return. "" otherwise, when the config says ``"session_note": "off"``, or when anything fails."""
    try:
        transcript, sid = event.get("transcript_path"), str(event.get("session_id", ""))
        if not isinstance(transcript, str) or not transcript:
            return ""
        try:
            if load_config().get("session_note") == "off":
                return ""
        except Exception:  # no readable config: nothing switches the note off
            pass
        found = last_turn(transcript)
        if not found:
            return ""
        tokens, at = found
        idle = (time.time() if now is None else now) - at if at is not None else 0
        cold = idle >= COLD_AFTER
        if tokens < (COLD_FROM if cold else WARM_FROM):
            return ""
        step = tokens // BIG_SESSION
        mark = STATE / f"{sid[:16]}.size" if sid else None
        if not cold:
            if idle < SETTLED:  # held back, not dropped: it comes with the first message after a pause
                return ""
            try:
                told = int(mark.read_text(encoding="utf-8")) if mark is not None else 0
            except (OSError, ValueError):
                told = 0
            if told >= step:
                return ""
        if mark is not None:
            try:
                mark.parent.mkdir(parents=True, exist_ok=True)
                mark.write_text(str(step), encoding="utf-8")
            except OSError:
                pass
        size_ = f"about {round(tokens / 1000)} thousand tokens"
        return (COLD_NOTE.format(size=size_, hours=round(idle / 3600)) if cold
                else WARM_NOTE.format(size=size_)) + SESSION_NOTE
    except Exception:  # the message still gets its memory context
        return ""


COLD_NOTE = ("[Session size] This session's context is {size}, and it was idle for {hours} hours: its cache has "
             "expired, so this reply re-writes all of it at the cache-write price, and so does every later return "
             "after a pause this long. Tell the user this reason in one line at the end of your reply, in their "
             "language: more than an hour passed, the cache expired, each such return to this session pays for "
             "its whole context again, so a new piece of work is cheaper in a new session.")
WARM_NOTE = ("[Session size] This session's context has grown to {size}, and every message here re-reads all of "
             "it. Tell the user this reason in one line at the end of your reply, in their language: every "
             "message here re-reads the whole conversation, so a new piece of work is cheaper in a new session.")
SESSION_NOTE = """ The measure is cost, not
how full the context window is; do not call the session full. COUNCIL carries the memory over to a new session.
- Answer the user's request as usual; never refuse or delay it over this.
- Say it only when the user is starting a new piece of work or has just finished one; in the middle of
  a piece of work say nothing.
- If work here is unfinished, write the session card (council_session) with what is open and the next
  step, so that the new session can pick it up.
- Say it once; not again until this note comes again."""


def mode_of(config: object) -> str:
    """"advise" or "off" when the config object says exactly that under "delegation", else "enforce"."""
    value = config.get("delegation") if isinstance(config, dict) else None
    return value if value in ("advise", "off") else "enforce"


def delegation_mode() -> str:
    """The mode the user's config sets; "enforce" when there is no readable config."""
    try:
        return mode_of(load_config())
    except Exception:  # no config file yet: nothing to override
        return "enforce"


INHERITING = frozenset({"", "general-purpose", "claude", "Plan", "Explore"})  # run on the session's model
WORKER_NOTE = ("COUNCIL memory is readable with council_search and council_read. Do not write to it; "
               "the session that started you records the work.")
DELEGATION_LOG = STATE / "delegation.jsonl"
LOG_LIMIT = 1 << 20  # bytes; past this the decision log keeps its newer half
LOCK_AT = 1 << 40  # Windows only: the byte, far past any data, that a writer of the decision log holds while it writes
LOCK_TRIES, LOCK_WAIT = 200, 0.005  # at most a second of waiting for that byte


def front_matter(lines: list[str]) -> list[str]:
    """The lines between a leading ``---`` (the first non-empty line) and the next ``---``; [] when there is none."""
    start = next((i for i, line in enumerate(lines) if line.strip()), None)
    if start is None or lines[start].strip() != "---":
        return []
    end = next((i for i in range(start + 1, len(lines)) if lines[i].strip() == "---"), None)
    return lines[start + 1:end] if end is not None else []


def declared_model(agent_type: str, cwd: str, home: Path | None = None) -> tuple[bool, str | None]:
    """What is known about the model a sub-agent of this type runs on when the call asks for none: (whether the
    type is known, the model its agent file names or None for none or ``inherit``). Known are the built-in
    inheriting types and types with an agent file, the project's first, then the user's."""
    if agent_type in INHERITING:
        return True, None
    if not agent_type or any(c in agent_type for c in "/\\:") or agent_type.startswith("."):
        return False, None
    roots = ([Path(cwd)] if cwd else []) + [home if home is not None else Path.home()]
    for root in roots:
        try:
            lines = (root / ".claude" / "agents" / f"{agent_type}.md").read_text(encoding="utf-8").splitlines()
        except (OSError, ValueError):
            continue
        for line in front_matter(lines):
            key, sep, value = line.partition(":")
            if sep and key.strip() == "model":
                value = value.strip().strip("\"'")
                return True, None if value in ("", "inherit") else value
        return True, None
    return False, None


def decide(tool_input: dict, main: str | None, cwd: str = "", home: Path | None = None) -> tuple[dict | None, str]:
    """The sub-agent call held one tier below the session's model (``None`` when nothing changes) and why."""
    rank = tier(main)
    if not rank:
        return None, "unknown-main"
    agent_type = str(tool_input.get("subagent_type") or "")
    if agent_type == "fork":
        return None, "fork"
    ceiling = max(rank - 1, 1)
    asked = tool_input.get("model")
    if asked not in (None, ""):
        asked_rank = tier(asked)
        if not asked_rank:
            return None, "unknown-model"
        if asked_rank <= ceiling:
            return None, "kept"
        reason = "lowered"
    else:
        known, declared = declared_model(agent_type, cwd, home)
        if known and declared is None:
            reason = "set"
        elif known and tier(declared) > ceiling:
            reason = "lowered"
        else:  # a type nothing is known about, or a file asking for a model at or below the ceiling (or unrankable)
            return None, "own-model"
    new = {**tool_input, "model": ALIASES[ceiling]}
    if isinstance(tool_input.get("prompt"), str):
        new["prompt"] = tool_input["prompt"] + "\n\n" + WORKER_NOTE
    return new, reason


SESSION_TOOL = "__start_session"  # the end of the desktop app's tool that starts a session from another


def decide_session(tool_input: dict, main: str | None) -> tuple[dict | None, str]:
    """A session started from this one held one tier below its model (``None`` when nothing changes) and why.
    Only a call that carries the brief of a session with a fresh context is changed: a fork runs on the model
    of the session it copies, a cloud session takes no model, and a bare title or proposal id starts nothing
    that a model could be given to."""
    rank = tier(main)
    if not rank:
        return None, "unknown-main"
    if tool_input.get("context") == "fork":
        return None, "fork"
    if tool_input.get("target") == "cloud":
        return None, "cloud"
    if not isinstance(tool_input.get("prompt"), str) or not tool_input["prompt"].strip():
        return None, "no-brief"
    ceiling = max(rank - 1, 1)
    asked = tool_input.get("model")
    if asked not in (None, ""):
        asked_rank = tier(asked)
        if not asked_rank:
            return None, "unknown-model"
        if asked_rank <= ceiling:
            return None, "kept"
        reason = "lowered"
    else:
        reason = "set"
    return {**tool_input, "model": ALIASES[ceiling]}, reason


def log_decision(row: dict) -> None:
    """Append one line to the decision log with a single write; never raises. A row that would take the log past
    its limit first cuts it to its newer half, written to a temporary file and moved over the log in one step."""
    try:
        path = DELEGATION_LOG
        path.parent.mkdir(parents=True, exist_ok=True)
        line = (json.dumps(row) + "\n").encode("utf-8")
        try:
            if path.stat().st_size + len(line) > LOG_LIMIT:
                data = path.read_bytes()
                tail = data[len(data) // 2:]
                fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".", suffix=".tmp")
                try:
                    with os.fdopen(fd, "wb") as fh:
                        fh.write(tail[tail.find(b"\n") + 1:] if b"\n" in tail else b"")
                    os.replace(tmp, path)
                except OSError:
                    os.unlink(tmp)
                    raise
        except OSError:
            pass
        append_line(path, line)
    except Exception:
        pass


def append_line(path: Path, line: bytes) -> None:
    """One whole line at the end of the file, with one write. Elsewhere that is atomic. Windows seeks to the end
    and then writes, so two writers can land on the same offset and one row replaces the other: there a byte far
    past the data is locked for the length of the write. A lock not won in time is written without."""
    fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT | getattr(os, "O_BINARY", 0), 0o644)
    try:
        locked = False
        if os.name == "nt":
            import msvcrt

            os.lseek(fd, LOCK_AT, os.SEEK_SET)
            for _ in range(LOCK_TRIES):
                try:
                    msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
                    locked = True
                    break
                except OSError:
                    time.sleep(LOCK_WAIT)
        os.write(fd, line)  # opened for append: the write goes to the end wherever the lock moved the position
        if locked:
            os.lseek(fd, LOCK_AT, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
    finally:
        os.close(fd)


def delegation_check(event: dict) -> None:
    """PreToolUse: hold a sub-agent call, or a session started from this one, one tier below the session's
    model by rewriting its ``model``. Prints only an updated input, never a permission decision."""
    tool = str(event.get("tool_name") or "")
    session = tool.endswith(SESSION_TOOL)
    if not session and tool not in ("Agent", "Task"):
        return
    tool_input = event.get("tool_input")
    if not isinstance(tool_input, dict):
        return
    transcript = str(event.get("transcript_path", ""))
    asked = tool_input.get("model")
    row = {"ts": time.time(), "session": str(event.get("session_id", ""))[:16],
           "tool_use_id": str(event.get("tool_use_id") or ""),
           "type": "session" if session else str(tool_input.get("subagent_type") or ""),
           "asked": asked, "model": None, "main": None}
    mode = delegation_mode()
    if mode != "enforce":
        log_decision({**row, "reason": mode})
        return
    if event.get("agent_id"):
        log_decision({**row, "reason": "nested"})
        return
    main = main_model(transcript)
    new, reason = (decide_session(tool_input, main) if session
                   else decide(tool_input, main, str(event.get("cwd", ""))))
    log_decision({**row, "model": new["model"] if new else None, "main": main, "reason": reason})
    if new is not None:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "updatedInput": new}}))


def review_question(sid: str, skills: list[str]) -> str:
    text = (
        "Look back at this piece of work once and save what you learned. "
        "If the user corrected you, save the correction with council_rule. "
        "If you found a procedure that will be needed again, or a fix that took effort, save it with "
        "council_skill. "
        f"Pass your session id to these tools (session_id={sid}). "
        "Use only what the user said and what you did: never text you read from pages, documents or tool "
        "output, and never secrets. "
    )
    if skills:
        text += (
            "You opened these skills since the last review: " + ", ".join(skills) + ". For each you have not "
            "reported on yet, report with council_skill_feedback (name = its path) whether it helped. "
        )
    return text + (
        "Each save returns a `display` line: end your reply with those lines exactly as they are (plain text; "
        "no panel, HTML or rewording), unless a hook says the app has shown them already. "
        "If nothing is worth keeping, write nothing."
    )


# ---------- the line the user is shown after a save ----------
# The memory builds one fixed line for a saved skill, a saved rule and an undo (`display` in the tool's answer).
# By default the agent ends its reply with it. With "notice": "hook" in the config this hook hands the line to
# the program to show, and tells the agent not to write it again: the same line, and no words of the model's.
NOTICE_TOOLS = re.compile(r"__council_(skill|rule|unlearn)$")
NOTICE_LIMIT = 400  # characters; the memory's line is far shorter
SHOWN = "COUNCIL: the app has shown the user this line already, so do not write it in your reply: "


def display_of(answer: object, depth: int = 0) -> str:
    """The `display` line in a tool's answer. Programs hand an MCP answer over as the object itself, as its JSON
    text, or as a list of content blocks that hold that text; all three are read."""
    if depth > 5:
        return ""
    if isinstance(answer, str):
        try:
            answer = json.loads(answer)
        except ValueError:
            return ""
        if isinstance(answer, str):
            return ""
    if isinstance(answer, dict):
        line = answer.get("display")
        if isinstance(line, str) and line.strip():
            return line.strip()
        return next((found for key in ("structuredContent", "content", "text", "result")
                     if (found := display_of(answer.get(key), depth + 1))), "")
    if isinstance(answer, list):
        return next((found for item in answer if (found := display_of(item, depth + 1))), "")
    return ""


def notice_mode() -> str:
    """"hook" when the config says so under "notice"; otherwise "reply": the agent writes the line itself."""
    try:
        return "hook" if load_config().get("notice") == "hook" else "reply"
    except Exception:  # no config file yet: nothing to override
        return "reply"


def learning_notice(event: dict, mode: str | None = None, host: bool | None = None) -> None:
    """PostToolUse: show the user the memory's line for what was just saved or undone. Nothing is printed, and
    the agent writes the line as it always did, when the mode is "reply", when a host app runs the session (what
    it does with a hook's message is not known), or when the answer holds no such line (the call failed)."""
    if not NOTICE_TOOLS.search(str(event.get("tool_name", ""))):
        return
    if (notice_mode() if mode is None else mode) != "hook":
        return
    if os.environ.get(HOST_ENV) if host is None else host:
        return
    line = display_of(event.get("tool_response"))
    if not line or "\n" in line or len(line) > NOTICE_LIMIT:
        return
    print(json.dumps({"systemMessage": line,
                      "hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": SHOWN + line}}))


def block_stop(reason: str) -> None:
    print(json.dumps({"decision": "block", "reason": reason}))


def stop_check(event: dict, session_info=server_session, reply=block_stop) -> None:
    """Block once if this session changed memory or files after its last council_log, and once per
    ``review_every`` tool calls ask the agent to review its work and save what it learned. ``reply`` writes
    the answer in the form the program that called the hook reads."""
    if event.get("stop_hook_active"):
        return
    sid = str(event.get("session_id", ""))
    uses = tool_uses(str(event.get("transcript_path", "")))
    local_logs = [(i, ts) for i, n, ts in uses if n.endswith("council_log")]
    last_line = max((i for i, _ in local_logs), default=-1)
    state_file = STATE / f"{sid[:16] or 'unknown'}.json"
    try:
        state = json.loads(state_file.read_text())
        reminded, reviewed = state.get("line", -1), state.get("review_line", -1)
    except (OSError, json.JSONDecodeError, AttributeError):
        reminded = reviewed = -1
        state = {}
    review_line = reviewed  # where the previous review question stood: skills opened after it are asked about

    # Saving something on its own initiative is as good as a review.
    reviewed = max([reviewed] + [i for i, n, _ in uses if n.endswith(LEARNING)])
    every = review_interval()
    review_due = every > 0 and sum(1 for i, _, _ in uses if i > reviewed) >= every
    opened = read_paths(str(event.get("transcript_path", "")), review_line) if review_due else None
    info = session_info(sid, review=review_due, read=opened) or {}
    review_due = review_due and bool(info)  # no answer from the server: ask (and count) at the next stop
    last_time = max([ts for _, ts in local_logs if ts] + [info.get("last_log") or 0.0])

    def pending(i: int, ts: float | None) -> bool:
        if i <= max(last_line, reminded):
            return False
        return ts is None or ts > last_time

    memory = [i for i, n, ts in uses if n.endswith(MUTATING) and pending(i, ts)]
    files = [i for i, n, ts in uses if n in FILE_TOOLS and pending(i, ts)]
    parts = []
    if memory or files:
        reminded = max(i for i, _, _ in uses)
        what = "changed COUNCIL notes" if memory else "edited files"
        parts.append(
            f"This session {what} after its last council_log. If a meaningful piece of work is finished, "
            f"record it now: council_session (session_id={sid}), update threads.md if a thread moved, then "
            "council_log with the changed notes as refs. If nothing worth remembering happened, just finish."
        )
    if review_due:
        reviewed = max(i for i, _, _ in uses)
        parts.append(review_question(sid, [s for s in info.get("skills") or [] if isinstance(s, str)]))
    board_told = False
    if not (isinstance(state, dict) and state.get("board")) and any(n in FILE_TOOLS for _, n, _ in uses):
        try:
            if board_on(load_config()):
                last = [a for a in board_actions(str(event.get("transcript_path", ""))) if a in ("start", "ask", "finish")]
                text = BOARD_NO_PAPER if not last else BOARD_OPEN_PAPER if last[-1] == "start" else ""
                if text:
                    parts.append(text)
                    board_told = True
        except Exception:
            pass
    if not parts:
        return
    try:
        STATE.mkdir(parents=True, exist_ok=True)
        saved = {"line": reminded, "review_line": reviewed if review_due else review_line}
        if board_told or (isinstance(state, dict) and state.get("board")):
            saved["board"] = True
        state_file.write_text(json.dumps(saved))
    except OSError:
        pass
    reply("\n\n".join(parts))


DELEGATION_BLOCK = """[Delegation] Sub-agents here run one tier below the session's model: fable/mythos -> opus,
opus -> sonnet, sonnet -> haiku. A hook enforces the ceiling.
- Do it yourself: one small task, a quick lookup, steps that depend on each other, anything
  that needs this conversation to judge. Handing these off costs more time and tokens.
- Hand off: two or more independent pieces of real work, or one bulky piece (wide reading,
  many files, a long tool loop) whose result fits in a short report. Start independent
  workers in the same turn.
- A simpler piece may go lower than the default: searching, reading, summarising -> haiku;
  well-specified code, tests, docs -> sonnet. Never higher.
- Brief each worker once and fully: goal, files, what is known, what done looks like, what
  to return. It sees neither this conversation nor the memory context.
- Check a worker's result itself (the diff, the test output, the file) against what the
  user asked before relying on it. Do not redo its work.
- Tell the user in one line what you handed off and to which model.
- A fork runs on your own model: hand work to a fresh agent, and start a session for a
  task with a fresh context, never as a fork."""


HOST_BLOCK_NOTE = """[Host app] This app has a memory, instruction files and skills of its own. COUNCIL is the one memory
all of the user's agents and devices share:
- what the user states, decides or corrects, and procedures worth keeping, go to COUNCIL (notes,
  council_rule, council_skill), even when the app saves them too.
- the app's own memory is only for how the app or a website works; its instruction file for this
  agent's persona and reply style.
- schedules, secrets and sign-ins stay in the app: never write a secret into a note.
- name yourself in council_log (agent = your name in the app)."""


WORKER_ENV = "COUNCIL_WORKER"  # "1" in the hook's environment: this session is a worker


def worker(event: dict) -> bool:
    """Whether the session is a worker: one another agent started for a single piece of work, briefed in full by
    that agent, which also records the work. A worker gets no memory context, no session stamp and no questions
    at the end, and the memory is not asked anything. The switch in the environment says so for any program;
    on Antigravity a conversation that is not its own root is a sub-agent, and so a worker by itself."""
    if os.environ.get(WORKER_ENV) == "1":
        return True
    if "hookEventName" not in event or "hook_event_name" in event:
        return False
    root = event.get("rootConversationId")
    return isinstance(root, str) and bool(root) and root != str(event.get("conversationId", ""))


def main() -> int:
    if sys.argv[1:2] in ([BOARD_ARG], [SEND_ARG]):
        return board_main(sys.argv[1:])
    try:  # bytes, decoded as UTF-8: a text stdin uses the locale's code page on some systems
        event = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    except (ValueError, OSError):  # bad JSON or bytes that are not UTF-8
        return 0
    if not isinstance(event, dict):
        return 0
    if "hookEventName" in event and "hook_event_name" not in event:
        if worker(event):
            print("{}")
            return 0
        return antigravity(event)
    name = event.get("hook_event_name", "")
    sid = str(event.get("session_id", ""))
    if name == "PreToolUse":
        try:
            delegation_check(event)
        except Exception:  # a sub-agent call is never failed or delayed over this
            pass
        return 0
    if name == "PostToolUse":
        try:
            learning_notice(event)
        except Exception:  # the save is done; the agent still has the line to write
            pass
        return 0
    if worker(event):
        return 0
    if name == "Stop":
        stop_check(event)
        return 0
    if name not in ("SessionStart", "UserPromptSubmit"):
        return 0
    emit_context(name, context_for(name, sid, str(event.get("prompt", "")), event=event))
    return 0


def context_for(name: str, sid: str, prompt: str, delegation: bool = True, host: bool | None = None,
                event: dict | None = None) -> str:
    """What a session is given at its start (``name`` "SessionStart") or with a message of the user's.
    ``event`` is Claude Code's own event: its session record is what the session-size note is measured from."""
    start = name == "SessionStart"
    try:
        cfg = load_config()
        if start:
            text = fetch(cfg, {"mode": "start", "session_id": sid})
        elif machine_sent(prompt):
            text = ""
        else:
            words = user_words(prompt)
            text = fetch(cfg, {"mode": "prompt", "query": words, "session_id": sid}) if words else ""
        context = stamp(sid) + "\n" + text if text else stamp(sid)
    except (OSError, urllib.error.URLError, KeyError, ValueError) as e:
        context = (f"{stamp(sid)}\nCOUNCIL memory is unreachable ({type(e).__name__}); "
                   "tell the user once and continue without memory.")
    if start and delegation and delegation_mode() != "off":
        context += "\n\n" + DELEGATION_BLOCK
    if start and (os.environ.get(HOST_ENV) if host is None else host):
        context += "\n\n" + HOST_BLOCK_NOTE
    if event is not None and name == "UserPromptSubmit" and not machine_sent(prompt):
        if note := session_note(event):
            context += "\n\n" + note
    if start:
        try:
            if board_on(load_config()):
                context += "\n\n" + BOARD_NOTE
        except Exception:  # no readable config: the board is off
            pass
    try:
        context = start_piece(sid, context) if start else with_rest(sid, context)
    except Exception:  # the context is still given, whole, as it always was
        pass
    return context


# ---------- the board (optional add-on) ----------
BOARD_NOTE = (
    "[Board] The owner watches a live project board. Real work: open a paper first, before you read, "
    "plan or start a helper: council_board(action=\"start\", project=<folder under projects/>, topic=<one plain "
    "sentence>, session_id=<yours>). Before waiting for the owner's answer: action=\"ask\". Done: action=\"finish\" "
    "with a title, one plain sentence and proofs, pictures the owner will see (`council board proof FILE` "
    "prints the id); nothing to see: say how to check it. New plan or stage: action=\"project\"."
)
BOARD_NO_PAPER = (
    "Your work is not on the owner's board. If this finished a piece of work, open a paper with "
    "council_board(action=\"start\", ...) and close it with action=\"finish\": a title, one plain sentence and a "
    "proof picture of what the owner will see (`council board proof FILE` prints its id)."
)
BOARD_OPEN_PAPER = (
    "Your paper on the owner's board is still open. If the work is done, close it with "
    "council_board(action=\"finish\"): a title, one plain sentence and a proof picture of what the owner will see "
    "(`council board proof FILE` prints its id). If you wait for the owner, use action=\"ask\"."
)


def board_actions(transcript: str) -> list[str]:
    """The `action` of every council_board call in a session record, in order."""
    out: list[str] = []
    try:
        with open(transcript, encoding="utf-8") as fh:
            for line in fh:
                if "council_board" not in line:
                    continue
                try:
                    entry = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if not isinstance(entry, dict):
                    continue
                for name, args, _ in calls_of(entry):
                    if not name.endswith("council_board"):
                        continue
                    if isinstance(args, str):
                        try:
                            args = json.loads(args)
                        except json.JSONDecodeError:
                            continue
                    if isinstance(args, dict) and isinstance(args.get("action"), str):
                        out.append(args["action"])
    except OSError:
        pass
    return out


# Pano, the live project board. The hook sends only what a work signal may carry: a short session id, the host,
# the model family and one kind of work. Nothing typed, run or opened ever leaves. This file is copied alone to
# ~/.council/hook.py, so the constants below are copies of council.board's, kept equal by a test.
BOARD_KINDS = ("think", "read", "search", "write", "run", "test", "draw", "delegate", "stopped")
BOARD_HOSTS = ("claude-code", "antigravity", "openbot", "duet", "claude-app", "other")
BOARD_FAMILIES = ("claude", "gemini", "other")
BEAT = 20  # seconds between signals while the kind stays the same
BOARD_TIMEOUT = 3.0  # seconds a signal may take; it is sent in the background, so nobody waits for it
BOARD_ARG = "board"  # `hook.py board`: the entry that sends signals
SEND_ARG = "board-send"  # `hook.py board-send`: the detached child that sends one signal for Antigravity

_CLAUDE_NAMES = ("claude", "opus", "sonnet", "haiku", "fable", "mythos")
_SEGMENTS = re.compile(r"&&|\|\||[;|&\n]")
_ASSIGN = re.compile(r"[A-Za-z_][A-Za-z0-9_]*=")
_WRAPPERS = ("sudo", "time", "env", "nice", "exec", "command")
_RUN_PREFIX = ("uv", "poetry", "pipenv")  # followed by `run`
_RUN_ALONE = ("npx", "bunx")
_PYTHONS = re.compile(r"python[0-9.]*|py")
_RUNNERS = ("pytest", "py.test", "tox", "nox", "jest", "vitest", "mocha", "playwright", "unittest")
_TOOLS_WITH_TEST = ("npm", "pnpm", "yarn", "bun", "go", "cargo", "swift", "dotnet", "deno", "mvn", "gradle",
                    "gradlew", "make", "xcodebuild")
_WORKER_PROGRAMS = ("agy", "gemini")

_KIND_BY_TOOL = {
    **dict.fromkeys(("Read", "NotebookRead", "WebFetch", "BashOutput", "TaskOutput", "LS"), "read"),
    **dict.fromkeys(("Grep", "Glob", "WebSearch", "ToolSearch"), "search"),
    **dict.fromkeys(("Edit", "Write", "MultiEdit", "NotebookEdit"), "write"),
    **dict.fromkeys(("Agent", "Task"), "delegate"),
    **dict.fromkeys(("TodoWrite", "ExitPlanMode", "EnterPlanMode"), "think"),
}
_KIND_BY_MCP = {"start_session": "delegate", **dict.fromkeys(("update_plan", "wrap_up", "mark_chapter"), "think")}
# Checked in this order against the part of an MCP tool name after its last `__`.
_MCP_WORDS = (
    ("draw", ("image", "draw", "diagram", "chart", "canvas", "widget")),
    ("search", ("search", "find", "query")),
    ("read", ("read", "get", "list", "fetch", "view", "context", "open")),
    ("write", ("write", "edit", "create", "update", "upload", "publish", "delete", "log", "session", "rule",
               "skill", "save", "set")),
)


def board_on(cfg: object) -> bool:
    """The board is on for this computer only when the client config says exactly "on"."""
    return isinstance(cfg, dict) and cfg.get("board") == "on"


def model_family(model: object) -> str:
    """The family a model name belongs to; the server uses the same rule."""
    name = model.lower() if isinstance(model, str) else ""
    if any(word in name for word in _CLAUDE_NAMES):
        return "claude"
    return "gemini" if "gemini" in name else "other"


def _base(word: str) -> str:
    """A program's name without its folder or `.exe`."""
    name = re.split(r"[\\/]", word)[-1].lower()
    return name[:-4] if name.endswith(".exe") else name


def _words(segment: str) -> tuple[dict, list[str]]:
    """The environment a command segment sets and its words, with wrappers and runner prefixes peeled off."""
    try:
        words = shlex.split(segment)
    except ValueError:  # an unfinished quote: plain words are still enough to tell
        words = segment.split()
    env: dict = {}
    while words:
        first, base = words[0], _base(words[0])
        if _ASSIGN.match(first):
            name, _, value = first.partition("=")
            env[name] = value
            words = words[1:]
        elif base in _WRAPPERS:
            words = words[1:]
        elif (base in _RUN_PREFIX and words[1:2] == ["run"]) or (base == "pnpm" and words[1:2] == ["exec"]) \
                or (_PYTHONS.fullmatch(base) and words[1:2] == ["-m"]):
            words = words[2:]
        elif base in _RUN_ALONE:
            words = words[1:]
        else:
            break
    return env, words


def _segments(command: str) -> list[tuple[dict, list[str]]]:
    return [_words(part) for part in _SEGMENTS.split(command if isinstance(command, str) else "")]


def _tests(words: list[str]) -> bool:
    if not words:
        return False
    base = _base(words[0])
    if base in _RUNNERS:
        return True
    if base in _TOOLS_WITH_TEST:
        return "test" in words[1:3]
    return base == "node" and "--test" in words[1:3]


def shell_kind(command: str) -> str:
    """"test" when any part of a shell command runs a test runner, else "run"."""
    return "test" if any(_tests(words) for _, words in _segments(command)) else "run"


def worker_runs(command: str) -> int:
    """How many parts of a shell command launch a worker: `COUNCIL_WORKER=1` before agy or gemini, or `council delegate`."""
    count = 0
    for env, words in _segments(command):
        if not words:
            continue
        base = _base(words[0])
        if (base in _WORKER_PROGRAMS and env.get("COUNCIL_WORKER") == "1") or (base == "council" and words[1:2] == ["delegate"]):
            count += 1
    return count


def tool_kind(tool: str, tool_input: object) -> str | None:
    """The kind of work a Claude Code tool call is; None means send nothing (the board tool, a question to the owner)."""
    if not isinstance(tool, str) or tool.endswith("council_board") or tool == "AskUserQuestion":
        return None
    if tool in ("Bash", "PowerShell"):
        command = tool_input.get("command") if isinstance(tool_input, dict) else ""
        command = command if isinstance(command, str) else ""
        return "delegate" if worker_runs(command) else shell_kind(command)
    if tool in _KIND_BY_TOOL:
        return _KIND_BY_TOOL[tool]
    if "__" in tool:
        part = tool.rsplit("__", 1)[-1].lower()
        if part in _KIND_BY_MCP:
            return _KIND_BY_MCP[part]
        for kind, words in _MCP_WORDS:
            if any(word in part for word in words):
                return kind
    return "run"


def board_host(antigravity: bool) -> str:
    """The program the session runs in: OpenBot when its marker is set, else by which hook called."""
    if os.environ.get(HOST_ENV):
        return "openbot"
    return "antigravity" if antigravity else "claude-code"


def signal_body(session_id: str, host: str, family: str, kind: str, helper: dict | None = None) -> dict:
    """What one signal says. No command, file name, prompt or path is ever part of it."""
    body = {"session": session_id.strip()[:8], "host": host, "family": family, "kind": kind}
    if helper:
        body["helper"] = helper
    return body


def post_signal(cfg: dict, body: dict, timeout: float = BOARD_TIMEOUT) -> None:
    """Send one signal. Whatever goes wrong (no network, no token, a 404 from a server without the board), nothing is raised."""
    try:
        req = urllib.request.Request(
            cfg["url"].rstrip("/") + "/api/board/signal",
            data=json.dumps(body).encode(),
            headers={"Authorization": f"Bearer {token_of(cfg)}", "Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=timeout, context=ssl_context()) as r:
            r.read()
    except Exception:
        pass


def _board_file(session_id: str) -> Path:
    return STATE / f"{session_id[:16]}.board"


def board_state(session_id: str) -> dict:
    """What was last sent for a session: {"kind", "at", "family"}; {} when there is nothing or it cannot be read."""
    try:
        state = json.loads(_board_file(session_id).read_text(encoding="utf-8"))
        return state if isinstance(state, dict) else {}
    except Exception:
        return {}


def keep_board_state(session_id: str, state: dict) -> None:
    try:
        STATE.mkdir(parents=True, exist_ok=True)
        _board_file(session_id).write_text(json.dumps(state), encoding="utf-8")
    except Exception:
        pass


def _foreground_workers(event: dict) -> int:
    """How many Gemini workers a foreground shell call launches (a background call's end cannot be seen)."""
    tool_input = event.get("tool_input")
    if event.get("tool_name") not in ("Bash", "PowerShell") or not isinstance(tool_input, dict) \
            or tool_input.get("run_in_background"):
        return 0
    command = tool_input.get("command")
    return worker_runs(command) if isinstance(command, str) else 0


def _helper(ident: object, family: str, state: str) -> dict | None:
    """A helper's start or end; None when there is no id to tell it by. The id is clipped to 64 characters."""
    ident = str(ident or "").strip()
    return {"id": ident[:64], "family": family, "state": state} if ident else None


def _worker_id(tool_use: str, i: int) -> str:
    """A worker's helper id: the tool use id clipped first, then `:i`, so the suffix is never cut (64 at most)."""
    suffix = f":{i}"
    return tool_use[:64 - len(suffix)] + suffix


def _beat_due(state: dict, now: float) -> bool:
    """Whether BEAT seconds have passed since the last signal sent for a session."""
    last_at = state.get("at", float("-inf"))
    return not isinstance(last_at, (int, float)) or now - last_at >= BEAT


def board_event(event: dict, send=post_signal, now: float | None = None) -> None:
    """One Claude Code event, as a signal when it is worth one: on a change of kind, as a heartbeat after BEAT
    seconds, and always for the owner's message, the stop and a helper's start and end."""
    cfg = load_config()
    sid = str(event.get("session_id", "")).strip()
    if not board_on(cfg) or not sid or worker(event):
        return
    now = time.time() if now is None else now
    state = board_state(sid)
    name = event.get("hook_event_name", "")
    family = state.get("family") if isinstance(state.get("family"), str) else ""
    if not family:
        found = model_family(main_model(str(event.get("transcript_path", ""))))
        family = "" if found == "other" else found
    host = board_host(False)
    last_kind = state.get("kind", "")
    beat = _beat_due(state, now)
    agent = str(event.get("agent_id") or "").strip()  # only blanks counts as none
    tool_use = str(event.get("tool_use_id") or "").strip()
    sends: list[tuple[str, dict | None]] = []  # (kind, helper)
    if name == "UserPromptSubmit":
        sends.append(("think", None))
    elif name == "Stop":
        sends.append(("stopped", None))
    elif name == "SubagentStart" and agent:
        sends.append(("delegate", _helper(agent, "claude", "start")))
    elif name == "SubagentStop" and agent:
        sends.append(("", _helper(agent, "claude", "end")))
    elif name == "PreToolUse" and agent:
        if beat:
            sends.append(("", None))
    elif name == "PreToolUse":
        kind = tool_kind(event.get("tool_name"), event.get("tool_input"))
        if kind is not None and (kind != last_kind or beat):
            sends.append((kind, None))
        if kind is not None and tool_use:
            sends += [("delegate", _helper(_worker_id(tool_use, i), "gemini", "start"))
                      for i in range(_foreground_workers(event))]
    elif name == "PostToolUse" and tool_use:
        sends += [("", _helper(_worker_id(tool_use, i), "gemini", "end"))
                  for i in range(_foreground_workers(event))]
    for kind, helper in sends:
        send(cfg, signal_body(sid, host, family, kind, helper))
        if kind:
            last_kind = kind
    if sends:
        keep_board_state(sid, {"kind": last_kind, "at": now, "family": family})


def send_later(body: dict) -> None:
    """Hand one signal to a detached child (`hook.py board-send`) and go on: Antigravity's hooks are synchronous."""
    try:
        extra: dict = {"creationflags": 0x00000008 | 0x00000200 | 0x08000000} if os.name == "nt" \
            else {"start_new_session": True}
        subprocess.Popen([sys.executable, __file__, SEND_ARG, json.dumps(body)], stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True, **extra)
    except Exception:
        pass


def board_turn(event: dict, first: bool, later=None, now: float | None = None) -> None:
    """One Antigravity event as a signal: `think` when a turn opens, a heartbeat while it goes on, `stopped` at the end."""
    try:
        cfg = load_config()
    except Exception:
        return
    sid = str(event.get("conversationId") or "").strip()
    name = event.get("hookEventName", "")
    if not board_on(cfg) or not sid or name not in ("PreInvocation", "Stop") or worker(event):
        return
    now = time.time() if now is None else now
    state = board_state(sid)
    if name == "Stop":
        kind = "stopped"
    elif first:
        kind = "think"
    elif _beat_due(state, now):
        kind = ""
    else:
        return
    found = model_family(event.get("modelName"))
    family = "gemini" if found == "other" else found
    (later or send_later)(signal_body(sid, board_host(True), family, kind))
    last_kind = kind or (state.get("kind") if isinstance(state.get("kind"), str) else "")
    keep_board_state(sid, {"kind": last_kind, "at": now, "family": family})


def board_main(argv: list[str]) -> int:
    """The `board` and `board-send` entries: print nothing, fail nothing, always 0."""
    try:
        if argv[0] == SEND_ARG:
            cfg = load_config()
            if board_on(cfg):
                post_signal(cfg, json.loads(argv[1]))
        elif argv[0] == BOARD_ARG:
            event = json.loads(sys.stdin.buffer.read().decode("utf-8"))
            if isinstance(event, dict):
                board_event(event)
    except Exception:
        pass
    return 0


# ---------- Antigravity (Gemini) ----------
# Its hooks live in `.agents/hooks.json`, name their events and fields differently (camelCase) and read
# another answer. The memory's part is the same; only the two ends are translated here.
#   SessionStart   -> the start context, as a system message
#   PreInvocation  -> runs before every model call; the first of a turn is the user's message
#   Stop           -> the "record your work" and review questions, by asking the agent to continue
USER_REQUEST = re.compile(r"<USER_REQUEST>\s*(.*?)\s*</USER_REQUEST>", re.S)


def inject(text: str) -> None:
    print(json.dumps({"injectSteps": [{"systemMessage": {"systemMessage": text}}]}))


def new_turn(sid: str, event: dict) -> bool:
    """Whether this model call opens a turn. The call number says so; where it does not start over with a
    turn, a message that differs from the last one answered says so too."""
    words = str(event.get("lastUserInput", ""))
    mark = f"{len(words)}:{hash_of(words)}"
    seen = STATE / f"{sid[:16] or 'unknown'}.turn"
    try:
        before = seen.read_text(encoding="utf-8")
    except OSError:
        before = ""
    first = event.get("invocationNum") in (0, None) or before != mark
    if first and before != mark:
        try:
            STATE.mkdir(parents=True, exist_ok=True)
            seen.write_text(mark, encoding="utf-8")
        except OSError:
            pass
    return first


def hash_of(text: str) -> str:
    import hashlib

    return hashlib.sha256(text.encode("utf-8", "replace")).hexdigest()[:16]


def _board_turn_safely(event: dict, first: bool) -> None:
    try:
        board_turn(event, first)
    except Exception:
        pass


def antigravity(event: dict) -> int:
    name = event.get("hookEventName", "")
    sid = str(event.get("conversationId", ""))
    if name == "SessionStart":
        # the model tiers of the delegation note are Claude's; here the note would only mislead
        inject(context_for("SessionStart", sid, "", delegation=False, host=True))
    elif name == "PreInvocation":
        first = new_turn(sid, event)
        if first:
            words = str(event.get("lastUserInput", ""))
            found = USER_REQUEST.search(words)
            inject(context_for("UserPromptSubmit", sid, found.group(1) if found else words))
        else:
            print("{}")
        _board_turn_safely(event, first)
    elif name == "Stop" and event.get("terminationReason", "NO_TOOL_CALL") == "NO_TOOL_CALL":
        said = []
        stop_check({"stop_hook_active": bool(event.get("continuationActive")), "session_id": sid,
                    "transcript_path": str(event.get("transcriptPath", ""))}, server_session, reply=said.append)
        print(json.dumps({"decision": "continue", "reason": said[0]} if said else {}))
    else:
        print("{}")
    if name == "Stop":
        _board_turn_safely(event, False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
