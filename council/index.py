"""Full-text index over the vault (SQLite FTS5). Derived data: safe to delete and rebuild."""

from __future__ import annotations

import hashlib
import math
import os
import re
import sqlite3
import threading
from collections.abc import Callable
from pathlib import Path

_WORD = re.compile(r"[\w]+", re.UNICODE)
_FOLD = str.maketrans("ıİçÇğĞöÖşŞüÜâÂîÎûÛ", "iIcCgGoOsSuUaAiIuU")
_ITEM = re.compile(r"^(?:[-*+] |\d+[.)] )")
MAX_CHUNK = 700
ABSENT_WORDS = 40  # different words of one query that absent() looks up
CHUNKER = "2"  # bump when chunks() changes shape; indexes built by another version rebuild themselves

# Filler words (folded) that say nothing about the topic of a message.
STOP = frozenset("""ve veya ile bir bu su o da de mi mu ne nasil neden niye nicin kac hangi hangisi icin gibi ama fakat
cok daha en ben sen biz siz onlar bana beni benim var yok evet hayir tamam olur sonra simdi her hic ki ise
kadar gore neler nerede neydi nedir midir ya the a of to in is""".split())


def fold(text: str) -> str:
    """Lowercase and strip Turkish/Latin diacritics so 'şifresiz' matches 'sifresiz'."""
    return text.translate(_FOLD).lower()


def chunks(text: str) -> list[tuple[str, str]]:
    """Split a note into (heading path, body) sections at Markdown headings."""
    out: list[tuple[str, str]] = []
    stack: list[str] = []
    buf: list[str] = []

    def flush():
        body = "\n".join(buf).strip()
        if body:
            out.extend((" > ".join(stack), piece) for piece in _split(body))
        buf.clear()

    in_fence = False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
        m = None if in_fence else re.match(r"^(#{1,4})\s+(.*)", line)
        if m:
            flush()
            level = len(m.group(1))
            stack[:] = stack[: level - 1] + [m.group(2).strip()]
            buf.append(line)
        else:
            buf.append(line)
    flush()
    return out or [("", text.strip())]


_HEADING = re.compile(r"^(#{1,4})\s+(.*)")


def sections(text: str) -> list[dict]:
    """A note cut at the headings ``chunks`` cuts it at: ``heading`` (the path search hits carry), ``level`` and
    ``text``, the heading line with what follows up to the next heading. Text before the first heading is a
    section with no heading. Joined, the texts are the note."""
    out: list[dict] = []
    stack: list[str] = []
    start = pos = 0
    cur = {"heading": "", "level": 0}
    in_fence = False
    for line in text.splitlines(keepends=True):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
        m = None if in_fence else _HEADING.match(line)
        if m:
            if pos > start:
                out.append({**cur, "text": text[start:pos]})
            level = len(m.group(1))
            stack[:] = stack[: level - 1] + [m.group(2).strip()]
            cur, start = {"heading": " > ".join(stack), "level": level}, pos
        pos += len(line)
    if pos > start or not out:
        out.append({**cur, "text": text[start:]})
    return out


def outline(text: str) -> list[dict]:
    """The headings of a note in order, each with the size of its own text."""
    return [{"heading": s["heading"], "level": s["level"], "chars": len(s["text"])} for s in sections(text)]


OUTLINE_CHARS = 5000  # an outline is there to spare the reader the note; one of 900 headings was 90,000 characters
PART_CHARS = 12000  # aimed at for one part of a very long text
_DATED = re.compile(r"^(?:#{1,4}|[-*]) (\d{4}-\d{2}-\d{2}(?: \d{2}:\d{2})?)", re.M)


def newest_last(text: str) -> bool:
    """Whether a text of dated entries grows at its end, as the log does."""
    dates = _DATED.findall(text)
    return bool(dates) and dates[-1] > dates[0]


