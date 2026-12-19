"""Connecting Codex: the COUNCIL server in Codex's ``config.toml`` and a marked block of instructions in its
``AGENTS.md``.

Standalone, standard library only, Python 3.9+: it is copied next to ``hook.py`` and must work on a computer that
has only the hook. So it imports nothing from the package, and it reads no TOML library: both files belong to the
owner and are edited as text, line by line. Only COUNCIL's own lines change; every other byte (comments, order,
line endings) stays. A form of the file this module does not read is left alone and named.

The access key is written only into ``config.toml``, and only for a memory on this computer (the same key already
sits in the hook's own config here); that file is then set to mode 0600. It is never printed and never written to
``AGENTS.md``.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import tempfile
from pathlib import Path
from typing import Callable, NamedTuple, Optional

START = "<!-- COUNCIL:START (managed by COUNCIL; write outside these two lines) -->"
END = "<!-- COUNCIL:END -->"
TABLE_MARK = "# COUNCIL (added by connect codex; removed by uninstall)"
BACKUP = ".before-council"  # a copy of a file, made once, before its first change
SERVER = ["mcp_servers", "council"]
BLOCK = [
    START,
    "## COUNCIL memory",
    "COUNCIL is the user's long-term memory, shared with their other assistants.",
    "- At the start of every conversation, before you answer, call `council_context` with `app=\"codex\"` and the"
    " user's first message as `query`.",
    "- Its answer lists recent sessions held in other assistants. To continue one, run the command its record names"
    " on this computer and read what it prints.",
    "- When a meaningful piece of work ends: `council_session`, update the matching thread in `threads.md`, then"
    " `council_log` last with `agent=\"Codex\"`.",
    END,
]


def codex_home(home: Path) -> Optional[Path]:
    """Codex's folder: ``$CODEX_HOME`` if set, else ``home/.codex``; None when it does not exist."""
    folder = Path(os.environ["CODEX_HOME"]).expanduser() if os.environ.get("CODEX_HOME") else home / ".codex"
    return folder if folder.is_dir() else None


def is_local(url: str) -> bool:
    return url.startswith(("http://127.0.0.1", "http://localhost"))


# --- reading config.toml as lines --------------------------------------------------------------------------------

def _lines(text: str) -> list:
    """The lines of ``text``, each with its own line end; joined they give ``text`` back byte for byte."""
    parts = text.split("\n")
    lines = [part + "\n" for part in parts[:-1]]
    if parts[-1]:
        lines.append(parts[-1])
    return lines


def _content(line: str) -> str:
    return line.rstrip("\r\n")


BOM = "\ufeff"  # a UTF-8 byte order mark some editors put at the start of a file: kept, but never read as text


def _newline(text: str) -> str:
    return "\r\n" if "\r\n" in text else "\n"


_KEY_PART = re.compile(r"""\s*(?:([A-Za-z0-9_-]+)|"((?:[^"\\]|\\.)*)"|'([^']*)')\s*""")
_STRINGS = re.compile(r""""(?:[^"\\]|\\.)*"|'[^']*'""")
_ONE_LINE_STRING = re.compile(r"""\s*("(?:[^"\\]|\\.)*"|'[^']*')\s*(?:#.*)?$""")


def _key_path(text: str, pos: int = 0):
    """A dotted key starting at ``pos``: (its parts, whether any part was quoted, the position after it); None when
    no key stands there."""
    parts, quoted = [], False
    while True:
        m = _KEY_PART.match(text, pos)
        if not m or m.end() == pos:
            return None
        bare, basic, literal = m.groups()
        parts.append(bare if bare is not None else basic if basic is not None else literal)
        quoted = quoted or bare is None
        pos = m.end()
        if text[pos:pos + 1] != ".":
            return parts, quoted, pos
        pos += 1


class Line(NamedTuple):
    kind: str  # "header", "key" or "other" (empty, comment, or inside a value that spans lines)
    path: list  # a header's table, or the table a key line belongs to plus its key
    table: list  # the table the line belongs to
    quoted: bool  # a header written with a quoted part, or as an array of tables
    value: str  # the text after a key's ``=``
    inside: bool = False  # the line goes on a value that spans lines (a string in triple quotes, an array)


