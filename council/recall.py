"""Withdrawal of closed topics: a vault note, ``geri-cekilenler.md``, lists the topics whose notes memory stops
pushing unasked (start context, per-message notes, skill index and matching).

Nothing is deleted or hidden from a deliberate look: search, read and list still reach a withdrawn note. The
criterion is a line a person or an agent wrote because the topic is closed, never age or disuse. The note is
plain Markdown so people can read it and edit it by hand; a line that cannot be read is ignored and reported
(``Recall.problems``), and a registry that is missing or unreadable withdraws nothing: it must never cut an
agent off from its memory.
"""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from typing import Callable

from . import learn
from .store import Conflict, Store, StoreError, now_local

log = logging.getLogger("council.recall")

RECALL = "geri-cekilenler.md"
# Notes that are always pushed, whatever a line says: the fixed notes, this registry and the logs.
NEVER = frozenset({"core.md", "rules.md", "threads.md", "sessions.md", RECALL})
NEVER_PREFIX = ("log/",)

WITHDRAWN, KEPT, HISTORY = "Geri çekilen konular", "Kalıcı", "Geçmiş"
INTRO = ("COUNCIL bu listedeki konuların notlarını yardımcılara kendiliğinden getirmez. Notlar silinmedi: aranınca "
         "bulunur ve\nokunur. Geri almak için satırı sil ya da panelde \"Geri getir\"e bas. Konuya yeniden yazılınca "
         "kendiliğinden döner.")
ACTIONS = {"retract": "geri çekildi", "restore": "geri getirildi", "keep": "kalıcı yapıldı",
           "unkeep": "kalıcılık kaldırıldı"}
NEEDS_WHY = ("retract", "keep")  # the two that say something about the topic
_LINE = re.compile(r"^-\s+`([^`]+)`\s+·\s+(\d{4}-\d{2}-\d{2})\s+·\s+(\S.*?)\s*$")
_HEADING = re.compile(r"^##\s+(.*?)\s*$")


@dataclass(frozen=True)
class Entry:
    path: str  # a note, or a folder when it ends in "/"
    day: str
    why: str

    def line(self) -> str:
        return f"- `{self.path}` · {self.day} · {self.why}"


def never(path: str) -> bool:
    return path in NEVER or path.startswith(NEVER_PREFIX)


def covers(entry_path: str, note_path: str) -> bool:
    """A folder entry covers every note under it (not a sibling that shares its first letters); a note entry
    covers exactly that note."""
    if entry_path.endswith("/"):
        return note_path.startswith(entry_path)
    return note_path == entry_path


def _valid(path: str) -> bool:
    """A relative, visible path to a note or a folder, not one of the never-withdrawn ones."""
    parts = path.split("/")
    if path.startswith("/") or "\\" in path or never(path):
        return False
    if path.endswith("/"):
        parts = parts[:-1]
    elif not path.endswith(".md"):
        return False
    return bool(parts) and not any(p in ("", ".", "..") or p.startswith(".") for p in parts)


def parse(text: str) -> tuple[list[Entry], list[Entry], list[str], list[str]]:
    """(withdrawn, kept, history lines, problems). Unreadable lines in the first two sections are problems."""
    sections: dict[str, list] = {WITHDRAWN: [], KEPT: [], HISTORY: []}
    problems: list[str] = []
    current = None
    for raw in text.splitlines():
        heading = _HEADING.match(raw)
        if heading:
            current = heading.group(1) if heading.group(1) in sections else None
            continue
        line = raw.strip()
        if current is None or not line:
            continue
        if current == HISTORY:
            sections[HISTORY].append(line)
            continue
        m = _LINE.match(line)
        if m and _valid(m.group(1)):
            sections[current].append(Entry(m.group(1), m.group(2), m.group(3)))
        else:
            problems.append(line)
    return sections[WITHDRAWN], sections[KEPT], sections[HISTORY], problems


def _block(lines: list[str]) -> str:
    return "".join(f"{line}\n" for line in lines) + ("\n" if lines else "")


def render(withdrawn: list[Entry], kept: list[Entry], history: list[str]) -> str:
    return (f"# Geri çekilenler\n\n{INTRO}\n\n"
            f"## {WITHDRAWN}\n{_block([e.line() for e in withdrawn])}"
            f"## {KEPT}\n{_block([e.line() for e in kept])}"
            f"## {HISTORY}\n{_block(history)}").rstrip("\n") + "\n"


