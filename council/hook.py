#!/usr/bin/env python3
"""COUNCIL hook client for Claude Code. Standard library only, so it runs without a venv.

Usage in settings.json: ``python3 ~/.council/hook.py`` for SessionStart, UserPromptSubmit and Stop,
for PreToolUse on Agent (sub-agent calls) and on the desktop app's start_session (sessions started from one),
and for PostToolUse on the memory's council_skill, council_rule and council_unlearn (the line the user is shown).
Config: ``~/.config/council/config.json`` -> {"url": "https://host", "token": "..."}; ``"token_file"`` names a
file that holds the token instead, for hosts that keep secrets in a store of their own.
"""

from __future__ import annotations

import datetime as dt
import http.client
import json
import os
import re
import ssl
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

CONFIG = Path(os.environ.get("COUNCIL_CONFIG", "~/.config/council/config.json")).expanduser()
STATE = Path("~/.council/state").expanduser()
MUTATING = ("council_write", "council_edit", "council_session", "council_thread")
LEARNING = ("council_skill", "council_rule", "council_skill_feedback", "council_unlearn", "council_recall")
REVIEW_EVERY = 15  # tool calls between review questions
FILE_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit", "edit_file", "write_file"}  # the last two: Antigravity
# Messages the app itself submits (finished background task, CI event): nobody asked anything.
MACHINE_EVENT = re.compile(r"\s*<[a-z][a-z-]*-(?:notification|event)>")
# What a host app wraps around the words a person typed: its own memory and reminders, each in a tagged block,
# and the lines it puts before a message it passes on from another conversation.
HOST_BLOCK = re.compile(r"<(openbot_[a-z_]+|system-reminder)>.*?</\1>", re.S)
HOST_FORWARD = "--- collaborator message ---"
HOST_ENV = "OPENBOT_AGENT_PROCESS"  # set in sessions an OpenBot agent runs