def short_outline(text: str) -> tuple[list[dict], int]:
    """``outline`` kept to ``OUTLINE_CHARS``, and how many headings it leaves out. The deepest levels go first, their
    size counted with the heading above; then the older end of dated entries, or else the end of the note."""
    rows = outline(text)
    total, size = len(rows), lambda rs: sum(len(r["heading"]) + 40 for r in rs)
    while size(rows) > OUTLINE_CHARS and (deepest := max(r["level"] for r in rows)) > 1:
        kept: list[dict] = []
        for r in rows:
            if r["level"] < deepest:
                kept.append(dict(r))
            elif kept:
                kept[-1]["chars"] += r["chars"]
        if len(kept) < 5:  # nothing would be left to choose from
            break
        rows = kept
    if size(rows) > OUTLINE_CHARS:
        late, room, kept = newest_last(text), OUTLINE_CHARS, []
        for r in reversed(rows) if late else rows:
            room -= len(r["heading"]) + 40
            if room < 0:
                break
            kept.append(r)
        rows = kept[::-1] if late else kept
    return rows, total - len(rows)


def _atoms(text: str) -> list[str]:
    """Pieces a part may be made of: whole sections, and of a long section its list items, paragraphs or lines."""
    out: list[str] = []
    most = PART_CHARS // 2
    for s in sections(text):
        if len(s["text"]) <= most:
            out.append(s["text"])
            continue
        cur, in_fence, blank = "", False, False
        for line in s["text"].splitlines(keepends=True):
            starts = not in_fence and (blank or _ITEM.match(line))
            if cur and (starts or len(cur) + len(line) > most):
                out.append(cur)
                cur = ""
            if line.lstrip().startswith("```"):
                in_fence = not in_fence
            blank = not line.strip()
            while len(line) > most:  # one line as long as a note
                cut = line.rfind(" ", most // 2, most) + 1 or most
                out.append(line[:cut])
                line = line[cut:]
            cur += line
        if cur:
            out.append(cur)
    return out


def parts(text: str) -> list[str]:
    """A long text in parts of about ``PART_CHARS``, cut between sections or list items. Joined, they are the text."""
    n = max(1, round(len(text) / PART_CHARS))
    out, pos = [""] * n, 0
    for atom in _atoms(text):
        out[min(n - 1, int((pos + len(atom) / 2) / max(1, len(text)) * n))] += atom
        pos += len(atom)
    return [p for p in out if p] or [text]


def _heading_key(heading: str) -> str:
    return " ".join(fold(heading).lstrip("#").split())


def find_section(text: str, asked: str) -> dict | None:
    """The section ``asked`` for: by its whole heading path, else by its title, else by the end of its path.
    Case, Turkish letters and leading ``#`` do not matter; of headings that repeat, the first. With it come
    the headings under it (``subsections``), which are not part of its text."""
    key = _heading_key(asked)
    if not key:
        return None
    secs = [s for s in sections(text) if s["heading"]]
    keys = [_heading_key(s["heading"]) for s in secs]
    tests = (lambda k: k == key, lambda k: k.split(" > ")[-1] == key, lambda k: k.endswith(" > " + key))
    for test in tests:
        for i, k in enumerate(keys):
            if test(k):
                under = []
                for s in secs[i + 1:]:
                    if s["level"] <= secs[i]["level"]:
                        break
                    under.append(s["heading"])
                return {**secs[i], "subsections": under}
    return None


def _split(body: str, max_len: int = MAX_CHUNK) -> list[str]:
    """Cut an oversized section at its top-level list items; every piece repeats the heading line."""
    if len(body) <= max_len:
        return [body]
    lines = body.splitlines()
    head = lines[:1] if lines[0].startswith("#") else []
    items, cur, in_fence = [], [], False
    for line in lines[len(head):]:
        if not in_fence and _ITEM.match(line) and any(x.strip() for x in cur):
            items.append("\n".join(cur))
            cur = []
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
        cur.append(line)
    items.append("\n".join(cur))
    room = max_len - sum(len(x) + 1 for x in head)
    pieces, group, size = [], [], 0
    for item in items:
        if group and size + len(item) + 1 > room:
            pieces.append("\n".join(head + group).strip())
            group, size = [], 0
        group.append(item)
        size += len(item) + 1
    pieces.append("\n".join(head + group).strip())
    return pieces


# What a request is worded with, not what it is about ("bunu yapabilir misin, istiyorum"). Rare in notes, so
# each one that does occur would outweigh the subject. Dropped wherever STOP is.
FILLER = frozenset("""bunu bunun buna bunlar bunlari sunu sunun onu onun ona sey seyi seyler istiyorum istiyoruz istiyor
isterim yapabilir yapabiliriz yapabilirim yapabilirsin edebilir edebiliriz olabilir lazim gerek gerekiyor gerekir misin
misiniz musun musunuz miyim miyiz peki ayrica yani zaten lutfen sana bize size seni bizi diye""".split())
NOTE_STEM = 6  # longest stem a note search matches on: "bağlanmasını" must find "bağlantısı"


def note_query(q: str, content_only: bool = False) -> str:
    """FTS5 query for searching notes: the words of ``q`` that say what it is about.

    Stop words and request words are left out. When nothing else is in ``q``, a search asked for uses
    every word it was given; ``content_only`` (deciding what to send unasked) then searches nothing.

    Long words match on a shorter stem than ``build_query`` uses. Both choices were measured on the owner's
    saved questions and on the older 44-question set. Skills keep ``build_query``.
    """
    return " OR ".join(f'"{s}"*' for s in _subject_stems(q, content_only))


def _subject_stems(q: str, content_only: bool = False) -> list[str]:
    """The stems ``note_query`` searches for, each once, in the order written."""
    words = [w for w in _WORD.findall(fold(q)) if len(w) >= 2]
    about = [w for w in words if w not in STOP and w not in FILLER]
    if not about and not content_only:
        about = words
    return list(dict.fromkeys(_note_stem(w) for w in about))


def _note_stem(w: str) -> str:
    return _stem(w)[:NOTE_STEM]


# ---------- synonyms ----------
# One note holds lines like "- iş = memur = görev". A search finds what it finds today, in the same order; when a
# word of the query is in such a line, the sections its synonyms find are added after those, at most
# SYNONYM_EXTRA, each marked with the synonym that brought it ("via").
SYNONYMS_NOTE = "knowledge/esanlamlar.md"
SYNONYM_EXTRA = 3
SHORT_TERM = 3  # a term this short or shorter matches only the whole word: "iş" must not find "istiyorum"
SYNONYM_TERM_WORDS = 3  # a longer "term" is a sentence that holds "=", not a synonym


def parse_synonyms(text: str) -> list[list[str]]:
    """The groups of a synonyms note, each a list of folded terms in the order written. A line is a group
    when ``=`` separates at least two terms of at most SYNONYM_TERM_WORDS words each; headings, code blocks and
    other lines (a sentence that happens to hold ``=``) are left out. Groups that share a term are one group."""
    groups: list[list[str]] = []
    in_fence = False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence or line.lstrip().startswith("#") or "=" not in line:
            continue
        body = _ITEM.sub("", line.strip())
        terms = list(dict.fromkeys(t for t in (" ".join(_WORD.findall(fold(x))) for x in body.split("=")) if t))
        if len(terms) < 2 or any(len(t.split()) > SYNONYM_TERM_WORDS for t in terms):
            continue
        merged = [g for g in groups if set(g) & set(terms)]
        for g in merged:
            groups.remove(g)
        groups.append(list(dict.fromkeys([t for g in merged for t in g] + terms)))
    return groups


def _term_in(term: str, words: list[str]) -> bool:
    """Is ``term`` (folded, one or more words) among ``words`` the way search would match it."""
    parts = term.split()

    def same(w: str, t: str) -> bool:
        return w == t if len(t) <= SHORT_TERM else w.startswith(_note_stem(t))

    return any(all(same(words[i + j], t) for j, t in enumerate(parts)) for i in range(len(words) - len(parts) + 1))


def _term_query(term: str) -> str:
    parts = term.split()
    if len(parts) > 1:
        return '"' + " ".join(parts) + '"'
    return f'"{term}"' if len(term) <= SHORT_TERM else f'"{_note_stem(term)}"*'


def synonyms_for(q: str, groups: list[list[str]], content_only: bool = False) -> list[str]:
    """The synonyms of the words of ``q`` that ``q`` does not already hold, in the order written.

    Every word of ``q`` is looked up, stop words too: folded, "iş" is the stop word "is", and a term in the
    note was put there on purpose. ``content_only`` is accepted for symmetry with ``note_query``.
    """
    about = [w for w in _WORD.findall(fold(q)) if len(w) >= 2]
    out: list[str] = []
    for g in groups:
        if any(_term_in(t, about) for t in g):
            out.extend(t for t in g if not _term_in(t, about) and t not in out)
    return out


def excerpt(text: str, q: str, size: int) -> str:
    """At most ``size`` characters of ``text``: the stretch where most different words of ``q`` occur.

    Words are matched the way ``note_query`` matches them. Cut ends are marked with "…". When no word of
    ``q`` is in ``text`` (the heading matched), the start is kept.
    """
    if len(text) <= size:
        return text
    stems = {_note_stem(w) for w in _WORD.findall(fold(q)) if len(w) >= 2}
    found = [(m.start(), stem) for m in _WORD.finditer(text) for stem in stems if fold(m.group()).startswith(stem)]
    start, most = 0, 0
    for pos, _ in found:
        a = max(0, pos - size // 4)  # a little of what comes before the first word
        count = len({stem for at, stem in found if a <= at < a + size})
        if count > most:
            start, most = a, count
    start = min(start, len(text) - size)
    return ("… " if start else "") + text[start:start + size].strip() + (" …" if start + size < len(text) else "")


def build_query(q: str, content_only: bool = False) -> str:
    """FTS5 query for ``q`` with the stems skill matching was measured with (``council.learn``); notes are
    searched with ``note_query``. ``content_only`` drops filler words."""
    terms = []
    for w in _WORD.findall(fold(q)):
        if len(w) < 2 or (content_only and w in STOP):
            continue
        terms.append(f'"{_stem(w)}"*')
    return " OR ".join(terms)


def _stem(w: str) -> str:
    """Agglutinative languages (Turkish) add suffixes; match on a stem prefix."""
    return w if len(w) < 6 else w[: max(5, len(w) - 3)]


def note_paths(vault):
    """The vault path of every note. Never descends into Git objects, hidden metadata or a linked folder.

    The service asks for this every two seconds, so it takes what a directory listing already says about each
    entry instead of asking the disk again file by file."""
    folders = [("", os.fspath(vault))]
    while folders:
        prefix, folder = folders.pop()
        try:
            with os.scandir(folder) as listing:
                entries = list(listing)
        except FileNotFoundError:  # gone since its parent was listed
            continue
        for entry in entries:
            if entry.name.startswith("."):
                continue
            if entry.is_dir(follow_symlinks=False):
                folders.append((f"{prefix}{entry.name}/", entry.path))
            elif entry.name.endswith(".md") and entry.is_file(follow_symlinks=False):
                yield prefix + entry.name


class Index:
    def __init__(self, path: Path, readonly: bool = False):
        """``readonly`` opens an existing index as it is: nothing is created, reset or written."""
        self.path = Path(path)
        self._lock = threading.RLock()
        self._stamps = {}
        self._synonyms: tuple[str | None, list[list[str]]] = (None, [])
        if readonly:
            if not self.path.is_file():
                raise FileNotFoundError(str(self.path))
            self.db = sqlite3.connect(f"{self.path.resolve().as_uri()}?mode=ro", uri=True, check_same_thread=False)
            return
        self.db = sqlite3.connect(self.path, check_same_thread=False)
        self.db.executescript(
            """
            CREATE TABLE IF NOT EXISTS files(path TEXT PRIMARY KEY, sha TEXT NOT NULL);
            CREATE VIRTUAL TABLE IF NOT EXISTS chunks USING fts5(
                path UNINDEXED, heading, body, folded, tokenize='unicode61 remove_diacritics 2'
            );
            CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT NOT NULL);
            """
        )
        built = self.db.execute("SELECT value FROM meta WHERE key='chunker'").fetchone()
        if not built or built[0] != CHUNKER:
            with self.db:  # chunk shape changed: forget everything, the next sync() re-reads the notes
                self.db.execute("DELETE FROM files")
                self.db.execute("DELETE FROM chunks")
                self.db.execute("INSERT OR REPLACE INTO meta VALUES('chunker', ?)", (CHUNKER,))

    def update_file(self, rel: str, text: str) -> None:
        sha = hashlib.sha256(text.encode("utf-8")).hexdigest()
        with self._lock, self.db:
            self.db.execute("DELETE FROM chunks WHERE path=?", (rel,))
            for heading, body in chunks(text):
                self.db.execute(
                    "INSERT INTO chunks(path, heading, body, folded) VALUES(?,?,?,?)",
                    (rel, heading, body, fold(heading + "\n" + body)),
                )
            self.db.execute("INSERT OR REPLACE INTO files(path, sha) VALUES(?,?)", (rel, sha))

    def remove_file(self, rel: str) -> None:
        with self._lock, self.db:
            self.db.execute("DELETE FROM chunks WHERE path=?", (rel,))
            self.db.execute("DELETE FROM files WHERE path=?", (rel,))

    def invalidate(self):
        with self._lock:
            self._stamps.clear()

    def _scan(self, vault, incremental=False):
        known = dict(self.db.execute("SELECT path, sha FROM files"))
        stamps, changes = {}, {}
        base = os.fspath(vault)
        for rel in note_paths(vault):
            f = os.path.join(base, rel)
            try:
                stat = os.stat(f)
                stamp = (stat.st_mtime_ns, stat.st_ctime_ns, stat.st_size, stat.st_ino)
                stamps[rel] = stamp
                if incremental and rel in known and self._stamps.get(rel) == stamp:
                    continue
                text = Path(f).read_text(encoding="utf-8", errors="replace")
            except FileNotFoundError:
                stamps.pop(rel, None)
                continue
            if known.get(rel) != hashlib.sha256(text.encode("utf-8")).hexdigest():
                changes[rel] = text
        return stamps, changes, known.keys() - stamps.keys()

    def lag(self, vault):
        with self._lock:
            _, changed, removed = self._scan(vault)
            return len(changed) + len(removed)

    def sync(self, vault: Path, incremental=False) -> int:
        """Publish stamps only after every update succeeded. Failed scans can be retried."""
        with self._lock:
            stamps, changes, removed = self._scan(vault, incremental)
            for rel, text in changes.items():
                self.update_file(rel, text)
            for rel in removed:
                self.remove_file(rel)
            self._stamps = stamps
            return len(changes) + len(removed)

    def synonym_groups(self) -> list[list[str]]:
        """The groups of the synonyms note as the index holds it; read again only when the note changed."""
        with self._lock:
            row = self.db.execute("SELECT sha FROM files WHERE path=?", (SYNONYMS_NOTE,)).fetchone()
            sha = row[0] if row else None
            if sha == self._synonyms[0]:
                return self._synonyms[1]
            bodies = [b for (b,) in self.db.execute("SELECT body FROM chunks WHERE path=? ORDER BY rowid",
                                                    (SYNONYMS_NOTE,))] if sha else []
        groups = parse_synonyms("\n".join(bodies))
        self._synonyms = (sha, groups)
        return groups

    def search(self, q: str, limit: int = 8, exclude: set[str] | None = None,
               content_only: bool = False, where: Callable[[str], bool] | None = None,
               prefix: str = "", synonyms: bool = False, exclude_prefix: str = "") -> list[dict]:
        """``prefix`` keeps the search inside one note or folder: only paths that start with it.
        ``exclude_prefix`` leaves out the paths that start with it, before the limit (a folder of many short
        sections would otherwise fill the rows a ``where`` filter looks at).

        The synonyms note itself comes back only to a search inside it.
        ``synonyms`` adds, after the hits (whose order it leaves as it is), at most SYNONYM_EXTRA sections that
        only a synonym of a word of ``q`` finds, each with ``via``: the synonym.
        """
        if not prefix.startswith(SYNONYMS_NOTE):  # the note lists words, it says nothing about them
            exclude = (exclude or set()) | {SYNONYMS_NOTE}
        hits = self._search(note_query(q, content_only), limit, exclude, where, prefix, exclude_prefix)
        if not synonyms:
            return hits
        terms = synonyms_for(q, self.synonym_groups(), content_only)
        if not terms:
            return hits
        # Each synonym takes its turn, in the order the note writes them: a word found in many notes must not
        # fill every place on its own.
        seen = {(h["path"], h["text"]) for h in hits}
        found = [[{**h, "via": t} for h in self._search(_term_query(t), SYNONYM_EXTRA + len(hits), exclude, where, prefix,
                                                         exclude_prefix)]
                 for t in terms]
        extra: list[dict] = []
        while len(extra) < SYNONYM_EXTRA and any(found):
            for queue in found:
                while queue and (queue[0]["path"], queue[0]["text"]) in seen:
                    queue.pop(0)
                if queue and len(extra) < SYNONYM_EXTRA:
                    h = queue.pop(0)
                    seen.add((h["path"], h["text"]))
                    extra.append(h)
        return hits + extra

    def _search(self, fts: str, limit: int, exclude: set[str] | None, where: Callable[[str], bool] | None,
                prefix: str, exclude_prefix: str = "") -> list[dict]:
        if not fts or limit <= 0:
            return []
        exclude = exclude or set()
        # Rank work logs below curated notes before counting visible hits. FTS5's best scores are negative.
        sql = ("SELECT path, heading, body, bm25(chunks, 0.0, 2.0, 0.0, 1.0) "
               "* CASE WHEN substr(path, 1, 4) = 'log/' THEN 0.5 ELSE 1.0 END AS score "
               "FROM chunks WHERE chunks MATCH ? AND substr(path, 1, ?) = ?")
        args: list = [f"folded : ({fts})", len(prefix), prefix]
        if exclude_prefix:
            sql += " AND substr(path, 1, ?) != ?"
            args += [len(exclude_prefix), exclude_prefix]
        # Walk one ordered result set. A single withdrawn note can occupy arbitrarily many rows.
        # Release the database lock before calling the caller's filter.
        with self._lock:
            cursor = self.db.execute(sql + " ORDER BY score, rowid", args)
        hits = []
        try:
            while True:
                with self._lock:
                    rows = cursor.fetchmany(64)
                if not rows:
                    return hits
                for path, heading, body, score in rows:
                    if path in exclude or (where and not where(path)):
                        continue
                    hits.append({"path": path, "heading": heading, "text": body, "score": round(-score, 3)})
                    if len(hits) == limit:
                        return hits
        finally:
            with self._lock:
                cursor.close()

    def coverage(self, q: str, texts: list[str]) -> list[tuple[int, float]]:
        """For each of ``texts``: how many different subject words of ``q`` it holds, and their share (0 to 1) of
        what all of them weigh. A word weighs more the fewer sections hold it; one that no section holds weighs most,
        so a message about something the notes never mention is covered by none of them."""
        stems = _subject_stems(q, content_only=True)
        with self._lock:
            total = self.db.execute("SELECT count(*) FROM chunks").fetchone()[0]
            held = {s: self.db.execute("SELECT count(*) FROM chunks WHERE chunks MATCH ?",
                                       (f'folded : ("{s}"*)',)).fetchone()[0] for s in stems}
        weight = {s: math.log(1 + total / max(n, 1)) for s, n in held.items()}
        whole = sum(weight.values())
        out = []
        for text in texts:
            words = set(_WORD.findall(fold(text)))
            found = [s for s in stems if any(w.startswith(s) for w in words)]
            out.append((len(found), sum(weight[s] for s in found) / whole if whole else 0.0))
        return out

    def size(self) -> int:
        """How many sections the index holds."""
        with self._lock:
            return self.db.execute("SELECT count(*) FROM chunks").fetchone()[0]

    def absent(self, q: str, limit: int = 8) -> list[str]:
        """Content words of ``q`` that no note contains in any form, as first typed, at most ``limit``.

        Forms are matched the way search matches them. Only the first ABSENT_WORDS different words are
        looked up: a pasted page must not turn into hundreds of queries.
        """
        out: list[str] = []
        seen: set[str] = set()
        for word in _WORD.findall(q):
            w = fold(word)
            if len(w) < 2 or w in STOP or w in FILLER or _note_stem(w) in seen:
                continue
            if len(seen) == ABSENT_WORDS or len(out) == limit:
                break
            seen.add(_note_stem(w))
            with self._lock:
                row = self.db.execute("SELECT 1 FROM chunks WHERE chunks MATCH ? LIMIT 1",
                                      (f'folded : ("{_note_stem(w)}"*)',)).fetchone()
            if row is None:
                out.append(word)
        return out
