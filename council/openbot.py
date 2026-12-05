"""`council openbot connect | status | disconnect`: the memory's hooks for the agents of an OpenBot.

OpenBot gives every agent a folder of its own and starts the agent's sessions there. A session of an agent
that runs on Claude Code loads the settings of that folder and not the user's, so `council install` alone
reaches none of them: the MCP tools arrive through OpenBot's own server list, but nothing loads the memory
by itself, stamps the session or asks for the work to be recorded. `connect` writes the same hooks into
`<agent folder>/.claude/settings.json` of every agent and leaves whatever else is there.

A new agent has a new folder: run `connect` again after adding one. Agents on other providers read no such
file; they keep the MCP tools, and `council_context` tells them the time and a session id.

An agent that should stay outside the memory is named once with `connect --skip <folder>`: its folder gets no
hooks (ours are taken out if they were there), the name is kept in the client settings under `openbot_skip`, and
every later `connect` passes it by. `connect --unskip <folder>` brings it back.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from pathlib import Path

from .local import HOOKS, TOOL_HOOKS, Setup

FOLDER = ("OpenBot", "Agents")  # under the home folder of the user OpenBot runs as
SKIP = "openbot_skip"  # in the client settings: names of the agent folders that are left out


def default_root(home: Path) -> Path:
    return home.joinpath(*FOLDER)


def workspaces(root: Path) -> list[Path]:
    """The agent folders under ``root``, by name."""
    try:
        return sorted(p for p in root.iterdir() if p.is_dir() and not p.name.startswith("."))
    except OSError:
        return []


def settings_of(workspace: Path) -> Path:
    return workspace / ".claude" / "settings.json"


def connected(s: Setup, workspace: Path) -> bool:
    return s._registered({**HOOKS, **TOOL_HOOKS}, settings_of(workspace))


def skipped(cfg: dict) -> list[str]:
    value = cfg.get(SKIP)
    return [str(n) for n in value] if isinstance(value, list) else []


def resolve(name: str, found: list[Path]) -> str | None:
    """The folder ``name`` stands for: its whole name, or the start of exactly one. None when it fits none or several."""
    names = [ws.name for ws in found]
    if name in names:
        return name
    starts = [n for n in names if name and n.startswith(name)]
    return starts[0] if len(starts) == 1 else None


def connected_any(s: Setup, workspace: Path) -> bool:
    """Whether any hook of ours is in the agent's settings (one event is enough)."""
    return any(s._registered({event: None}, settings_of(workspace)) for event in {**HOOKS, **TOOL_HOOKS})


def reachable(url: str) -> str | None:
    """The version of the memory service at ``url``, or None."""
    try:
        with urllib.request.urlopen(url.rstrip("/") + "/health", timeout=3) as r:
            return json.loads(r.read().decode()).get("version")
    except (OSError, ValueError, urllib.error.URLError):
        return None


def connect(s: Setup, root: Path, url: str | None = None, token_file: str | None = None,
            timezone: str | None = None, skip: list[str] | None = None, unskip: list[str] | None = None) -> int:
    say = s.say
    cfg = s._read_json(s.config)
    if cfg is None:
        say(f"{s.config} is not valid JSON. Nothing was changed.")
        return 1
    new = dict(cfg)
    if url:
        new["url"] = url.rstrip("/")
    if token_file:
        new["token_file"] = str(Path(token_file).expanduser())
        new.pop("token", None)
    if timezone:
        new["timezone"] = timezone
    if not new.get("url") or not (new.get("token") or new.get("token_file")):
        say("The hooks need the address of the memory and its access token, and this computer has neither on record.")
        say("Give both once: council openbot connect --url http://127.0.0.1:8765 --token-file /path/to/token")
        return 1
    found = workspaces(root)
    if not found:
        say(f"No agent folder under {root}. Give the right one with --agents.")
        return 1
    out = skipped(new)  # a name on record whose folder is gone stays: the folder may come back
    for name, leave in [(n, True) for n in skip or []] + [(n, False) for n in unskip or []]:
        folder = resolve(name, found)
        if folder is None and not leave and name in out:
            folder = name
        if folder is None:
            say(f"\"{name}\" is not one agent folder under {root}: it fits none, or more than one. Nothing was changed.")
            say("Folders there: " + ", ".join(ws.name for ws in found))
            return 1
        if leave and folder not in out:
            out.append(folder)
        if not leave and folder in out:
            out.remove(folder)
    if out:
        new[SKIP] = out
    else:
        new.pop(SKIP, None)
    if new != cfg:
        s._write_json(s.config, new, mode=0o600)
    s.copy_hook()
    done = 0
    active = [ws for ws in found if ws.name not in out]
    for ws in found:
        if ws.name in out:
            removed = connected_any(s, ws) and s.remove_hooks(settings_of(ws))
            say(f"  {ws.name}  left out" + (" (hooks removed)" if removed else ""))
            continue
        problem = s.add_hooks(settings_of(ws))
        say(f"  {ws.name}  {'connected' if not problem else problem}")
        done += not problem
    version = reachable(new["url"])
    say(f"{done} of {len(active)} agent folders connected to {new['url']}"
        + (f" (memory {version})" if version else " · the memory did not answer there just now")
        + (f"; {len(found) - len(active)} left out" if len(found) != len(active) else ""))
    say("The hooks act from each agent's next session. Run this again after adding an agent.")
    return 0 if active and done == len(active) else 1


def disconnect(s: Setup, root: Path) -> int:
    for ws in workspaces(root):
        if s.remove_hooks(settings_of(ws)):
            s.say(f"  {ws.name}  hooks removed")
    s.say("The hook file and the connection settings were left in place: other programs may use them.")
    return 0


def status(s: Setup, root: Path) -> int:
    say = s.say
    cfg = s._read_json(s.config) or {}
    url = str(cfg.get("url", ""))
    say(f"memory       {url or 'no address on record'}"
        + (f" ({v})" if url and (v := reachable(url)) else " · not answering" if url else ""))
    say(f"token        {'in the settings' if cfg.get('token') else 'file ' + str(cfg['token_file']) if cfg.get('token_file') else 'none on record'}")
    say(f"hook file    {'present' if s.hook.exists() else 'missing'} ({s.hook})")
    found = workspaces(root)
    out = skipped(cfg)
    active = [ws for ws in found if ws.name not in out]
    for ws in found:
        if ws.name in out:
            say(f"  {ws.name}  left out" + (" · but our hooks are in its folder: run connect" if connected_any(s, ws) else ""))
        else:
            say(f"  {ws.name}  {'connected' if connected(s, ws) else 'not connected'}")
    if not found:
        say(f"no agent folder under {root}")
    return 0 if active and all(connected(s, ws) for ws in active) else 1