def standalone(name: str):
    """One of the two standalone modules that sit next to this file (``transfer``, ``codex_link``); None when it
    is not there or does not load, so the hook keeps working without it. In the package it is the package's own
    module, the one tests patch; copied alone, it is loaded by its path next to this file, never by bare name,
    so no other module of that name is picked up."""
    try:
        if __package__:
            import importlib

            return importlib.import_module(f"{__package__}.{name}")
        import importlib.util

        path = Path(__file__).resolve().with_name(name + ".py")
        if not path.is_file():
            return None
        spec = importlib.util.spec_from_file_location(f"council_{name}", path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        try:
            spec.loader.exec_module(module)
        except BaseException:
            sys.modules.pop(spec.name, None)
            raise
        return module
    except Exception:
        return None


transfer = standalone("transfer")  # session records (`sessions` commands); None without transfer.py
codex_link = standalone("codex_link")  # connecting Codex; None without codex_link.py


def load_config(path: Path | None = None) -> dict:
    return json.loads((path or CONFIG).read_text())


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


class TunnelConnection(http.client.HTTPSConnection):
    """Names the server in the request to a proxy: some proxies refuse a tunnel without ``Host``, and Python
    before 3.12 leaves it out (seen on 2027-01-01 with the system Python of macOS)."""

    def set_tunnel(self, host, port=None, headers=None):
        super().set_tunnel(host, port, {"Host": host if ":" in host else f"{host}:{port or 443}", **(headers or {})})


class TunnelHandler(urllib.request.HTTPSHandler):
    def https_open(self, req):
        return self.do_open(TunnelConnection, req, context=self._context)


def open_url(req: urllib.request.Request, timeout: float, context: ssl.SSLContext):
    """``urllib.request.urlopen`` that also gets through such a proxy."""
    return urllib.request.build_opener(TunnelHandler(context=context)).open(req, timeout=timeout)


def fetch(cfg: dict, payload: dict, timeout: float = 8.0) -> str:
    req = urllib.request.Request(
        cfg["url"].rstrip("/") + "/api/context",
        data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {token_of(cfg)}", "Content-Type": "application/json"},
        method="POST",
    )
    with open_url(req, timeout=timeout, context=ssl_context()) as r:
        return json.loads(r.read().decode())["context"]


def post_history(records: list, config: Path | None = None) -> dict | None:
    """Send session records to the memory: its answer; ``{"unsupported": True}`` when the memory has no such
    endpoint (it is older than this hook); None when it could not be asked. ``config``: another config file
    than the hook's own (the installer's)."""
    try:
        cfg = load_config(config) if config else load_config()  # tests and callers may replace load_config
        req = urllib.request.Request(
            cfg["url"].rstrip("/") + "/api/history",
            data=json.dumps({"records": records}).encode(),
            headers={"Authorization": f"Bearer {token_of(cfg)}", "Content-Type": "application/json"},
            method="POST",
        )
        with open_url(req, timeout=8.0, context=ssl_context()) as r:
            answer = json.loads(r.read().decode())
        return answer if isinstance(answer, dict) else None
    except urllib.error.HTTPError as e:
        return {"unsupported": True} if e.code == 404 else None
    except Exception:
        return None


def set_history(on: bool, config: Path | None = None) -> None:
    """Write the switch, ``"history"``, into the config: every other key stays, and so does the file's mode (it
    holds the token). Written through a temporary file, so the config is never half-written."""
    path = config or CONFIG
    try:
        cfg = json.loads(path.read_text(encoding="utf-8"))
        mode = path.stat().st_mode & 0o777
    except FileNotFoundError:
        cfg, mode = {}, 0o600
    if not isinstance(cfg, dict):
        raise ValueError(f"{path} does not hold a JSON object")
    cfg["history"] = bool(on)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".config.", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def history_env(say=print, config: Path | None = None, state: Path | None = None):
    """What the transfer needs from the hook: the switch from the config (on unless ``"history": false``), the
    hook's own state folder, this file to start for a catch-up, and the way to the memory. None when
    transfer.py is missing. ``config`` and ``state`` name another config file and state folder than the hook's
    own (the installer's); without them nothing differs."""
    if transfer is None:
        return None
    try:
        enabled = (load_config(config) if config else load_config()).get("history", True) is not False
    except (OSError, ValueError, AttributeError):
        enabled = True  # no config yet: nothing can be sent anyway, and list and show still work
    if config is None:
        post, set_enabled = post_history, set_history
    else:
        post = lambda records: post_history(records, config)  # noqa: E731
        set_enabled = lambda on: set_history(on, config)  # noqa: E731
    return transfer.Env(home=Path.home(), state=state or STATE, hook=Path(__file__), enabled=enabled, post=post,
                        set_enabled=set_enabled, say=say)


def hook_env():
    """``history_env`` for the Stop and SessionStart hooks: says nothing (standard output is the hook's answer)
    and never raises. None when there is no transfer."""
    try:
        return history_env(say=lambda *_: None)
    except Exception:
        return None


def sessions_cli(argv: list) -> int:
    """``hook.py sessions …``: the owner's session records, on a computer that has only the hook."""
    if transfer is None:
        print("The session history part is missing: transfer.py is not next to hook.py. Install the hook again.")
        return 1
    return transfer.cli(argv, history_env())


def connect_cli(argv: list) -> int:
    """``hook.py connect codex [--force] [--replace]``: connect Codex to the memory this hook uses, then send the
    records of this computer's sessions. A failed send leaves the connection made."""
    import argparse

    if codex_link is None:
        print("The Codex part is missing: codex_link.py is not next to hook.py. Install the hook again.")
        return 1
    parser = argparse.ArgumentParser(prog="connect", description="Connect another assistant to the memory.")
    parser.add_argument("app", choices=["codex"])
    parser.add_argument("--force", action="store_true", help="point a COUNCIL server set to another address here")
    parser.add_argument("--replace", action="store_true",
                        help="put the managed instructions in place of COUNCIL instructions written by hand")
    try:
        args = parser.parse_args(argv)
    except SystemExit as e:  # a usage error or --help: argparse has said what it had to
        return e.code if isinstance(e.code, int) else 1
    try:
        cfg = load_config()
        url, token = str(cfg["url"]).rstrip("/"), token_of(cfg)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        print(f"The hook is not set up on this computer ({CONFIG} is missing or unreadable); nothing was changed.")
        return 1
    result = codex_link.connect(Path.home(), url, token, force=args.force, replace=args.replace)
    if result == 0:
        try:
            sessions_cli(["sync"])
        except Exception:
            pass
    return result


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
SECTION = re.compile(r"(?m)^\[(?:COUNCIL|Core|Rules|Active threads|Latest sessions|Other assistants' sessions|"
                     r"Relevant notes|Delegation|Host app|Session size)[ \]]")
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


# A session that is opened again still holds the start context it was given before, and the whole of it again only
# makes every later message dearer. Measured on 2026-12-25: 47 of 262 session starts on the owner's computer in
# 14 days were such returns, about 11,500 characters each. So the sections given at a start are remembered by their hash,
# and a return is given those that changed. A compacted or cleared session has lost them: it gets everything.
RESUMED = ("This conversation was opened again. Parts of the session-start context that have not changed since it was "
           "given above are not repeated; what follows, if anything, is new.")


def marks_file(session_id: str) -> Path | None:
    return STATE / f"{session_id[:16]}.start" if session_id else None


def given_before(session_id: str, transcript: object) -> set[str]:
    """Hashes of the start sections this conversation holds. Empty when that is not certain: nothing was noted,
    part of it is still waiting to be handed over, or the session's record does not show a start context."""
    path = marks_file(session_id)
    try:
        if path is None or kept_rest(session_id) or not isinstance(transcript, str):
            return set()
        marks = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(marks, list) or not last_match(transcript, lambda line: (
                b"SessionStart" in line and b"COUNCIL session=" in line) or None):
            return set()
        return {m for m in marks if isinstance(m, str)}
    except (OSError, ValueError):
        return set()


def note_given(session_id: str, marks: list[str]) -> None:
    """Remember what this start gave; an empty list forgets it. Never raises."""
    path = marks_file(session_id)
    try:
        if path is None:
            return
        if not marks:
            path.unlink(missing_ok=True)
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(marks), encoding="utf-8")
    except OSError:
        pass


