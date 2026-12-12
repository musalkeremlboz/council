"""Pure rules of the board: text cleaning, session and family naming, image sniffing and the shown state.

Nothing here touches the disk or the clock, so every rule can be tested alone.
"""

import re

from . import ARCHIVE_AFTER, DROP_AFTER, QUIET_AFTER

# Characters no reader can see: C0 and C1 controls, and the zero-width and bidirectional marks (a
# right-to-left override can reverse a sentence on the page). A character class body, shared with the store.
UNSEEN = r"\x00-\x1f\x7f-\x9f\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff"
_BLANKS = re.compile(rf"[\s{UNSEEN}]+")
_SESSION = re.compile(r"[0-9A-Za-z:_-]{1,8}")
_CLAUDE_NAMES = ("claude", "opus", "sonnet", "haiku", "fable", "mythos")


class BoardError(Exception):
    """A refusal whose message is written for the agent and safe to return."""


def clean(text: object, limit: int, what: str) -> str:
    """Collapse whitespace and control characters; refuse empty or overlong text."""
    value = _BLANKS.sub(" ", text).strip() if isinstance(text, str) else ""
    if not value:
        raise BoardError(f"{what} is empty")
    if len(value) > limit:
        raise BoardError(f"{what} is longer than {limit} characters")
    return value


def session_key(session: object) -> str:
    """The short id a session is known by on the board, or "" when it is not an id at all."""
    key = session.strip()[:8] if isinstance(session, str) else ""
    return key if _SESSION.fullmatch(key) else ""


def family_of(model: object) -> str:
    """Which model family a model name belongs to."""
    name = model.lower() if isinstance(model, str) else ""
    if any(word in name for word in _CLAUDE_NAMES):
        return "claude"
    return "gemini" if "gemini" in name else "other"


def sniff(data: bytes) -> str | None:
    """The image type the first bytes show; the declared type is never trusted."""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


def shown(paper: dict, now: float) -> str:
    """The state a reader sees, which time can change without any write."""
    if paper["state"] in ("done", "dropped"):
        return paper["state"]
    age = now - paper["touched"]
    if age > DROP_AFTER:
        return "dropped"
    if paper["state"] == "waiting":
        return "waiting"
    if age > QUIET_AFTER:
        return "stopped"
    return "stopped" if paper["kind"] == "stopped" and not helping(paper) else "working"


def helping(paper: dict) -> bool:
    """Whether a helper the agent started is still at work."""
    return any(one["ended"] is None for one in paper.get("helpers", ()))


def shown_kind(paper: dict) -> str:
    """The kind a reader sees: an agent whose turn ended while its helper works on is delegating, not stopped."""
    return "delegate" if paper["kind"] == "stopped" and helping(paper) else paper["kind"]


def archived(changed: float, now: float) -> bool:
    """Whether a project has been quiet long enough to leave the board."""
    return now - changed > ARCHIVE_AFTER