class Recall:
    def __init__(self, store: Store):
        self.store = store

    def _parsed(self):
        """(parsed registry, its sha); empty when the note is missing. Raises on a real read error."""
        if not self.store.exists(RECALL):
            return ([], [], [], []), ""
        note = self.store.read(RECALL)
        return parse(note.text), note.sha

    def entries(self) -> tuple[list[Entry], list[Entry]]:
        """(withdrawn, kept), read once; ([], []) on any error, which is logged."""
        try:
            withdrawn, kept, _, _ = self._parsed()[0]
            return withdrawn, kept
        except Exception:
            log.exception("recall registry unreadable; nothing is withdrawn")
            return [], []

    def problems(self) -> list[str]:
        try:
            return self._parsed()[0][3]
        except Exception:
            log.exception("recall registry unreadable")
            return []

    @staticmethod
    def _find(withdrawn, kept, path: str) -> Entry | None:
        if never(path) or any(covers(k.path, path) for k in kept):
            return None
        return next((e for e in withdrawn if covers(e.path, path)), None)

    def withdrawn(self, path: str) -> Entry | None:
        """The withdrawn entry covering ``path``, unless a kept line covers it too or it is never withdrawn."""
        return self._find(*self.entries(), path)

    def filter(self) -> Callable[[str], bool]:
        """True for a path that is NOT withdrawn; reads the registry once, for use as an index filter."""
        withdrawn, kept = self.entries()
        return lambda path: self._find(withdrawn, kept, path) is None

    # ---------- changes ----------
    def _covered(self, path: str) -> int:
        return sum(1 for p in self.store.list() if covers(path, p))

    def apply(self, action: str, path: str, why: str = "", session: str = "") -> dict:
        if action not in ACTIONS:
            raise StoreError(f"unknown action {action!r}; use retract, restore, keep or unkeep")
        path = (path or "").strip().replace("\\", "/").lstrip("/")
        why = " ".join((why or "").split())
        if not _valid(path):
            raise StoreError(f"cannot use {path!r}: give a note path or a folder ending in '/', "
                             f"and not {', '.join(sorted(NEVER))} or log/")
        if action in NEEDS_WHY and not why:
            raise StoreError(f"{action} needs a reason: say why in `why`")
        self.store.resolve(path + "x.md" if path.endswith("/") else path)  # same path rules as every note
        day = now_local().strftime("%Y-%m-%d")
        (withdrawn, kept, history, _), sha = self._parsed()
        if action == "retract":
            withdrawn = [e for e in withdrawn if e.path != path] + [Entry(path, day, why)]
        elif action == "keep":
            kept = [e for e in kept if e.path != path] + [Entry(path, day, why)]
        elif action == "restore":
            if not any(e.path == path for e in withdrawn):
                raise StoreError(f"{path} is not in the withdrawn list")
            withdrawn = [e for e in withdrawn if e.path != path]
        else:
            if not any(e.path == path for e in kept):
                raise StoreError(f"{path} is not marked permanent")
            kept = [e for e in kept if e.path != path]
        history = history + [f"- {day} · {ACTIONS[action]} `{path}`" + (f": {why}" if why else "")]
        note = self.store.write(RECALL, render(withdrawn, kept, history), sha, f"recall {action}: {path}")
        display = learn.display_line(f"recall_{action}", path, learn.display_lang(why or path))
        return {"path": RECALL, "sha": note.sha, "notes": self._covered(path), "display": display,
                "notice": f"{path}: {ACTIONS[action]}; {learn.SHOW}"}

    def reopen_if_inside(self, path: str, reason: str) -> str | None:
        """A note was written inside a withdrawn topic: take the topic off the list and say so in the history.
        Returns the entry's path. Never raises: a write must not fail because of the registry."""
        if never(path):
            return None
        try:
            for _ in range(2):  # once more if a restore or another writer got in between
                (withdrawn, kept, history, _), sha = self._parsed()
                entry = self._find(withdrawn, kept, path)
                if entry is None:
                    return None
                day = now_local().strftime("%Y-%m-%d")
                history = history + [f"- {day} · yeniden açıldı `{entry.path}`: `{path}` yazıldı"]
                try:
                    self.store.write(RECALL, render([e for e in withdrawn if e != entry], kept, history), sha,
                                     f"recall reopen: {entry.path} ({reason})")
                except Conflict:
                    continue
                return entry.path
        except Exception:
            log.exception("could not reopen a withdrawn topic for %s", path)
        return None