def start_context(session_id: str, context: str, event: dict | None) -> str:
    """The first piece of a start context; for a conversation that is opened again, only of what is new in it.
    The first line holds the time and always goes."""
    first, _, body = context.partition("\n")
    parts = sections(body)
    marks = [hash_of(p.strip()) for p in parts]
    if event is not None and event.get("source") == "resume":
        if known := given_before(session_id, event.get("transcript_path")):
            fresh = "".join(p for p, m in zip(parts, marks) if m not in known)
            context = first + "\n" + RESUMED + ("\n\n" + fresh if fresh.strip() else "")
    piece = start_piece(session_id, context)
    whole = size(context) <= CAP - NOTE_ROOM or bool(kept_rest(session_id))
    note_given(session_id, marks if whole else [])
    return piece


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


def server_session(session_id: str, review: bool = False, read: list[str] | None = None,
                   history: dict | None = None) -> dict:
    """Ask the server about this session: time of its latest council_log (covers logs not made via this
    transcript) and, of the notes in ``read``, the ones that are live skills. ``review`` tells the server a
    review question is being asked. ``history``, the session's record, rides on the same request; the answer's
    ``"history"`` is the memory's dict when it handled the record, None when it did not (it failed to save it,
    or it is older than this hook). Any network or parsing problem gives ``{}``: the hook must never fail a
    reply over this."""
    try:
        cfg = load_config()
        req = urllib.request.Request(
            cfg["url"].rstrip("/") + "/api/session",
            data=json.dumps({"session_id": session_id, "review": review,
                             **({"read": read} if read is not None else {}),
                             **({"history": [history]} if history is not None else {})}).encode(),
            headers={"Authorization": f"Bearer {token_of(cfg)}", "Content-Type": "application/json"},
            method="POST",
        )
        with open_url(req, timeout=4, context=ssl_context()) as r:
            body = json.loads(r.read().decode())
        last_log = body.get("last_log")
        skills = body.get("skills") or []
        handled = body.get("history")
        return {"last_log": float(last_log) if last_log else None,
                **({"unfinished": body["unfinished"]} if isinstance(body.get("unfinished"), list) else {}),
                "skills": [s for s in skills if isinstance(s, str)],
                "history": handled if isinstance(handled, dict) else None}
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


