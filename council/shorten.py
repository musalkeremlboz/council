"""Keeps the notes every session pays for from growing: finds the ones over their size and has the agent at work
rewrite their longest lines, without a question to the user.

An agent only rewrites lines, one by one. It cannot drop one, and the memory refuses a rewrite that loses a
command, link or note path, the "not" of a rule or one of its points, or brings in something the old line did
not say. The old lines
are kept word for word in ``shortened/``, and an undo puts them back.
"""
from __future__ import annotations

import logging
import re
import time
import uuid

from .index import fold
from .learn import (SESSION_KEY, SHOW, Learning, _Held, _stems, as_skill, display_lang, display_line, find_secret,
                    is_skill)
from .librarian import LONG_CHARS
from .store import CORE, RULES, THREADS, Store, StoreError, now_local, sha_of

log = logging.getLogger("council")

KEPT_DIR = "shortened"  # the lines as they were; search finds them, no session is given them unasked
RULES_LONG = 6000  # a project's rules are read whole when its work starts
LINE_MIN = 80  # a shorter line has nothing to give
OFFER = 3  # the lines offered hold this many times what has to go
ROOM = 0.95  # the notes every session starts with are brought down to this share of what they may take together
CUT_MIN = 0.05  # a rewrite that stops short of the goal must take this share off; asking for more costs meaning
LINE_LEFT = 0.25  # a line keeps at least this share of its length
SAME_WORDS = 0.6  # this share of a new line's words must come from the old one
REGROWN = 1.10  # a note once shortened is asked for again only when it has grown past this much of what was left
HANDED = 2 * 3600  # seconds one session has for it before another is asked

_LEAD = re.compile(r"\s*(?:[-*+]\s+|\d+[.)]\s+)?(?:\d{4}-\d{2}-\d{2}(?:/\d{2}-\d{2}| \d{2}:\d{2})?:\s+)*")
_KEEP = re.compile(r"`[^`\n]+`|https?://[^\s<>\")\]`]+|\[\[[^\]\n]+\]\]")
_NUMBER = re.compile(r"\d+")
_NOT = re.compile(r"\b(?:degil\w*|yok\w*|hic\w*|asla|yasak\w*|not|never|no|none|without|\w{2,}m[ae]z\w*)\b|n['’]t\b")
_NOT_SAID = re.compile(_NOT.pattern + r"|\b\w{2,}m[ae](?:y[ai]n(?:iz)?|sin|dan|den)?\b|\b(?:only|yalniz\w*|sadece)\b")


_ASIDE = re.compile(r"\([^()]*\)|\"[^\"\n]*\"|“[^”\n]*”")  # background and quotes: these may go
_POINT = re.compile(r"[,;:]\s|[.!?](?:\s|$)|\s[·–—]\s")


def _active(text: str) -> str:
    m = re.search(r"^## Closed\b", text, re.M)
    return text[:m.start()] if m else text


def _start_size(path: str, text: str) -> int:
    return len((_active(text) if path == THREADS else text).strip())


def _start_goal(store: Store, path: str, size: int) -> int:
    """What a note every session starts with should come down to. The three share one room: when together they
    take more, each one over its own share gives up its part of what is too much, and no more than that."""
    from .context import START_BUDGET, TARGETS  # not at the top: context asks this module what is due
    sizes = {p: _start_size(p, store.read(p).text) if store.exists(p) else 0 for p in TARGETS} | {path: size}
    over = {p: max(0, n - int(START_BUDGET * TARGETS[p])) for p, n in sizes.items()}
    much = sum(sizes.values()) - START_BUDGET * sum(TARGETS.values()) * ROOM
    return size - int(min(over[path], much * over[path] / sum(over.values()))) if much > 0 and over[path] else size


def measure(path: str, text: str, store: Store) -> tuple[int, int] | None:
    """(size, goal) of a note that has a size to keep, else None."""
    if path in (CORE, RULES, THREADS):
        size = _start_size(path, text)
        return size, _start_goal(store, path, size)
    if is_skill(path):
        f = as_skill(path, text)
        return (sum(len(f[k]) for k in ("steps", "pitfalls", "learned_from")), LONG_CHARS) if f else None
    if path.startswith("projects/") and path.endswith("/rules.md"):
        return len(text.strip()), RULES_LONG
    return None


def _lines(path: str, text: str) -> dict[int, tuple[str, str]]:
    """The lines that may be rewritten, by number: what the memory keeps as it is (bullet, date) and the words."""
    rows = (_active(text) if path == THREADS else text).split("\n")
    out, fence, body = {}, False, not is_skill(path)
    for i, row in enumerate(rows, 1):
        if row.lstrip().startswith("```"):
            fence = not fence
            continue
        body = body or row.startswith("## ")  # a skill's title and fields are not its text
        if fence or not body or re.match(r"\s*(?:#|\||>)", row):
            continue
        lead = _LEAD.match(row).group()
        if len(row) - len(lead) >= LINE_MIN:
            out[i] = (lead, row[len(lead):].rstrip())
    return out