def _parse(lines: list) -> list:
    """What each line of a TOML text is, as far as this module needs to know. Values that span lines (strings in
    triple quotes, arrays) are followed so that their lines are never taken for headers or keys."""
    out, table, open_string, depth = [], [], None, 0
    for i, line in enumerate(lines):
        text = _content(line).lstrip(BOM) if i == 0 else _content(line)
        if open_string:
            close = text.find(open_string)
            if close >= 0:
                open_string = _opens(text[close + 3:])
            out.append(Line("other", [], table, False, "", True))
            continue
        if depth > 0:
            depth += _depth(text)
            out.append(Line("other", [], table, False, "", True))
            continue
        stripped = text.lstrip()
        if not stripped or stripped.startswith("#"):
            out.append(Line("other", [], table, False, ""))
        elif stripped.startswith("["):
            array = stripped.startswith("[[")
            found = _key_path(stripped, 2 if array else 1)
            table = found[0] if found else ["?"]
            out.append(Line("header", table, table, array or (found[1] if found else True), ""))
        else:
            found = _key_path(stripped)
            if not found or stripped[found[2]:found[2] + 1] != "=":
                out.append(Line("other", [], table, False, ""))
                continue
            value = stripped[found[2] + 1:]
            out.append(Line("key", table + found[0], table, found[1], value))
            open_string = _opens(value)
            if not open_string:
                depth = _depth(value)
    return out


_TOKENS = re.compile(r'"""' + r"|'''" + r"""|"(?:[^"\\]|\\.)*"|'[^']*'|#""")  # triple quotes first


def _opens(text: str) -> Optional[str]:
    """The triple quote that ``text`` leaves open (a multi-line string goes on below), else None. Quotes inside
    one-line strings and comments do not count."""
    pos = 0
    while True:
        m = _TOKENS.search(text, pos)
        if not m or m.group() == "#":
            return None
        if m.group() in ('"""', "'''"):
            close = text.find(m.group(), m.end())
            if close < 0:
                return m.group()
            pos = close + 3
        else:
            pos = m.end()


def _depth(text: str) -> int:
    """How many more brackets ``text`` opens than it closes, outside strings and comments."""
    bare = _STRINGS.sub("", text).split("#", 1)[0]
    return bare.count("[") - bare.count("]")


def _string_value(value: str) -> Optional[str]:
    """A string on one line, decoded; None for any other value."""
    m = _ONE_LINE_STRING.match(value)
    if not m:
        return None
    raw = m.group(1)
    if raw.startswith("'"):
        return raw[1:-1]
    try:
        return json.loads(raw)
    except ValueError:
        return raw[1:-1]


class Table(NamedTuple):
    url: Optional[str]  # None: no council server; "": one in a form this module does not read
    header: int = -1  # the index of the ``[mcp_servers.council]`` line
    end: int = -1  # the index after the table's last line
    url_line: int = -1


def _related(line: Line) -> bool:
    return line.path[:2] == SERVER


def _blocks_a_table(line: Line) -> bool:
    """``mcp_servers`` itself given as a value or as an array of tables: a ``[mcp_servers.council]`` table cannot be
    added beside it."""
    return (line.kind == "key" and line.path == SERVER[:1]) or (line.kind == "header" and line.quoted
                                                                 and line.path == SERVER[:1])


def _table(lines: list) -> Table:
    parsed = _parse(lines)
    related = tuple(i for i, line in enumerate(parsed) if line.kind != "other" and _related(line))
    if any(_blocks_a_table(line) for line in parsed):
        return Table("")
    if not related:
        return Table(None)
    headers = [i for i in related if parsed[i].kind == "header"]
    if len(headers) != 1 or parsed[headers[0]].path != SERVER or parsed[headers[0]].quoted:
        return Table("")
    header = headers[0]
    end = next((i for i in range(header + 1, len(parsed)) if parsed[i].kind == "header"), len(parsed))
    if any(not header <= i < end for i in related):
        return Table("")
    urls = [i for i in range(header + 1, end) if parsed[i].kind == "key" and parsed[i].path == SERVER + ["url"]]
    url = _string_value(parsed[urls[0]].value) if len(urls) == 1 else None
    if url is None:
        return Table("")
    return Table(url, header, end, urls[0])


