"""Bring the memory a user already has into a COUNCIL vault. Sources are only read, never changed.

Two layers, because no list of memory systems is ever complete:

1. What can be recognised from files is copied right away: the instruction and memory files AI agents
   keep in the home folder.
2. A thread then asks the first agent session to look for any other memory system in use on this
   computer, move it over, and sort everything that was copied.

Everything lands under ``imported/``, where it is searchable but not loaded at session start.
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path

from .store import Store, StoreError, now_local

MAX_NOTE_BYTES = 200_000
MAX_NOTES = 2000

# Where agents keep what they remember about the user, relative to the home folder: (source name, glob).
AGENT_FILES = [
    ("claude-code", ".claude/CLAUDE.md"),
    ("claude-code", ".claude/projects/*/memory/*.md"),
    ("codex", ".codex/AGENTS.md"),
    ("codex", ".codex/memories/**/*.md"),
    ("gemini", ".gemini/GEMINI.md"),
]
SKIP_NAMES = {"MEMORY.md"}  # an index that only points at the files next to it


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def _agent_files(home: Path) -> list[tuple[str, Path, str]]:
    """(source name, file, target note path) for every agent memory file under the home folder."""
    out, home_prefix = [], re.sub(r"[^A-Za-z0-9]", "-", str(home))
    for name, pattern in AGENT_FILES:
        for f in sorted(home.glob(pattern)):
            if not f.is_file() or f.name in SKIP_NAMES:
                continue
            parts = list(f.relative_to(home).parts[1:-1])  # folders between the agent's folder and the file
            parts = [p[len(home_prefix):] if p.startswith(home_prefix) else p for p in parts if p not in ("projects", "memory", "memories")]
            middle = "/".join(_slug(p) or "home" for p in parts)
            target = "/".join(x for x in ("imported", name, middle, (_slug(f.stem) or "note") + ".md") if x)
            out.append((name, f, target))
    return out


def detect(home: Path) -> list[dict]:
    """Memory already on this computer: [{"kind", "path", "notes"}]."""
    found = []
    files = _agent_files(home)
    if files:
        found.append({"kind": "agents", "path": str(home), "notes": len(files)})
    return found


def kind_of(path: Path) -> str:
    return "file" if path.is_file() else "folder"


def summary(store: Store) -> tuple[int, list[str]]:
    """How many imported notes the memory holds, and the sources they came from."""
    notes = [n for n in store.list() if n.startswith("imported/")]
    return len(notes), sorted(_state(store)["sources"])


def _readable(f: Path) -> str | None:
    try:
        return None if f.stat().st_size > MAX_NOTE_BYTES else f.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def _write_new(store: Store, target: str, f: Path) -> bool:
    """Copy ``f`` to the note ``target`` unless a note is already there."""
    text = _readable(f)
    try:
        if text is None or not text.strip() or store.exists(target):
            return False
        text = text.rstrip("\n") + f"\n\n> Imported from `{f}` on {now_local():%Y-%m-%d}.\n"
        store.write(target, text, reason=f"import {f.name}")
    except StoreError:
        return False
    return True


def import_agent_files(store: Store, home: Path) -> list[str]:
    return [target for _, f, target in _agent_files(home) if _write_new(store, target, f)]


def import_folder(store: Store, src: Path) -> list[str]:
    """Copy every Markdown note of a folder to ``imported/<folder>/...``, keeping its layout."""
    base, done = f"imported/{_slug(src.name) or 'notes'}", []
    files = sorted(f for f in src.rglob("*.md") if not any(part.startswith(".") for part in f.relative_to(src).parts))
    for f in files[:MAX_NOTES]:
        parts = [re.sub(r"[^\w.-]+", "-", part).strip("-.") or "note" for part in f.relative_to(src).parts]
        parts[-1] = parts[-1] if parts[-1].endswith(".md") else parts[-1] + ".md"
        target = f"{base}/{'/'.join(parts)}"
        if _write_new(store, target, f):
            done.append(target)
    return done


def _state(store: Store) -> dict:
    try:
        return json.loads((store.data / "imports.json").read_text())
    except (OSError, ValueError):
        return {"sources": {}}


def run(store: Store, sources: list[dict], say=print, explicit: bool = False, ask_agent: bool = True) -> int:
    """Import each source once, then leave the agent a thread to finish the move.

    ``explicit`` marks sources the user named: they are imported again on request.
    """
    state, total = _state(store), 0
    for src in sources:
        path, kind = Path(src["path"]), src["kind"]
        if not explicit and str(path) in state["sources"]:
            continue
        if kind == "agents":
            notes = import_agent_files(store, path)
        elif kind == "file":
            target = f"imported/files/{_slug(path.stem) or 'note'}.md"
            notes = [target] if _write_new(store, target, path) else []
        else:
            notes = import_folder(store, path)
        count = len(notes)
        state["sources"][str(path)] = {"kind": kind, "at": time.time(), "notes": count}
        total += count
        what = {"agents": "agent memory files", "folder": "folder", "file": "file"}[kind]
        say(f"    imported {count} note{'' if count == 1 else 's'} from {path} ({what})")
    if ask_agent and not state.get("asked"):
        store.open_thread(
            "### Bring the user's existing memory over\n"
            f"- **Status:** COUNCIL was set up on {now_local():%Y-%m-%d}. Notes copied from other systems are under "
            "`imported/` (council_list shows them); they can be searched but are not loaded at session start.\n"
            "- **Next:** (1) Check whether the agents on this computer use a memory system that is not under "
            "`imported/` yet: memory or notes folders, instruction files, memory MCP servers, hooks that add context. "
            "If one exists, read it and move what is still true into COUNCIL; never change or delete the source. "
            "(2) Sort what is under `imported/`: lasting facts and preferences into core.md, corrections into "
            "rules.md, project knowledge into projects/<name>/. (3) If an instruction file still tells agents to "
            "keep memory in the old place, show the user those lines and offer to retire them, so memory does not "
            "split in two; change the file only after they agree. (4) Tell the user what was moved, then close "
            "this thread.\n\n",
            "existing memory to bring over",
        )
        state["asked"] = True
    tmp = store.data / ".imports.json.tmp"
    tmp.write_text(json.dumps(state))
    tmp.replace(store.data / "imports.json")
    return total
