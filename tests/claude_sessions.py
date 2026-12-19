"""Builders for invented Claude Code session files: one JSON object per line, written without spaces as Claude
Code writes them. Names and folders are made up (the repository is public)."""

from __future__ import annotations

import json
from pathlib import Path

AT = "2026-12-19T11:53:07.000Z"


def _user(content, at: str, extra: dict) -> dict:
    line = {
        "type": "user", "isSidechain": False, "timestamp": at, "gitBranch": "main", "entrypoint": "claude-desktop",
        "message": {"role": "user", "content": content},
    }
    line.update(extra)
    return line


def human(text, at: str = AT, **extra) -> dict:
    """A line a person typed. ``content=`` replaces the message's blocks (an image, a pasted file)."""
    content = extra.pop("content", [{"type": "text", "text": text}])
    return _user(content, at, {"origin": {"kind": "human"}, "turnOrigin": "human", **extra})


def agent_sent(text, at: str = AT, **extra) -> dict:
    """A line an agent or the app sent: no ``origin``, a synthetic turn."""
    return _user([{"type": "text", "text": text}], at, {"turnOrigin": "host_synthetic", **extra})


def said(text, at: str = AT, tools=(), **extra) -> dict:
    """An assistant line: its words, then one block per tool call."""
    blocks = [{"type": "text", "text": text}] + [{"type": "tool_use", "id": f"t{i}", "name": n, "input": {}}
                                                 for i, n in enumerate(tools)]
    line = {"type": "assistant", "isSidechain": False, "timestamp": at,
            "message": {"role": "assistant", "content": blocks}}
    line.update(extra)
    return line


def titled(text) -> dict:
    return {"type": "custom-title", "customTitle": text}


def write_session(home: Path, sid: str, lines: list, folder: str = "-Users-ornek-Projects-ornek") -> Path:
    """Write the lines as session ``sid``. A user or assistant line without ``cwd`` ran in ``home/Projects/ornek``."""
    path = home / ".claude" / "projects" / folder / f"{sid}.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    cwd = str(home / "Projects" / "ornek")
    rows = [dict({"cwd": cwd} if line.get("type") in ("user", "assistant") else {}, **line, sessionId=sid)
            for line in lines]
    path.write_text("".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n" for r in rows),
                    encoding="utf-8")
    return path