def table_url(text: str) -> Optional[str]:
    """The ``url`` of ``[mcp_servers.council]``; "" when a council server is there in a form this module does not
    read; None when there is none."""
    return _table(_lines(text)).url


# --- the new texts -----------------------------------------------------------------------------------------------

def _quote(text: str) -> str:
    return json.dumps(text, ensure_ascii=False)  # a TOML basic string: the escapes JSON writes are TOML's too


def _url_line(address: str) -> str:
    return f"url = {_quote(address)}"


def _key_line(token: str) -> str:
    return "http_headers = { Authorization = " + _quote("Bearer " + token) + " }"


def _with_table(text: str, address: str, token: Optional[str]) -> str:
    """``text`` with the council table appended: every existing byte stays, in front."""
    nl = _newline(text)
    if text and not text.endswith("\n"):
        text += nl
    if text.strip():
        text += nl
    rows = [TABLE_MARK, "[" + ".".join(SERVER) + "]", _url_line(address)] + ([_key_line(token)] if token else [])
    return text + nl.join(rows) + nl


def _with_address(lines: list, table: Table, address: str, token: Optional[str]) -> str:
    """The table's ``url`` replaced, and every ``http_headers`` line of the table removed: a key meant for the old
    address is never sent to the new one. With ``token`` (a memory on this computer) its key line takes their
    place."""
    nl = _newline("".join(lines))
    parsed = _parse(lines)
    out = []
    for i, line in enumerate(lines):
        ending = line[len(_content(line)):]
        indent = line[:len(line) - len(line.lstrip())]
        if i == table.url_line:
            out.append(indent + _url_line(address) + ((ending or nl) if token else ending))
            if token:
                out.append(indent + _key_line(token) + ending)
        elif table.header < i < table.end and parsed[i].kind == "key" \
                and parsed[i].path[2:3] == ["http_headers"]:
            continue
        else:
            out.append(line)
    return "".join(out)


def _block(nl: str) -> str:
    return nl.join(BLOCK)


def _marks(lines: list):
    """The indexes of our START and END lines: (None, None) when there are none; ("broken", ...) when they are not
    one START followed by one END."""
    starts = [i for i, line in enumerate(lines) if _content(line).strip() == START]
    ends = [i for i, line in enumerate(lines) if _content(line).strip() == END]
    if not starts and not ends:
        return None, None
    if len(starts) != 1 or len(ends) != 1 or ends[0] < starts[0]:
        return "broken", None
    return starts[0], ends[0]


def _paragraphs_without(lines: list, word: str) -> list:
    """``lines`` without each paragraph (lines between empty lines) that mentions ``word``, and without the empty
    lines that followed it."""
    out, i = [], 0
    while i < len(lines):
        if not _content(lines[i]).strip():
            out.append(lines[i])
            i += 1
            continue
        j = i
        while j < len(lines) and _content(lines[j]).strip():
            j += 1
        if any(word in line for line in lines[i:j]):
            while j < len(lines) and not _content(lines[j]).strip():
                j += 1
        else:
            out.extend(lines[i:j])
        i = j
    return out


def _with_block(text: str) -> str:
    """``text`` with our block appended after one empty line."""
    nl = _newline(text)
    if text and not text.endswith("\n"):
        text += nl
    if text.strip() and not text.endswith(nl + nl):
        text += nl
    return text + _block(nl) + nl


