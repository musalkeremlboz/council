"""Flags on notes: an agent that finds a note wrong or out of date, and cannot fix it, marks it.

A flag is bound to the text of the sections it covers, as it was when the flag was set: each section is kept
as its heading and a hash of its text. Wherever such a section is handed to an agent again unchanged (the
per-message context, the start context, a search, a read), a warning goes with it. Once its text changes the
section is no longer flagged; a flag none of whose sections is left unchanged is dropped. Search order is not
touched: a flagged section is found as before, only with the warning.

Flags live in ``<data>/flags.json``, outside the vault (a flag is about a note, not a note), and the backup
keeps a copy (``Store._mirror``).
"""
from __future__ import annotations

import hashlib
import json
import logging
import os

from .index import chunks, find_section
from .store import MIRROR_DIR, Store, StoreError, now_local

FLAGS_FILE = "flags.json"
KINDS = {"wrong": "wrong", "stale": "out of date"}
WHY_MAX = 300


def _hash(text: str) -> str:
    return hashlib.sha256(text.strip().encode("utf-8")).hexdigest()[:16]


def _parts(text: str, heading: str) -> list[list[str]]:
    """The sections of a note a flag on ``heading`` covers ("" = the whole note), as [heading, hash]."""
    return [[h, _hash(body)] for h, body in chunks(text)
            if not heading or h == heading or h.startswith(heading + " > ")]


def warning(flag: dict) -> str:
    """The line an agent sees next to a flagged section."""
    where = f" (section {flag['section']})" if flag.get("section") else ""
    return (f"⚠ Flagged {KINDS.get(flag['kind'], flag['kind'])} on {flag['at'][:10]}{where}: {flag['why']}. "
            "Check it before relying on it; if you learn the truth, fix the note (the flag then drops).")


class Flags:
    def __init__(self, store: Store):
        self.store = store

    # ---------- file ----------

    def _load(self) -> list[dict]:
        path = self.store.data / FLAGS_FILE
        if not path.exists():  # a memory restored from its backup has only the copy the backup carried
            path = self.store.vault / MIRROR_DIR / FLAGS_FILE
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return []
        except (OSError, ValueError):
            logging.getLogger("council").exception("flags file not readable")
            return []
        return [f for f in data if isinstance(f, dict) and isinstance(f.get("parts"), list)] if isinstance(data, list) else []

    def _save(self, data: list[dict]) -> None:
        tmp = self.store.data / f".{FLAGS_FILE}.tmp"
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        os.replace(tmp, self.store.data / FLAGS_FILE)

    # ---------- what is still flagged ----------

    def _current(self, path: str, cache: dict) -> set[tuple[str, str]] | None:
        """The (heading, hash) of each section of the note as it is now; None when the note is gone."""
        if path not in cache:
            try:
                cache[path] = {(h, _hash(b)) for h, b in chunks(self.store.read(path).text)}
            except StoreError:
                cache[path] = None
        return cache[path]

    def live(self) -> list[dict]:
        """The flags at least one of whose sections is unchanged, each with only those sections in ``parts``."""
        out, cache = [], {}
        for f in self._load():
            now = self._current(f["path"], cache)
            parts = [p for p in f["parts"] if now and tuple(p) in now]
            if parts:
                out.append({**f, "parts": parts})
        return out

    def on(self, path: str, heading: str, text: str, flags: list[dict] | None = None) -> list[dict]:
        """The flags on one section as it is handed out (a search hit: path, heading, text)."""
        key = [heading, _hash(text)]
        return [f for f in (self._load() if flags is None else flags) if f["path"] == path and key in f["parts"]]

    def in_note(self, path: str, text: str, heading: str | None = None) -> list[dict]:
        """The flags on a note as read: the whole of ``text``, or only the section ``heading`` of it."""
        now = {(h, _hash(b)) for h, b in chunks(text) if heading is None or h == heading}
        return [f for f in self._load() if f["path"] == path and any(tuple(p) in now for p in f["parts"])]

    # ---------- setting and clearing ----------

    def set(self, path: str, section: str, kind: str, why: str, session: str = "") -> dict:
        """Flag a note, or one section of it, as ``wrong`` or ``stale``; ``clear`` takes a flag off again.

        The same note and section flagged again replaces the earlier flag. Flags that no longer cover any
        unchanged section are dropped from the file here.
        """
        with self.store._locked():
            if self.store.write_guard:
                self.store.write_guard(self.store.resolve(path)[0])
            return self._set(path, section, kind, why, session)

    def _set(self, path, section, kind, why, session):
        kind = (kind or "").strip().lower()
        if kind not in (*KINDS, "clear"):
            raise StoreError("kind must be wrong, stale or clear")
        why = " ".join((why or "").split())[:WHY_MAX]
        if kind != "clear" and not why:
            raise StoreError("say why: what is wrong or out of date, and what you know instead if anything")
        note = self.store.read(path)
        heading = ""
        if isinstance(section, str) and section.strip():
            found = find_section(note.text, section)
            if found is None:
                raise StoreError(f"no section {section.strip()!r} in {note.path}")
            heading = found["heading"]
        kept = [f for f in self.live() if not (f["path"] == note.path and f.get("section", "") == heading)]
        if kind == "clear":
            self._save(kept)
            return {"path": note.path, "section": heading, "cleared": True}
        parts = _parts(note.text, heading)
        if not parts:
            raise StoreError("that part of the note is empty: nothing to flag")
        flag = {"path": note.path, "section": heading, "kind": kind, "why": why,
                "at": now_local().strftime("%Y-%m-%d %H:%M"), "session": (session or "")[:64], "parts": parts}
        self._save([*kept, flag])
        return {"path": note.path, "section": heading, "kind": kind, "sections": len(parts), "warning": warning(flag)}


def flag_lines(store: Store, hits: list[dict]) -> dict[int, list[str]]:
    """For each hit (by position) that is flagged, its warning lines. Never raises: a warning is an extra."""
    try:
        f = Flags(store)
        flags = f._load()
        if not flags:
            return {}
        out = {}
        for i, h in enumerate(hits):
            if on := f.on(h["path"], h.get("heading", ""), h["text"], flags):
                out[i] = [warning(x) for x in on]
        return out
    except Exception:
        logging.getLogger("council").exception("flag warnings left out")
        return {}


def report(store: Store) -> list[dict]:
    """`council check flags`: the flags still in force, oldest first."""
    return sorted(Flags(store).live(), key=lambda f: f.get("at", ""))


def render(flags: list[dict]) -> str:
    if not flags:
        return "flags: none\n"
    lines = [f"flags: {len(flags)} note part(s) marked wrong or out of date"]
    for f in flags:
        where = f["path"] + (f" › {f['section']}" if f.get("section") else "")
        lines.append(f"  {f['at']}  {f['kind']:5}  {where}\n      {f['why']}")
    return "\n".join(lines) + "\n"