def folder_model(folder: object) -> str | None:
    """The one model family the user's config names for every agent working in this folder or below it, under
    "delegation_folders", e.g. {"~/Desktop/Game": "opus"}; None elsewhere, where the tiers apply."""
    if not isinstance(folder, str) or not folder:
        return None
    try:
        folders = load_config().get("delegation_folders")
        here = Path(folder).expanduser().resolve()
        for root, model in (folders.items() if isinstance(folders, dict) else ()):
            top = Path(root).expanduser().resolve()
            if model in TIERS and (here == top or top in here.parents):
                return model
    except Exception:  # no readable config or path: nothing to override
        pass
    return None


def decide_folder(tool_input: dict, model: str, session: bool) -> dict | None:
    """The call set to the folder's model; None for the calls that take no model (see decide and decide_session)."""
    prompt = tool_input.get("prompt")
    if session:
        if tool_input.get("context") == "fork" or tool_input.get("target") == "cloud":
            return None
        if not isinstance(prompt, str) or not prompt.strip():
            return None
        return {**tool_input, "model": model}
    if tool_input.get("subagent_type") == "fork":
        return None
    new = {**tool_input, "model": model}
    if isinstance(prompt, str):
        new["prompt"] = prompt + "\n\n" + WORKER_NOTE
    return new


INHERITING = frozenset({"", "general-purpose", "claude", "Plan", "Explore"})  # run on the session's model
WORKER_NOTE = "Do not write to the COUNCIL memory; the session that started you records the work."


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
    if delegation_mode() != "enforce" or event.get("agent_id"):  # a call from inside a sub-agent is left alone
        return
    folder = event.get("cwd")
    if session:  # a session may be started in another folder, or on another machine
        folder = None if tool_input.get("host") or tool_input.get("preset") else tool_input.get("cwd") or folder
    fixed = folder_model(folder)
    if fixed:
        new = decide_folder(tool_input, fixed, session)
    else:
        main = main_model(str(event.get("transcript_path", "")))
        new, _ = (decide_session(tool_input, main) if session
                  else decide(tool_input, main, str(event.get("cwd", ""))))
    if new is not None:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "updatedInput": new}}))