def _without(lines: list, first: int, last: int) -> str:
    """``lines`` without ``first``..``last`` and without the one empty line put before them when they were added
    (an empty line above, and below them an empty line or the end)."""
    before = first > 0 and not _content(lines[first - 1]).strip()
    after = last + 1 >= len(lines) or not _content(lines[last + 1]).strip()
    if before and after:
        first -= 1
    bom = BOM if first == 0 and lines and lines[0].startswith(BOM) else ""  # the mark stays at the file's start
    return bom + "".join(lines[:first] + lines[last + 1:])


# --- files -------------------------------------------------------------------------------------------------------

def _read(path: Path) -> Optional[str]:
    """The file's text; None when it does not exist. Raises OSError or UnicodeDecodeError when it cannot be read."""
    try:
        data = path.read_bytes()
    except FileNotFoundError:
        return None
    return data.decode("utf-8")


def _write(path: Path, text: Optional[str], mode: Optional[int]) -> None:
    """Write ``text`` (None: remove the file) through a temporary file in the same folder and ``os.replace``."""
    if text is None:
        if path.exists():
            os.unlink(path)
        return
    fd, tmp = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(text.encode("utf-8"))
        os.chmod(tmp, mode if mode is not None else 0o644)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _mode(path: Path) -> Optional[int]:
    try:
        return path.stat().st_mode & 0o7777
    except OSError:
        return None


def _backup(path: Path) -> Optional[Path]:
    """Copy an existing file to ``<name>.before-council`` unless that copy exists: the copy made, else None."""
    copy = path.with_name(path.name + BACKUP)
    if not path.exists() or copy.exists():
        return None
    shutil.copy2(str(path), str(copy))
    return copy


class Change(NamedTuple):
    path: Path
    old: Optional[str]
    new: Optional[str]  # None: remove the file
    mode: Optional[int]  # the new file's mode
    old_mode: Optional[int]  # the mode to restore when the run fails


def _apply(changes: list, say: Callable) -> int:
    """Write every change, or none: when one fails, what was written already goes back and the copies made for
    this run go away."""
    done, copies = [], []
    try:
        for change in changes:
            copy = _backup(change.path)
            if copy:
                copies.append(copy)
            _write(change.path, change.new, change.mode)
            done.append(change)
    except OSError as e:
        for change in reversed(done):
            try:
                _write(change.path, change.old, change.old_mode)
            except OSError:
                pass
        for copy in copies:
            try:
                os.unlink(copy)
            except OSError:
                pass
        say(f"Could not write {getattr(e, 'filename', None) or 'a Codex file'}; nothing was changed.")
        return 1
    return 0


# --- the commands ------------------------------------------------------------------------------------------------

def _files(home: Path):
    folder = codex_home(home)
    return (folder / "config.toml", folder / "AGENTS.md") if folder else (None, None)


