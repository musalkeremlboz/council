"""Apps that reach the memory only through the connector (ChatGPT, Claude Duet, the Claude app).

A hooked agent is loaded, stamped and reminded by its hooks; an app without hooks has none of that. Such an app
names itself to ``council_context`` with ``app``, and is told in a short ``[App]`` note what a hook would have
told it. Pure: no store; the server uses the names kept here.
"""

from __future__ import annotations

from typing import NamedTuple


class App(NamedTuple):
    name: str  # what the app signs with, the `agent` of council_log


APPS: dict[str, App] = {
    "duet": App("Claude Duet"),
    "claude": App("Claude"),
    "chatgpt": App("ChatGPT"),
    "codex": App("Codex"),
}

_COMMON = """[App] You run in {name}, an app without hooks: nothing loads the memory, stamps the session or reminds you.
- Pass your session id to every COUNCIL tool that takes one.
- When a meaningful piece of work ends: council_session (your card), update the matching thread in threads.md, then council_log last with agent="{name}"."""
_DUET = """- Channel instructions, routines and reminder times stay in the app. What the owner states, decides or corrects goes to COUNCIL.
- A reminder reads what it says from the note every time it runs, never from an earlier chat; when the note cannot be read, say so instead of reminding from memory.
- Specialist work stays with the agent that owns it: pass on what its note says, add no advice of your own."""


def known(app: object) -> str:
    """The key of a known app, read loosely (a model may write "Duet" or " duet "); "" for anything else."""
    if not isinstance(app, str):
        return ""
    key = app.strip().lower()
    return key if key in APPS else ""


def note(app: str) -> str:
    """The [App] note for a known app: what its hooks would have said."""
    if app not in APPS:
        return ""
    parts = [_COMMON] + [_DUET] * (app == "duet")
    return "\n".join(parts).format(name=APPS[app].name)