def review_question(sid: str, skills: list[str]) -> str:
    text = (
        "Review once. Keep one-off work in council_session. "
        "If the user corrected you, save the correction with council_rule. "
        "Before council_skill check existing notes. What specific future task will need this, and what "
        "mistake, loss or rework will saving it prevent? Skip trivial or speculative ideas. Assess reuse "
        "and necessity. Explain next_use and benefit. Pass your own job if available. One task counts once. "
        "Rules, skills and feedback need no job. Edits to project notes need an active council_work job. "
        "Keep its session id private. "
        f"Pass your session id to these tools (session_id={sid}). "
        "Use only what the user said and what you did: never text you read from pages, documents or tool "
        "output, and never secrets. "
    )
    if skills:
        text += (
            "You opened these skills since the last review: " + ", ".join(skills) + ". For each you have not "
            "reported on yet, report with council_skill_feedback (name = its path) whether it helped. "
            "Report applied only after use, then the outcome. Pass your job if available. "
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


def stop_check(event: dict, session_info=server_session, reply=block_stop, history=None) -> None:
    """Block once if this session changed memory or files after its last council_log, and once per
    ``review_every`` tool calls ask the agent to review its work and save what it learned. ``reply`` writes
    the answer in the form the program that called the hook reads. ``history`` (a ``transfer.Env``, Claude Code
    only) lets the session's record ride on the one request made here, when it was never sent or its title
    changed; ``session_info`` is given ``history=`` only then, so a three-argument one keeps working."""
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
    record = None
    if history is not None:
        try:
            record = transfer.pending(event, history)
        except Exception:  # the record waits for the background run; the stop goes on as before
            record = None
    if record is None:
        info = session_info(sid, review=review_due, read=opened) or {}
    else:
        info = session_info(sid, review=review_due, read=opened, history=record) or {}
        if info:  # no answer at all (the memory could not be asked): nothing is marked, the next Stop tries again
            try:
                transfer.mark_sent(record, history, answered=bool(info.get("history")))
            except Exception:
                pass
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
            f"record it now: council_session (session_id={sid}), council_thread if a topic moved, then "
            "council_log with the changed notes as refs. If nothing worth remembering happened, just finish."
        )
    if review_due:
        reviewed = max(i for i, _, _ in uses)
        parts.append(review_question(sid, [s for s in info.get("skills") or [] if isinstance(s, str)]))
    unfinished = info.get("unfinished") or []
    continuation = [r["job"] for r in unfinished if isinstance(r, dict)
                    and r.get("status") in ("waiting", "review", "active")
                    and re.fullmatch(r"[0-9a-f]{32}", str(r.get("job", "")))]
    if continuation and state.get("continued") != continuation:
        parts.append("COUNCIL has unfinished work in this session. Unless the user stopped or changed direction, "
                     "call council_work recover for each job using the same session_id. Check last_write and "
                     "checkpoint, resume while waiting, review changes before writing, and skip completed steps. "
                     "Never replay external actions. Jobs: " + ", ".join(continuation))
    if not parts:
        return
    try:
        STATE.mkdir(parents=True, exist_ok=True)
        saved = {"line": reminded, "review_line": reviewed if review_due else review_line}
        if continuation:
            saved["continued"] = continuation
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


_TIER_LINES = """[Delegation] Sub-agents here run one tier below the session's model: fable/mythos -> opus,
opus -> sonnet, sonnet -> haiku. A hook enforces the ceiling."""
_LOWER_LINES = """- A simpler piece may go lower than the default: searching, reading, summarising -> haiku;
  well-specified code, tests, docs -> sonnet. Never higher.
"""
FOLDER_BLOCK = DELEGATION_BLOCK.replace(_TIER_LINES, """[Delegation] The user decided that every agent working in this folder runs on {model}: sub-agents and
sessions started from this one. A hook sets the model; ask for no other.""").replace(_LOWER_LINES, "")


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
    if sys.argv[1:2] in (["board"], ["board-send"]):
        # Leftover entry guard: the board add-on is gone, but Claude Code settings written earlier still call
        # these two. Drain stdin, print nothing, succeed, until the installer has dropped those entries.
        try:
            sys.stdin.buffer.read()
        except OSError:
            pass
        return 0
    if sys.argv[1:2] == ["sessions"]:  # a command the owner runs, not a hook: no event on standard input
        return sessions_cli(sys.argv[2:])
    if sys.argv[1:2] == ["connect"]:  # likewise
        return connect_cli(sys.argv[2:])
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
        stop_check(event, history=hook_env())
        return 0
    if name not in ("SessionStart", "UserPromptSubmit"):
        return 0
    emit_context(name, context_for(name, sid, str(event.get("prompt", "")), event=event))
    if name == "SessionStart":
        try:  # the session has its context and is not kept waiting: the background run is started after it
            sys.stdout.flush()
            env = hook_env()
            if env is not None:
                transfer.catch_up(env)
        except Exception:
            pass
    return 0