def problem(old: str, new: str) -> str:
    """Why ``new`` may not stand for ``old``; "" when it may."""
    if "\n" in new or not new:
        return "one line, not empty"
    if len(new) >= len(old):
        return "not shorter than it was"
    if len(new) < len(old) * LINE_LEFT:
        return "too little is left of it"
    if lost := [k for k in dict.fromkeys(_KEEP.findall(old)) if k not in new]:
        return "lost " + ", ".join(lost)
    if made := [n for n in _NUMBER.findall(new) if n not in _NUMBER.findall(old)]:
        return "a number the old line does not have: " + ", ".join(made)
    if _NOT.search(fold(_KEEP.sub(" ", old))) and not _NOT_SAID.search(fold(_KEEP.sub(" ", new))):
        return "the old line says what not to do or what is not so; the new one must say it too"
    held = _Held(_stems(new) | set(re.findall(r"\w+", fold(new))))
    points = [p.strip() for p in _POINT.split(_ASIDE.sub(" ", _KEEP.sub(" ", old))) if p and p.strip()]
    if gone := [p for p in points if (w := _stems(p)) and not any(held.hit(x) for x in w)]:
        return "nothing is left of: " + "; ".join(gone)
    words, held = _stems(_KEEP.sub(" ", new)), _Held(_stems(old))
    if words and sum(held.hit(w) for w in words) < len(words) * SAME_WORDS:
        return "mostly words the old line does not have: say the same thing, shorter"
    return ""


