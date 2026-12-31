"""One topic of threads.md at a time: shown, replaced, opened or closed, without the rest of the note."""
from __future__ import annotations

import re

from .index import _heading_key, sections
from .store import SEED, THREADS, Store, StoreError, now_local, sha_of

# A topic says where things stand and what comes next; the rest belongs in a project note. Every session
# starts with these topics, so what one topic takes the others lose.
TOPIC_LINES = 3
TOPIC_CHARS = 500
CLOSE_CHARS = 300
NAME_CHARS = 80
_SHAPE = re.compile(r"^(#{1,3}\s|\s*```)", re.M)


def _topics(text: str) -> list[dict]:
    """The active topics: ``name``, ``text`` (what is under the heading) and where the block starts and ends."""
    found, pos, closed = [], 0, False
    for s in sections(text):
        end = pos + len(s["text"])
        if 0 < s["level"] <= 2:
            closed = _heading_key(s["heading"].split(" > ")[-1]) == "closed"
        if s["level"] == 3 and not closed:
            found.append({"name": s["text"].splitlines()[0].lstrip("#").strip(), "start": pos, "end": end})
        elif s["level"] > 3 and found and found[-1]["end"] == pos:
            found[-1]["end"] = end
        pos = end
    for t in found:
        t["text"] = text[t["start"]:t["end"]].partition("\n")[2].strip()
    return found


def _lines(text: str) -> list[str]:
    return [line.rstrip() for line in text.splitlines() if line.strip()]


def _block(name: str, body: str) -> str:
    return f"### {name}\n{body}\n\n"


def _under(text: str, heading: str, entry: str) -> str:
    """``entry`` as the first thing under ``## heading``, which is added at the end when it is not there."""
    m = re.search(rf"^## {heading}[ \t]*\n\n?", text, re.M)
    if m is None:
        return f"{text.rstrip()}\n\n## {heading}\n{entry}"
    return text[:m.start()] + f"## {heading}\n{entry}" + text[m.end():]


class Threads:
    def __init__(self, store: Store):
        self.store = store

    def apply(self, topic: str, text: str = "", sha: str = "", action: str = "update") -> dict:
        if action not in ("update", "open", "close"):
            raise StoreError("action must be update, open or close")
        name = (topic or "").strip().lstrip("#").strip()
        if not name or "\n" in name or len(name) > NAME_CHARS:
            raise StoreError(f"topic must be one line of at most {NAME_CHARS} characters: its heading in {THREADS}")
        rel, full = self.store.resolve(THREADS)
        with self.store._locked():
            note = full.read_text(encoding="utf-8") if full.exists() else SEED[THREADS]
            topics = _topics(note)
            now = next((t for t in topics if _heading_key(t["name"]) == _heading_key(name)), None)
            if action == "open":
                if now:
                    raise StoreError(f"{now['name']!r} is already a topic: update it")
                body = self._body(name, text)
                new = _under(note, "Active", "\n" + _block(name, body))
            else:
                if now is None:
                    return {"error": f"no active topic {name!r}; action=open starts a new one",
                            "topics": [t["name"] for t in topics]}
                name = now["name"]
                shown = {"topic": name, "text": now["text"], "sha": sha_of(now["text"])}
                if action == "update" and not (text or "").strip():
                    return shown
                if sha != shown["sha"]:
                    why = "changed since you saw it" if sha else "needs the sha of what it says now"
                    return {"error": f"nothing written: this topic {why}. Keep what still holds in the text below, "
                                     "then send it with this sha", **shown}
                if action == "update":
                    body = self._body(name, text, now["text"])
                    new = note[:now["start"]] + _block(name, body) + note[now["end"]:]
                else:
                    body = ""
                    line = f"- {now_local():%Y-%m-%d} · {name} · {self._outcome(text)}\n"
                    new = _under(note[:now["start"]].rstrip("\n") + "\n\n" + note[now["end"]:], "Closed", line)
            new = new.rstrip("\n") + "\n"
            if new != note:
                self.store._save(rel, full, new, f"{action} topic {name}")
        out = {"path": rel, "topic": name}
        return out if action == "close" else {**out, "sha": sha_of(body)}

    @staticmethod
    def _body(name: str, text: str, before: str = "") -> str:
        """``text`` as the topic keeps it. Over the limit only when what it replaces was, and then no longer."""
        lines = _lines(text or "")
        if lines and lines[0].startswith("### ") and _heading_key(lines[0]) == _heading_key(name):
            lines = lines[1:]
        body = "\n".join(lines).strip()
        if not body:
            raise StoreError("text is required: where the topic stands and what comes next")
        if _SHAPE.search(body):
            raise StoreError("text is the topic's own lines: no headings of other topics and no code blocks")
        if len(lines) > max(TOPIC_LINES, len(_lines(before))) or len(body) > max(TOPIC_CHARS, len(before)):
            raise StoreError(f"too long ({len(lines)} lines, {len(body)} characters): a topic is at most {TOPIC_LINES} "
                             f"lines and {TOPIC_CHARS} characters, its state and the next step. Move the detail into "
                             "the project note first, then name that note here")
        return body

    @staticmethod
    def _outcome(text: str) -> str:
        line = (text or "").strip().removeprefix("- ")
        if not line or "\n" in line or len(line) > CLOSE_CHARS:
            raise StoreError(f"to close a topic, text is its outcome in one line of at most {CLOSE_CHARS} characters")
        return line
