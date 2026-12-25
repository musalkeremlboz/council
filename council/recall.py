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
import unicodedata
from dataclasses import dataclass
from typing import Callable

from . import learn
from .shelf import SHELF
from .store import Conflict, Store, StoreError, now_local

log = logging.getLogger("council.recall")

RECALL = "geri-cekilenler.md"
# Registry entries cannot target the fixed notes, the registry itself or the logs.
NEVER = frozenset({"core.md", "rules.md", "threads.md", "sessions.md", SHELF, RECALL})
NEVER_PREFIX = ("log/",)

WITHDRAWN, KEPT, HISTORY = "Geri çekilen konular", "Kalıcı", "Geçmiş"
INTRO = ("COUNCIL bu listedeki konuların notlarını yardımcılara kendiliğinden getirmez. Notlar silinmedi: aranınca "
         "bulunur ve\nokunur. Geri almak için satırı sil ya da yardımcına söyle. Konuya yeniden yazılınca "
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


# Folders that hold whole areas: withdrawing one would cut memory off from everything under it. A withdrawal
# names one note or a folder at least two segments deep (``projects/x/``). ``history/`` is never filtered by
# recall, so nothing under it can be withdrawn at all.
ROOTS = frozenset({"projects", "skills", "history", "log"})


def _too_wide(path: str) -> bool:
    parts = [p for p in path.split("/") if p]
    if parts[:1] == ["history"]:
        return True
    return path.endswith("/") and (len(parts) < 2 or parts == ["skills", "retired"])


def _valid(path: str) -> bool:
    """A relative, visible path to a note or a folder, not one of the never-withdrawn ones."""
    parts = path.split("/")
    if (path.startswith("/") or "\\" in path or "`" in path or never(path)
            or any(unicodedata.category(c) == "Cc" for c in path)):
        return False
    if path.endswith("/"):
        parts = parts[:-1]
    elif not path.endswith(".md"):
        return False
    return bool(parts) and not any(p in ("", ".", "..") or p.startswith(".") for p in parts)


def _bad_target(path: str) -> str:
    """Why ``path`` may not be withdrawn or kept, or "" when it may."""
    if path.endswith("/") and _too_wide(path) or path.split("/")[0] == "history":
        return (f"cannot use {path!r}: that is a whole area. Name one note, or a folder at least two levels "
                "deep such as projects/x/; history/ is never withdrawn")
    return ""


def parse(text: str) -> tuple[list[Entry], list[Entry], list[str], list[str]]:
    """(withdrawn, kept, history lines, problems). Unreadable lines in the first two sections are problems."""
    sections: dict[str, list] = {WITHDRAWN: [], KEPT: [], HISTORY: []}
    problems: list[str] = []
    headings = set()
    seen = set()
    current = None
    for raw in text.split("\n"):
        heading = _HEADING.match(raw)
        if heading:
            current = heading.group(1) if heading.group(1) in sections else None
            if current in headings:
                problems.append(raw.strip())
            if current:
                headings.add(current)
            continue
        line = raw.strip()
        if current is None or not line:
            continue
        if current == HISTORY:
            sections[HISTORY].append(line)
            continue
        m = _LINE.match(line)
        if not m or not _valid(m[1]) or _bad_target(m[1]) or (current, m[1]) in seen:
            problems.append(line)
            continue
        seen.add((current, m[1]))
        sections[current].append(Entry(*m.groups()))
    return sections[WITHDRAWN], sections[KEPT], sections[HISTORY], problems


def _block(lines: list[str]) -> str:
    return "".join(f"{line}\n" for line in lines) + ("\n" if lines else "")


def render(withdrawn: list[Entry], kept: list[Entry], history: list[str]) -> str:
    return (f"# Geri çekilenler\n\n{INTRO}\n\n"
            f"## {WITHDRAWN}\n{_block([e.line() for e in withdrawn])}"
            f"## {KEPT}\n{_block([e.line() for e in kept])}"
            f"## {HISTORY}\n{_block(history)}").rstrip("\n") + "\n"


def _span(lines: list[str], name: str) -> tuple[int, int] | None:
    """(heading index, index of the next heading or the end) of the first section called ``name``."""
    start = next((i for i, l in enumerate(lines) if (m := _HEADING.match(l)) and m.group(1) == name), None)
    if start is None:
        return None
    end = next((i for i in range(start + 1, len(lines)) if _HEADING.match(lines[i])), len(lines))
    return start, end


def _drop(lines: list[str], name: str, path: str) -> bool:
    """Remove every matching row, even in repeated sections or for a now-disallowed wide target."""
    inside = False
    kept = []
    for line in lines:
        if heading := _HEADING.match(line):
            inside = heading[1] == name
        if inside and (entry := _LINE.match(line.strip())) and entry[1] == path:
            continue
        kept.append(line)
    removed = len(kept) != len(lines)
    lines[:] = kept
    return removed


def _add(lines: list[str], name: str, line: str) -> None:
    """Add a line at the end of a section (before its trailing blank lines); add the section when it is missing."""
    span = _span(lines, name)
    if span is None:
        while lines and not lines[-1].strip():
            lines.pop()
        lines += ["", f"## {name}", line, ""]
        return
    at = span[1]
    while at > span[0] + 1 and not lines[at - 1].strip():
        at -= 1
    lines.insert(at, line)
    if at == span[1] and at < len(lines) - 1:  # the section was jammed against the next heading
        lines.insert(at + 1, "")


def _edited(text: str, steps) -> str:
    """The note with ``steps`` applied in place, so lines and text we do not understand (a hand-edited intro,
    an odd line) are never lost. A missing note starts from the fixed template."""
    lines = (text if text.strip() else render([], [], [])).split("\n")
    for step in steps:
        step(lines)
    while lines and not lines[-1].strip():
        lines.pop()
    return "\n".join(lines) + "\n"


class Covered(StoreError):
    """Restoring the requested note or folder would leave it withdrawn."""

    def __init__(self, path: str, parent: str):
        self.parent = parent
        super().__init__(f"{path} is still withdrawn by {parent}. Restore {parent} first.")


class Unreadable(StoreError):
    """The registry cannot be decoded: reads treat it as "nothing withdrawn", a change says why it stops."""


_warned = False


def _warn_once(message: str) -> None:
    """One short line per process: entries() runs several times per message."""
    global _warned
    if not _warned:
        _warned = True
        log.warning("%s; nothing is withdrawn", message)


class Recall:
    def __init__(self, store: Store):
        self.store = store

    def _parsed(self):
        """(parsed registry, its sha); empty when the note is missing. Raises on a real read error."""
        if not self.store.exists(RECALL):
            return ([], [], [], []), ""
        note = self._read()
        return parse(note.text), note.sha

    def _read(self):
        try:
            return self.store.read(RECALL)
        except UnicodeDecodeError as exc:
            raise Unreadable(f"{RECALL} is not valid UTF-8; fix or delete it") from exc
        except OSError as exc:
            raise Unreadable(f"cannot read {RECALL}") from exc

    def entries(self) -> tuple[list[Entry], list[Entry]]:
        """(withdrawn, kept), read once; ([], []) on any error, which is logged."""
        try:
            withdrawn, kept, _, _ = self._parsed()[0]
            return withdrawn, kept
        except Unreadable as exc:
            _warn_once(str(exc))
            return [], []
        except Exception:
            log.exception("recall registry unreadable; nothing is withdrawn")
            return [], []

    def problems(self) -> list[str]:
        try:
            return self._parsed()[0][3]
        except Unreadable as exc:
            _warn_once(str(exc))
            return [str(exc)]
        except Exception:
            log.exception("recall registry unreadable")
            return [f"cannot read {RECALL}"]

    @staticmethod
    def _find(withdrawn, kept, path: str) -> Entry | None:
        if never(path) or any(covers(k.path, path) for k in kept):
            return None
        return next((e for e in withdrawn if covers(e.path, path)), None)

    def withdrawn(self, path: str) -> Entry | None:
        """The withdrawn entry covering ``path``, unless a kept line covers it too or it is never withdrawn."""
        return self._find(*self.entries(), path)

    def finder(self) -> Callable[[str], Entry | None]:
        """``withdrawn`` for many paths: reads the registry once."""
        withdrawn, kept = self.entries()
        return lambda path: self._find(withdrawn, kept, path)

    def filter(self) -> Callable[[str], bool]:
        """True for a path that is NOT withdrawn; reads the registry once, for use as an index filter."""
        withdrawn, kept = self.entries()
        return lambda path: self._find(withdrawn, kept, path) is None

    # ---------- changes ----------
    def _covered(self, path: str) -> int:
        return sum(1 for p in self.store.list() if covers(path, p))

    def _raw(self) -> tuple[str, str]:
        """(text, sha) of the registry note; ("", "") when it does not exist yet."""
        if not self.store.exists(RECALL):
            return "", ""
        note = self._read()
        return note.text, note.sha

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
        if action in NEEDS_WHY and (bad := _bad_target(path)):  # a hand-written wide line can still be undone
            raise StoreError(bad)
        rel, _ = self.store.resolve(path + "x.md" if path.endswith("/") else path)
        target = rel.rsplit("/", 1)[0] + "/" if path.endswith("/") else rel

        def validate(_rel, _text):
            if self.store.write_guard:
                self.store.write_guard(target)

        day = now_local().strftime("%Y-%m-%d")
        text, sha = self._raw()
        section = WITHDRAWN if action in ("retract", "restore") else KEPT

        def remove(lines):
            if not _drop(lines, section, path):
                if action == "restore":
                    raise StoreError(f"{path} is not in the withdrawn list")
                if action == "unkeep":
                    raise StoreError(f"{path} is not marked permanent")

        steps = [remove]
        if action in NEEDS_WHY:
            steps.append(lambda ls: _add(ls, section, Entry(path, day, why).line()))
        steps.append(lambda ls: _add(ls, HISTORY, f"- {day} · {ACTIONS[action]} `{path}`"
                                     + (f": {why}" if why else "")))
        edited = _edited(text, steps)
        if action == "restore":
            withdrawn, kept, _, _ = parse(edited)
            if blocker := self._find(withdrawn, kept, path):
                raise Covered(path, blocker.path)
        notes = self._covered(path)  # before the write: nothing after it may fail the call
        try:
            note = self.store.write(RECALL, edited, sha, f"recall {action}: {path}", validate=validate)
        except Conflict as exc:
            raise Conflict(f"{RECALL} changed while this was being saved; try again") from exc
        display = learn.display_line(f"recall_{action}", path, learn.display_lang(why or path))
        return {"path": RECALL, "sha": note.sha, "notes": notes, "display": display,
                "notice": f"{path}: {ACTIONS[action]}; {learn.SHOW}"}

    def reopen_if_inside(self, path: str, reason: str) -> str | None:
        """A note was written inside a withdrawn topic: take every entry covering it off the list and say so in
        the history, one line each. Returns the first entry's path. Never raises: a write must not fail because
        of the registry."""
        if never(path):
            return None
        try:
            for _ in range(2):  # once more if a restore or another writer got in between
                text, sha = self._raw()
                withdrawn, kept, _, _ = parse(text)
                if any(covers(k.path, path) for k in kept):
                    return None
                hit = [e for e in withdrawn if covers(e.path, path)]
                if not hit:
                    return None
                day = now_local().strftime("%Y-%m-%d")
                steps = [lambda ls, e=e: _drop(ls, WITHDRAWN, e.path) for e in hit]
                steps += [lambda ls, e=e: _add(ls, HISTORY, f"- {day} · yeniden açıldı `{e.path}`: `{path}` yazıldı")
                          for e in hit]
                try:
                    self.store.write(RECALL, _edited(text, steps), sha, f"recall reopen: {hit[0].path} ({reason})")
                except Conflict:
                    continue
                return hit[0].path
            log.warning("could not reopen a withdrawn topic for %s: the registry kept changing", path)
        except Unreadable as exc:
            _warn_once(str(exc))
        except Exception:
            log.exception("could not reopen a withdrawn topic for %s", path)
        return None