class Shortener:
    def __init__(self, store: Store):
        self.store, self.learning = store, Learning(store)

    @staticmethod
    def _own(state: dict) -> dict:
        own = state.get("shorten")
        if not isinstance(own, dict):
            own = state["shorten"] = {}
        if not isinstance(own.get("left"), dict):
            own["left"] = {}
        return own

    def _grown(self, path: str, size: int, state: dict) -> bool:
        left = self._own(state)["left"].get(path)
        return not isinstance(left, (int, float)) or size > left * REGROWN

    def _over(self, path: str, state: dict) -> tuple[int, int] | None:
        try:
            m = measure(path, self.store.read(path).text, self.store)
        except StoreError:
            return None
        return m if m and m[0] > m[1] and self._grown(path, m[0], state) else None

    # ---------- who is asked, and when ----------

    def notice(self) -> str:
        """What a starting session is asked to do about the notes every session starts with, or "". One session
        at a time is asked. Never raises: the start context must be served."""
        if self.store.readonly:
            return ""
        try:
            over = {p: m for p in (CORE, RULES, THREADS) if (m := self._over(p, self.learning._load()))}
            if not over:
                return ""
            with self.store._locked():
                state = self.learning._load()
                own, now = self._own(state), time.time()
                asked = own.get("asked")
                if isinstance(asked, (int, float)) and 0 <= now - asked < HANDED:
                    return ""
                own["asked"] = now
                self.learning._save(state)
            sizes = "; ".join(f"{p} is {size} chars (goal {goal})" for p, (size, goal) in over.items())
            return (f"{sizes}. Every session starts with these notes. When the user's own request is done, and before "
                    f"your last answer, shorten them yourself: council_shorten(path) gives the lines to rewrite. Do not "
                    "ask the user and do not offer it; end your reply with the `display` line it returns.")
        except Exception:
            log.exception("the size notice was left out")
            return ""

    def hint(self, path: str, text: str) -> str:
        """What an agent that opened a long skill or a project's rules is asked to do with it, or ""."""
        if path in (CORE, RULES, THREADS) or self.store.readonly:
            return ""
        m = measure(path, text, self.store)
        if not m or m[0] <= m[1] or not self._grown(path, m[0], self.learning._load()):
            return ""
        return (f"This note is long ({m[0]} chars, goal {m[1]}). Once you have used it, shorten it with "
                "council_shorten(path). Do not ask the user about it.")

    # ---------- the work ----------

    def apply(self, path: str, lines: dict | None = None, sha: str = "", session: str = "") -> dict:
        note = self.store.read(path)
        path = note.path
        m = measure(path, note.text, self.store)
        if m is None:
            raise StoreError("only core.md, rules.md, threads.md, a project's rules.md and skills have a size to keep")
        size, goal = m
        there = _lines(path, note.text)
        if not lines:
            return self._offer(note, size, goal, there)
        if sha != note.sha:
            raise StoreError(f"{path} is not at this sha (it is {note.sha}): call council_shorten(path) again")
        rows, wrong, pairs = note.text.split("\n"), {}, []
        for number, new in lines.items():
            n = int(number) if str(number).strip().isdigit() else 0
            if n not in there or not isinstance(new, str):
                wrong[str(number)] = "not a line that may be rewritten"
                continue
            lead, old = there[n]
            new = new.strip()
            new = new.removeprefix(lead.strip()).strip() if lead.strip() else new
            if why := problem(old, new):
                wrong[str(number)] = why
                continue
            pairs.append([lead + new, rows[n - 1]])
            rows[n - 1] = lead + new
        if wrong:
            return {"error": "nothing written: some lines may not stand for the old ones", "lines": wrong}
        text = "\n".join(rows)
        if (left := measure(path, text, self.store)) is None or find_secret("\n".join(new for new, _ in pairs)):
            raise StoreError("refused: the note would no longer be what it is, or holds what looks like a secret")
        if left[0] > goal and left[0] > size * (1 - CUT_MIN):
            return {"error": f"nothing written: {size} chars would become {left[0]}, the goal is {goal}. "
                             f"Rewrite more of the lines; {int(size * (1 - CUT_MIN))} will do if less would lose meaning"}
        kept = self._write(path, note.sha, text, pairs)
        self.learning._record({"id": uuid.uuid4().hex[:8], "ts": now_local().isoformat(timespec="seconds"),
                               "kind": "shortened", "path": path, "pairs": pairs, "session": session[:SESSION_KEY],
                               "undone": False})
        self._remember(path, left[0])
        return {"path": path, "sha": sha_of(text), "chars": left[0], "was": size, "goal": goal, "old_lines": kept,
                "display": display_line("shortened", f"{path} · {size} → {left[0]}", display_lang(note.text)),
                "notice": f"Shortened {path}; {SHOW}"}

    @staticmethod
    def _offer(note, size: int, goal: int, there: dict) -> dict:
        head = {"path": note.path, "sha": note.sha, "chars": size, "goal": goal}
        if size <= goal:
            return {**head, "notice": "This note is within its size: nothing to do."}
        need, given = (size - goal) * OFFER, {}
        for n in sorted(there, key=lambda n: -len(there[n][1])):
            if need <= 0:
                break
            given[n] = there[n][1]
            need -= len(there[n][1])
        return {**head, "lines": {str(n): given[n] for n in sorted(given)}, "notice": (
            f"Take {size - goal} characters off, or as many as you can without losing meaning. Send back the lines you rewrite as {{number: new text}} with "
            "this sha. Say the same thing in fewer words, in the note's language: no new facts; keep every point (each "
            "thing in a list too), `code`, link and note path, and every \"not\". Bullets and dates stay by themselves, and lines you leave out "
            "stay as they are. The old lines are kept, so quotes and background may go.")}

    def _write(self, path: str, sha: str, text: str, pairs: list) -> str:
        t = now_local()
        archive = f"{KEPT_DIR}/{t:%Y-%m}.md"
        with self.store._locked():
            if self.store.read(path).sha != sha:
                raise StoreError(f"{path} changed meanwhile: call council_shorten(path) again")
            old = (self.store.read(archive).text if self.store.exists(archive)
                   else f"# Lines before they were shortened, {t:%Y-%m}\n")
            entry = f"\n## {t:%Y-%m-%d %H:%M} · {path}\n\n" + "\n".join(was for _, was in pairs) + "\n"
            self.store._write_many({path: text, archive: old.rstrip("\n") + "\n" + entry}, f"shorten {path}")
        return archive

    def _remember(self, path: str, size: int) -> None:
        with self.store._locked():
            state = self.learning._load()
            self._own(state)["left"][path] = size
            self.learning._save(state)

    def undo(self, entry: dict) -> dict:
        """Put the old lines back, each in the place of the line that replaced it; whatever else changed stays."""
        path, pairs = entry["path"], entry["pairs"]
        note = self.store.read(path)
        rows = note.text.split("\n")
        if any(rows.count(new) != 1 for new, _ in pairs):
            raise StoreError(f"{path} changed since it was shortened; not undoing it. The old lines are in {KEPT_DIR}/")
        for new, was in pairs:
            rows[rows.index(new)] = was
        text = "\n".join(rows)
        self.store.write(path, text, note.sha, f"undo shorten: {path}")
        if m := measure(path, text, self.store):
            self._remember(path, m[0])  # the user wants it this long: not asked for again until it grows
        return {"undone": "shortened", "path": path, "display": display_line("undone", path, display_lang(text)),
                "notice": f"The old lines are back in {path}; {SHOW}"}
