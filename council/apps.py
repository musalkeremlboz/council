"""Apps that reach the memory only through the connector (Claude Duet, the Claude app).

A hooked agent is loaded, stamped and reminded by its hooks; an app without hooks has none of that. Such an app
names itself to ``council_context`` with ``app``, and is told in a short ``[App]`` note what a hook would have
told it. Pure: no store, no board; the server and the board use the names kept here.
"""

from __future__ import annotations

from typing import NamedTuple


class App(NamedTuple):
    name: str  # what the app signs with, the `agent` of council_log and council_board
    host: str  # its host name on the board


APPS: dict[str, App] = {
    "duet": App("Claude Duet", "duet"),
    "claude": App("Claude", "claude-app"),
}
APP_HOSTS: tuple[str, ...] = tuple(a.host for a in APPS.values())

_COMMON = """[App] You run in {name}, an app without hooks: nothing loads the memory, stamps the session or reminds you.
- Pass your session id to every COUNCIL tool that takes one.
- When a meaningful piece of work ends: council_session (your card), update the matching thread in threads.md, then council_log last with agent="{name}"."""
_BOARD = """- The owner watches a live project board. Real work: council_board(action="start", project=<folder under projects/>, topic=<one plain sentence>, agent="{name}"). Before waiting for the owner's answer: action="ask". Done: action="finish"."""
_DUET = """- Channel instructions, routines and reminder times stay in the app. What the owner states, decides or corrects goes to COUNCIL.
- A reminder reads what it says from the note every time it runs, never from an earlier chat; when the note cannot be read, say so instead of reminding from memory.
- Specialist work stays with the agent that owns it: pass on what its note says, add no advice of your own."""
_DUET_BOARD = """- Front desk: council_board_read shows who waits for the owner (state "waiting", with the question and the paper id). Put the question to the owner, then council_board(action="answer", paper=<id>, answer=<the owner's words>, agent="{name}"), and write the answer into that project's note or thread as well: the session that asked may never come back."""


def known(app: object) -> str:
    """The key of a known app, read loosely (a model may write "Duet" or " duet "); "" for anything else."""
    if not isinstance(app, str):
        return ""
    key = app.strip().lower()
    return key if key in APPS else ""


def note(app: str, board: bool) -> str:
    """The [App] note for a known app: what its hooks would have said. The board lines only when the board is on."""
    if app not in APPS:
        return ""
    duet = app == "duet"
    parts = [_COMMON] + [_BOARD] * board + [_DUET] * duet + [_DUET_BOARD] * (board and duet)
    return "\n".join(parts).format(name=APPS[app].name)


_KINDS = {"council_search": "search", "council_read": "read", "council_list": "read",
          "council_context": "think", "council_board": "think"}


def kind_of(tool: str) -> str:
    """The board's kind of work for a memory tool; any tool not named reads as writing."""
    return _KINDS.get(tool, "write")


class Sessions:
    """Which app each session named, by the first 8 characters of its id: an agent passes its whole id on one
    call and the short form on another. Bounded like SessionSeen: past LIMIT the oldest is dropped."""

    LIMIT = 2000

    def __init__(self):
        self._apps: dict[str, str] = {}

    @staticmethod
    def _key(session_id: str) -> str:
        return session_id.strip()[:8] if isinstance(session_id, str) else ""

    def put(self, session_id: str, app: str) -> None:
        key = self._key(session_id)
        if not key:
            return
        self._apps.pop(key, None)
        self._apps[key] = app  # most recently named goes last
        while len(self._apps) > self.LIMIT:
            del self._apps[next(iter(self._apps))]

    def get(self, session_id: str) -> str:
        return self._apps.get(self._key(session_id), "")