def connect(home: Path, url: str, token: str, force: bool = False, replace: bool = False, say=print) -> int:
    """Connect Codex to the memory at ``url`` (its address without ``/mcp``): the server in ``config.toml``, the
    instructions in ``AGENTS.md``. Both files change, or neither."""
    config, agents = _files(home)
    if config is None:
        say("Codex was not found on this computer (no ~/.codex folder); nothing was changed.")
        return 1
    address = url.rstrip("/") + "/mcp"
    local = is_local(url)
    try:
        config_text, agents_text = _read(config), _read(agents)
    except (OSError, UnicodeDecodeError):
        say("Could not read Codex's config.toml or AGENTS.md as UTF-8 text; nothing was changed.")
        return 1
    changes = []

    lines = _lines(config_text or "")
    table = _table(lines)
    if table.url is None:
        if local:
            new = _with_table(config_text or "", address, token)
            changes.append(Change(config, config_text, new, 0o600, _mode(config)))
        else:
            say("To connect Codex to this memory, run this once and sign in with the owner password in the browser:")
            say(f"  codex mcp add council --url {address}")
    elif table.url == address:
        say(f"Codex is already connected to this memory ({address}).")
    elif table.url == "" or not force:
        found = "a COUNCIL server in a form this command does not read" if table.url == "" else \
            f"a COUNCIL server at {table.url}"
        say(f"{config} holds {found}; nothing was changed.")
        if table.url:
            say("To point it at this memory instead, run the command again with --force.")
        else:
            say(f"Change it by hand to url = \"{address}\", or remove it and run the command again.")
        return 1
    else:
        new = _with_address(lines, table, address, token if local else None)
        changes.append(Change(config, config_text, new, 0o600 if local else _mode(config), _mode(config)))

    agent_lines = _lines(agents_text or "")
    first, last = _marks(agent_lines)
    if first == "broken":
        say(f"{agents} has COUNCIL marks that do not pair up; fix them by hand. Nothing was changed.")
        return 1
    if first is not None:
        nl = _newline(agents_text)
        ending = agent_lines[last][len(_content(agent_lines[last])):]
        new = "".join(agent_lines[:first]) + _block(nl) + ending + "".join(agent_lines[last + 1:])
        if new != agents_text:
            changes.append(Change(agents, agents_text, new, _mode(agents), _mode(agents)))
    elif any("council_" in line for line in agent_lines) and not replace:
        say(f"{agents} already holds COUNCIL instructions written by hand; it was left as it is.")
        say("To put the managed block in their place, run the command again with --replace.")
    else:
        kept = "".join(_paragraphs_without(agent_lines, "council_")) if replace else (agents_text or "")
        changes.append(Change(agents, agents_text, _with_block(kept), _mode(agents), _mode(agents)))

    if _apply(changes, say):
        return 1
    if any(c.path == config for c in changes):
        if local:
            say(f"Codex is connected to this memory ({address})" +
                (f"; it pointed at {table.url} before." if table.url else "."))
        else:
            say(f"Codex's COUNCIL server now points at {address} (it pointed at {table.url}). To sign in, run this"
                " once and sign in with the owner password in the browser:")
            say(f"  codex mcp add council --url {address}")
    if any(c.path == agents for c in changes):
        say(f"Codex's instructions are in {agents}.")
    return 0


def disconnect(home: Path, say=print) -> int:
    """Remove what ``connect`` added: the marked block, and the council table only when ``TABLE_MARK`` stands above
    it. A connection made by hand stays."""
    config, agents = _files(home)
    if config is None:
        say("Codex was not found on this computer; nothing to remove.")
        return 0
    try:
        config_text, agents_text = _read(config), _read(agents)
    except (OSError, UnicodeDecodeError):
        say("Could not read Codex's config.toml or AGENTS.md as UTF-8 text; nothing was changed.")
        return 1
    changes = []
    lines = _lines(config_text or "")
    table = _table(lines)
    if table.url and table.header > 0 and _content(lines[table.header - 1]).lstrip(BOM).strip() == TABLE_MARK:
        parsed = _parse(lines)
        last = table.end - 1  # the table ends at its last key line: what follows it belongs to the next table
        while last > table.header and parsed[last].kind != "key":
            last -= 1
        while last + 1 < table.end and parsed[last + 1].inside:  # and the rest of that key's value
            last += 1
        new = _without(lines, table.header - 1, last)
        changes.append(Change(config, config_text, new or None, _mode(config), _mode(config)))
    agent_lines = _lines(agents_text or "")
    first, last = _marks(agent_lines)
    if first not in (None, "broken"):
        new = _without(agent_lines, first, last)
        changes.append(Change(agents, agents_text, new or None, _mode(agents), _mode(agents)))
    if not changes:
        return 0
    if _apply(changes, say):
        return 1
    say("COUNCIL was removed from Codex's settings.")
    return 0


def state(home: Path, url: str) -> str:
    """``"not found"``, ``"not connected"``, ``"connected"`` or ``"connected elsewhere"``. Reads only."""
    config, _ = _files(home)
    if config is None:
        return "not found"
    try:
        found = table_url(_read(config) or "")
    except (OSError, UnicodeDecodeError):
        return "not connected"
    if found is None:
        return "not connected"
    return "connected" if found == url.rstrip("/") + "/mcp" else "connected elsewhere"