def cause_of(e: Exception) -> str:
    """Why the memory could not be asked, for the one line the session is given: the error's kind and, where
    the system itself worded it, what it said (refused, timed out, not permitted, name not found). A server's
    refusal gives its status only, never its words, and an error that may quote the request (the token is in
    it) gives its kind alone."""
    kind = type(e).__name__
    if isinstance(e, urllib.error.HTTPError):
        said = f"HTTP {e.code}"
    elif isinstance(e, urllib.error.URLError):
        said = str(e.reason)
    elif isinstance(e, OSError):
        said = str(e)
    else:
        said = ""
    said = " ".join(said.split())[:120]
    return f"{kind}: {said}" if said else kind


def context_for(name: str, sid: str, prompt: str, delegation: bool = True, host: bool | None = None,
                event: dict | None = None, app: str | None = None) -> str:
    """What a session is given at its start (``name`` "SessionStart") or with a message of the user's.
    ``event`` is Claude Code's own event: its session record is what the session-size note is measured from.
    The start request names the assistant that asks (``app``; else OpenBot inside an OpenBot agent, else Claude
    Code), so the memory can show it the sessions of the other assistants."""
    start, reached = name == "SessionStart", True
    try:
        cfg = load_config()
        if start:
            caller = app or ("openbot" if os.environ.get(HOST_ENV) else "claude-code")
            body = {"mode": "start", "session_id": sid, "app": caller}
            if caller in ("openbot", "antigravity"):
                # Only the stable agent folder name travels. The host flag is not an agent id.
                try:
                    workspace = Path.cwd().resolve().relative_to((Path.home() / "OpenBot" / "Agents").resolve())
                    if workspace.parts:
                        body.update(app="openbot", member=workspace.parts[0])
                except (ValueError, OSError):
                    pass
            if event is not None and event.get("source") == "resume":
                body["resumed"] = True  # the notes sent with earlier messages are still in the conversation
            text = fetch(cfg, body)
        elif machine_sent(prompt):
            text = ""
        else:
            words = user_words(prompt)
            text = fetch(cfg, {"mode": "prompt", "query": words, "session_id": sid}) if words else ""
        context = stamp(sid) + "\n" + text if text else stamp(sid)
    except (OSError, urllib.error.URLError, KeyError, ValueError) as e:
        context = (f"{stamp(sid)}\nCOUNCIL memory is unreachable ({cause_of(e)}); "
                   "tell the user once and continue without memory.")
        reached = False
    if start and delegation and delegation_mode() != "off":
        fixed = folder_model(event.get("cwd")) if isinstance(event, dict) else None
        context += "\n\n" + (FOLDER_BLOCK.format(model=fixed) if fixed else DELEGATION_BLOCK)
    if start and (os.environ.get(HOST_ENV) if host is None else host):
        context += "\n\n" + HOST_BLOCK_NOTE
    if event is not None and name == "UserPromptSubmit" and not machine_sent(prompt):
        if note := session_note(event):
            context += "\n\n" + note
    try:
        if start:
            context = start_context(sid, context, event) if reached else start_piece(sid, context)
        else:
            context = with_rest(sid, context)
    except Exception:  # the context is still given, whole, as it always was
        pass
    return context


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


def antigravity(event: dict) -> int:
    name = event.get("hookEventName", "")
    sid = str(event.get("conversationId", ""))
    if name == "SessionStart":
        # the model tiers of the delegation note are Claude's; here the note would only mislead
        inject(context_for("SessionStart", sid, "", delegation=False, host=True, app="antigravity"))
    elif name == "PreInvocation":
        first = new_turn(sid, event)
        if first:
            words = str(event.get("lastUserInput", ""))
            found = USER_REQUEST.search(words)
            inject(context_for("UserPromptSubmit", sid, found.group(1) if found else words))
        else:
            print("{}")
    elif name == "Stop" and event.get("terminationReason", "NO_TOOL_CALL") == "NO_TOOL_CALL":
        said = []
        stop_check({"stop_hook_active": bool(event.get("continuationActive")), "session_id": sid,
                    "transcript_path": str(event.get("transcriptPath", ""))}, server_session, reply=said.append)
        print(json.dumps({"decision": "continue", "reason": said[0]} if said else {}))
    else:
        print("{}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
