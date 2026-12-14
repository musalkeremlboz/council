"""The board's record: the one place that reads and writes the add-on's files.

Everything lives in ``<data>/board.sqlite3`` beside the vault, and proof images in
``<data>/board/proofs/``; the vault itself is never written. Every write is checked
in full before the file is touched, so a refused write changes nothing.
"""

from __future__ import annotations

import hashlib
import json
import re
import secrets
import sqlite3
import threading
import time
from collections.abc import Callable
from pathlib import Path

from . import (DB, DROP_AFTER, FAMILIES, HOSTS, KINDS, LAYOUTS, MAX_ANSWER, MAX_NAME, MAX_PROOF_BYTES, MAX_PROOFS,
               MAX_TEXT, MIMES, PAGE_PAPERS, PROOFS, TASK_STATES)
from .rules import UNSEEN, BoardError, clean, session_key, shown, sniff

VERSION = 1
MAX_STAGES = 12
MAX_TASKS = 40
MAX_LINK = 500
MAX_HELPER_ID = 200
_PROOF_ID = re.compile(r"[0-9a-f]{16}")
_BLANK = re.compile(rf"[\s{UNSEEN}]")
_OPEN = ("working", "waiting")
# "stopped" is what a signal says when an agent pauses, never what a job starts as.
_START_KINDS = tuple(kind for kind in KINDS if kind != "stopped")
_PAPER = ("id", "project", "session", "agent", "family", "host", "kind", "topic", "state", "question", "asked",
          "helpers", "started", "touched", "finished", "title", "sentence", "layout", "proofs", "try_link", "try_text")
_PAPER_LISTS = ("helpers", "proofs")
_LIVE = ("session", "family", "host", "kind", "touched")
# What a reader of an open paper sees change; a signal that moves only `touched` is a heartbeat.
_SEEN = ("kind", "state", "question", "family", "host", "helpers")

_SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value INTEGER NOT NULL);
INSERT OR IGNORE INTO meta (key, value) VALUES ('rev', 0);
CREATE TABLE IF NOT EXISTS projects (
    slug TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    summary TEXT NOT NULL,
    stages TEXT NOT NULL,
    current INTEGER,
    tasks TEXT NOT NULL,
    updated REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS proofs (id TEXT PRIMARY KEY, mime TEXT NOT NULL, created REAL NOT NULL, paper TEXT);
CREATE TABLE IF NOT EXISTS papers (
    id TEXT PRIMARY KEY,
    project TEXT NOT NULL,
    session TEXT NOT NULL,
    agent TEXT NOT NULL,
    family TEXT NOT NULL,
    host TEXT NOT NULL,
    kind TEXT NOT NULL,
    topic TEXT NOT NULL,
    state TEXT NOT NULL,
    question TEXT NOT NULL,
    asked REAL,
    helpers TEXT NOT NULL,
    started REAL NOT NULL,
    touched REAL NOT NULL,
    finished REAL,
    title TEXT NOT NULL,
    sentence TEXT NOT NULL,
    layout TEXT NOT NULL,
    proofs TEXT NOT NULL,
    try_link TEXT NOT NULL,
    try_text TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS papers_session ON papers (session, state);
CREATE INDEX IF NOT EXISTS papers_project ON papers (project, state);
CREATE TABLE IF NOT EXISTS live (
    session TEXT PRIMARY KEY,
    family TEXT NOT NULL,
    host TEXT NOT NULL,
    kind TEXT NOT NULL,
    touched REAL NOT NULL
);
-- Helpers a session started before it opened a paper; its next start puts the running ones on the paper.
CREATE TABLE IF NOT EXISTS early_helpers (
    session TEXT NOT NULL,
    id TEXT NOT NULL,
    family TEXT NOT NULL,
    started REAL NOT NULL,
    PRIMARY KEY (session, id)
);
-- The owner's answers to questions, written by another session and given once to the session that asked: a row
-- is deleted the moment it is given. Only that session ever reads them: no page shows this table.
CREATE TABLE IF NOT EXISTS answers (
    id INTEGER PRIMARY KEY,
    paper TEXT NOT NULL,
    session TEXT NOT NULL,
    question TEXT NOT NULL,
    answer TEXT NOT NULL,
    "by" TEXT NOT NULL,
    at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS answers_session ON answers (session);
"""


class Board:
    def __init__(self, data: Path, clock: Callable[[], float] = time.time):
        data = Path(data)
        self._proofs = data.joinpath(*PROOFS)
        self._proofs.mkdir(parents=True, exist_ok=True)
        self._clock = clock
        self._lock = threading.Lock()
        self._db = sqlite3.connect(data / DB, check_same_thread=False)
        try:
            self._db.execute("PRAGMA busy_timeout=5000")
            if self._db.execute("PRAGMA user_version").fetchone()[0] > VERSION:
                raise BoardError("this board was written by a newer version")
            with self._db:
                self._db.executescript(_SCHEMA)
                self._forget_given_answers()
                self._db.execute(f"PRAGMA user_version = {VERSION}")
        except BaseException:
            self._db.close()
            raise

    def close(self) -> None:
        self._db.close()

    def _forget_given_answers(self) -> None:
        """An answers table from before delivery deleted its rows marks the ones given with `delivered`; those
        go, and the column stays unused (its default fills it). Call only inside the opening transaction."""
        columns = {row[1] for row in self._db.execute("PRAGMA table_info(answers)")}
        if "delivered" in columns:
            self._db.execute("DELETE FROM answers WHERE delivered != 0")

    def rev(self) -> int:
        with self._lock:
            return self._db.execute("SELECT value FROM meta WHERE key = 'rev'").fetchone()[0]

    def _bump(self) -> None:
        """Raise the counter readers poll; call only inside a write transaction."""
        self._db.execute("UPDATE meta SET value = value + 1 WHERE key = 'rev'")

    # Project sheets

    def project(self, slug: str) -> dict | None:
        with self._lock:
            row = self._db.execute("SELECT * FROM projects WHERE slug = ?", (slug,)).fetchone()
        return _sheet(row) if row else None

    def projects(self) -> list[dict]:
        with self._lock:
            rows = self._db.execute("SELECT * FROM projects ORDER BY updated DESC, slug").fetchall()
        return [_sheet(row) for row in rows]

    def put_project(self, slug: str, *, name=None, summary=None, stages=None, current=None, tasks=None) -> dict:
        """Create the sheet or change only the fields given; returns the sheet."""
        _check_project(slug)
        with self._lock:
            row = self._db.execute("SELECT * FROM projects WHERE slug = ?", (slug,)).fetchone()
            old = _sheet(row) if row else _blank_sheet(slug)
            new = dict(old)
            if name is not None:
                new["name"] = clean(name, MAX_NAME, "name")
            if summary is not None:
                new["summary"] = clean(summary, MAX_TEXT, "summary") if summary != "" else ""
            if stages is not None:
                new["stages"] = _stages(stages)
            if tasks is not None:
                new["tasks"] = _tasks(tasks)
            if current is not None:
                new["current"] = current
            elif stages is not None and new["current"] is not None and new["current"] >= len(new["stages"]):
                # The stage it pointed at is gone and no new one was named.
                new["current"] = None
            _check_current(new["current"], new["stages"])
            if row and new == old:
                return old
            new["updated"] = self._clock()
            with self._db:
                self._write_sheet(new)
                self._bump()
            return new

    def _write_sheet(self, sheet: dict) -> None:
        self._db.execute(
            "INSERT OR REPLACE INTO projects (slug, name, summary, stages, current, tasks, updated) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (sheet["slug"], sheet["name"], sheet["summary"], _dump(sheet["stages"]), sheet["current"],
             _dump(sheet["tasks"]), sheet["updated"]),
        )

    def _sheet_row(self, slug: str) -> dict | None:
        row = self._db.execute("SELECT * FROM projects WHERE slug = ?", (slug,)).fetchone()
        return _sheet(row) if row else None

    # Papers

    def start(self, session: str, project: str, topic: str, *, kind="think", agent="", family="", host="") -> dict:
        """Open a paper for the session's new job; an older open paper of the session is dropped."""
        _check_project(project)
        key = session_key(session)
        if not key:
            raise BoardError("session is empty or not a session id")
        if kind not in _START_KINDS:
            raise BoardError(f"kind must be one of {', '.join(_START_KINDS)}")
        if family and family not in FAMILIES:
            raise BoardError(f"family must be one of {', '.join(FAMILIES)}")
        now = self._clock()
        paper = {
            "id": secrets.token_hex(8), "project": project, "session": key,
            "agent": clean(agent, MAX_NAME, "agent") if agent else "", "family": family,
            "host": _host(host), "kind": kind,
            "topic": clean(topic, MAX_TEXT, "topic"), "state": "working", "question": "", "asked": None, "helpers": [],
            "started": now, "touched": now, "finished": None, "title": "", "sentence": "", "layout": "",
            "proofs": [], "try_link": "", "try_text": "",
        }
        with self._lock, self._db:
            # What the session's hook already said fills what the agent left out.
            live = self._live_row(key) or {"family": "", "host": ""}
            paper["family"] = paper["family"] or live["family"] or "other"
            paper["host"] = paper["host"] or live["host"]
            self._db.execute("UPDATE papers SET state = 'dropped' WHERE session = ? AND state IN (?, ?)", (key, *_OPEN))
            # A helper started before the paper is part of this job: the agent handed work out first.
            early = self._db.execute("SELECT id, family, started FROM early_helpers WHERE session = ? ORDER BY started, id",
                                     (key,)).fetchall()
            paper["helpers"] = [{"id": i, "family": f, "started": t, "ended": None} for i, f, t in early]
            self._db.execute("DELETE FROM early_helpers WHERE session = ?", (key,))
            if self._sheet_row(project) is None:
                self._write_sheet({**_blank_sheet(project), "updated": now})
            self._write_paper(paper)
            self._bump()
        return paper

    def ask(self, session: str, question: str) -> dict:
        """Mark the session's open paper as waiting on its owner's answer."""
        question = clean(question, MAX_TEXT, "question")
        with self._lock:
            now = self._clock()
            paper = self._open(session, now)
            paper.update(state="waiting", question=question, asked=now, touched=now)
            with self._db:
                self._write_paper(paper)
                self._bump()
        return paper

    def finish(self, session: str, *, title: str, sentence: str, layout="side", proofs=(), try_link="", try_text="",
               done_tasks=()) -> dict:
        """Close the session's open paper with its proof and tick the sheet's tasks it names."""
        title = clean(title, MAX_TEXT, "title")
        sentence = clean(sentence, MAX_TEXT, "sentence")
        if layout not in LAYOUTS:
            raise BoardError(f"layout must be one of {', '.join(LAYOUTS)}")
        if not isinstance(try_link, str) or (try_link and (not try_link.startswith("https://") or try_link == "https://")):
            raise BoardError("try_link must be an https:// address")
        if _BLANK.search(try_link):
            raise BoardError("try_link must not contain spaces or control characters")
        if len(try_link) > MAX_LINK:
            raise BoardError(f"try_link is longer than {MAX_LINK} characters")
        try_text = clean(try_text, MAX_NAME, "try_text") if try_text else ""
        done_tasks = _names(done_tasks)
        with self._lock:
            now = self._clock()
            paper = self._open(session, now)
            kept = _proofs(proofs, self._known_proof)
            paper.update(state="done", asked=None, touched=now, finished=now, title=title, sentence=sentence,
                         layout=layout, proofs=kept, try_link=try_link, try_text=try_text)
            sheet = self._sheet_row(paper["project"]) or {**_blank_sheet(paper["project"]), "updated": now}
            tasks, unknown = _tick(sheet["tasks"], done_tasks)
            with self._db:
                self._write_paper(paper)
                images = [proof["image"] for proof in kept if proof["image"]]
                self._db.executemany("UPDATE proofs SET paper = ? WHERE id = ?", [(paper["id"], i) for i in images])
                if tasks != sheet["tasks"]:
                    self._write_sheet({**sheet, "tasks": tasks, "updated": now})
                self._bump()
        return {**paper, "unknown_tasks": unknown}

    def answer(self, paper_id: str, answer: str, by: str = "") -> dict:
        """Put the owner's answer to a waiting paper, carried by another session, where the asker gets it; the
        paper goes back to work, as it would when the asker went on. Returns the paper."""
        answer = clean(answer, MAX_ANSWER, "answer")
        by = clean(by, MAX_NAME, "agent") if by else ""
        with self._lock:
            now = self._clock()
            row = self._db.execute(f"SELECT {', '.join(_PAPER)} FROM papers WHERE id = ?",
                                   (paper_id if isinstance(paper_id, str) else "",)).fetchone()
            if row is None:
                raise BoardError("no such paper")
            paper = _paper(row)
            if paper["state"] != "waiting" or now - paper["touched"] > DROP_AFTER:
                raise BoardError("this paper is not waiting for an answer")
            with self._db:
                # Writing an answer is rare, so this is where answers nobody came for are forgotten.
                self._db.execute("DELETE FROM answers WHERE ? - at > ?", (now, DROP_AFTER))
                self._db.execute('INSERT INTO answers (paper, session, question, answer, "by", at) VALUES (?, ?, ?, ?, ?, ?)',
                                 (paper["id"], paper["session"], paper["question"], answer, by, now))
                paper.update(state="working", question="", asked=None, touched=now)
                self._write_paper(paper)
                self._bump()
        return paper

    def take_answers(self, session: object) -> list[dict]:
        """The answers waiting for the session, oldest first; each is given once. One nobody came for in
        DROP_AFTER is forgotten, as an open paper would be. Delivery is at most once: an answer is gone the moment
        it is put into a response. Called on every context request, so a session with none only reads."""
        key = session_key(session)
        if not key:
            return []
        with self._lock:
            rows = self._db.execute('SELECT id, question, answer, "by" FROM answers WHERE session = ? AND ? - at <= ?'
                                    " ORDER BY id", (key, self._clock(), DROP_AFTER)).fetchall()
            if rows:
                with self._db:
                    self._db.executemany("DELETE FROM answers WHERE id = ?", [(row[0],) for row in rows])
        return [{"question": q, "answer": a, "by": by} for _, q, a, by in rows]

    def open_paper(self, session: str) -> dict | None:
        with self._lock:
            return self._open_or_none(session_key(session), self._clock())

    def open_papers(self) -> list[dict]:
        """Papers still working or waiting, oldest first."""
        with self._lock:
            rows = self._db.execute(f"SELECT {', '.join(_PAPER)} FROM papers WHERE state IN (?, ?) ORDER BY started, id",
                                    _OPEN).fetchall()
        return [_paper(row) for row in rows]

    def papers(self, project: str, limit: int = PAGE_PAPERS) -> list[dict]:
        """A project's finished papers, newest first."""
        with self._lock:
            rows = self._db.execute(f"SELECT {', '.join(_PAPER)} FROM papers WHERE project = ? AND state = 'done'"
                                    " ORDER BY finished DESC, id LIMIT ?", (project, limit)).fetchall()
        return [_paper(row) for row in rows]

    def counts(self) -> dict[str, int]:
        """How many finished papers each project has."""
        with self._lock:
            rows = self._db.execute("SELECT project, COUNT(*) FROM papers WHERE state = 'done' GROUP BY project").fetchall()
        return dict(rows)

    def changed(self, project: str) -> float:
        """When anything on the project last changed: its sheet or any of its papers."""
        with self._lock:
            row = self._db.execute(
                "SELECT MAX(COALESCE((SELECT updated FROM projects WHERE slug = :p), 0),"
                " COALESCE((SELECT MAX(MAX(touched, COALESCE(finished, 0))) FROM papers WHERE project = :p), 0))",
                {"p": project},
            ).fetchone()
        return row[0]

    # Live signals

    def signal(self, session: object, *, host: object = "", family: object = "", kind: object = "",
               helper: object = None) -> None:
        """Note what the session is doing now; called by a hook on every tool call, so it never raises.

        Each field is checked alone and a bad one is dropped, so one odd value never costs the rest.
        """
        key = session_key(session)
        if not key:
            return
        host = _host(host)
        family = family if family in FAMILIES else ""
        kind = kind if kind in KINDS else ""
        helper = _helper(helper)
        try:
            with self._lock:
                self._signal(key, host, family, kind, helper)
        except sqlite3.Error:
            # A busy or closed database must not reach the hook; the next signal says it again.
            return

    def _signal(self, key: str, host: str, family: str, kind: str, helper: dict | None) -> None:
        now = self._clock()
        live = self._live_row(key) or {"session": key, "family": "", "host": "", "kind": ""}
        live = {**live, "family": family or live["family"], "host": host or live["host"], "kind": kind or live["kind"],
                "touched": now}
        with self._db:
            self._db.execute(f"INSERT OR REPLACE INTO live ({', '.join(_LIVE)}) VALUES (?, ?, ?, ?, ?)",
                             [live[k] for k in _LIVE])
            self._drop_stale(key, now)
            paper = self._open_or_none(key, now)
            if paper is None:
                if helper:
                    self._early_helper(key, helper, now)
                return
            new = _signalled(paper, host, family, kind, helper, now)
            self._write_paper(new)
            # A paper quiet long enough to show as stopped shows as working again: a reader sees that too.
            if any(new[k] != paper[k] for k in _SEEN) or shown(new, now) != shown(paper, now):
                self._bump()

    def _early_helper(self, key: str, helper: dict, now: float) -> None:
        """Keep a helper's start or end until the session opens a paper; call only inside a write transaction.

        A start whose end was lost is forgotten after DROP_AFTER, as an open paper would be."""
        if helper["state"] == "end":
            self._db.execute("DELETE FROM early_helpers WHERE session = ? AND id = ?", (key, helper["id"]))
            return
        self._db.execute("DELETE FROM early_helpers WHERE ? - started > ?", (now, DROP_AFTER))
        self._db.execute("INSERT OR IGNORE INTO early_helpers (session, id, family, started) VALUES (?, ?, ?, ?)",
                         (key, helper["id"], helper["family"], now))

    def live(self, session: object) -> dict | None:
        """What the session's hook said last, with or without a paper."""
        with self._lock:
            return self._live_row(session_key(session))

    def workers(self, project: str) -> dict[str, dict[str, int]]:
        """Who worked on the project: finished papers and helper turns per model family."""
        with self._lock:
            rows = self._db.execute("SELECT family, state, helpers FROM papers WHERE project = ?", (project,)).fetchall()
        tally = {name: {"papers": 0, "helps": 0} for name in FAMILIES}
        for family, state, helpers in rows:
            if state == "done":
                tally[family]["papers"] += 1
            for one in json.loads(helpers):
                tally[one["family"]]["helps"] += 1
        return {name: count for name, count in tally.items() if count["papers"] or count["helps"]}

    def _live_row(self, key: str) -> dict | None:
        row = self._db.execute(f"SELECT {', '.join(_LIVE)} FROM live WHERE session = ?", (key,)).fetchone()
        return dict(zip(_LIVE, row)) if row else None

    def _open_or_none(self, key: str, now: float) -> dict | None:
        """The session's open paper; one quiet for longer than DROP_AFTER is not open, whatever its stored state."""
        row = self._db.execute(f"SELECT {', '.join(_PAPER)} FROM papers WHERE session = ? AND state IN (?, ?)"
                               " AND ? - touched <= ? ORDER BY started DESC LIMIT 1",
                               (key, *_OPEN, now, DROP_AFTER)).fetchone()
        return _paper(row) if row else None

    def _drop_stale(self, key: str, now: float) -> None:
        """Store the drop that time already shows, so a resumed session cannot bring a week-old job back.
        Call only inside a write transaction."""
        dropped = self._db.execute("UPDATE papers SET state = 'dropped' WHERE session = ? AND state IN (?, ?)"
                                   " AND ? - touched > ?", (key, *_OPEN, now, DROP_AFTER)).rowcount
        if dropped:
            self._bump()

    def _open(self, session: str, now: float) -> dict:
        key = session_key(session)
        with self._db:
            self._drop_stale(key, now)
        paper = self._open_or_none(key, now)
        if paper is None:
            raise BoardError("no open paper: call start first")
        return paper

    def _write_paper(self, paper: dict) -> None:
        values = [_dump(paper[k]) if k in _PAPER_LISTS else paper[k] for k in _PAPER]
        self._db.execute(f"INSERT OR REPLACE INTO papers ({', '.join(_PAPER)}) VALUES ({', '.join('?' * len(_PAPER))})",
                         values)

    def _known_proof(self, proof_id: object) -> bool:
        """Like proof(), without the lock the caller holds and without reading the bytes."""
        if not isinstance(proof_id, str) or not _PROOF_ID.fullmatch(proof_id):
            return False
        row = self._db.execute("SELECT 1 FROM proofs WHERE id = ?", (proof_id,)).fetchone()
        return bool(row) and (self._proofs / proof_id).is_file()

    # Proof images

    def add_proof(self, data: bytes, mime: str) -> str:
        """Keep an image an agent shows as proof; the bytes must be the type declared."""
        if not data:
            raise BoardError("proof is empty")
        if len(data) > MAX_PROOF_BYTES:
            raise BoardError(f"proof is larger than {MAX_PROOF_BYTES} bytes")
        if mime not in MIMES:
            raise BoardError("proof must be PNG, JPEG or WebP")
        if sniff(data) != mime:
            raise BoardError(f"proof bytes are not {mime}")
        proof_id = secrets.token_hex(8)
        path = self._proofs / proof_id
        with self._lock:
            try:
                path.write_bytes(data)
                with self._db:
                    self._db.execute("INSERT INTO proofs (id, mime, created) VALUES (?, ?, ?)", (proof_id, mime, self._clock()))
            except BaseException:
                path.unlink(missing_ok=True)
                raise
        return proof_id

    def proof(self, proof_id: str) -> tuple[bytes, str] | None:
        """The image and its type; the id is checked so it can never name a path."""
        if not isinstance(proof_id, str) or not _PROOF_ID.fullmatch(proof_id):
            return None
        with self._lock:
            row = self._db.execute("SELECT mime FROM proofs WHERE id = ?", (proof_id,)).fetchone()
        if not row:
            return None
        try:
            return (self._proofs / proof_id).read_bytes(), row[0]
        except FileNotFoundError:
            return None


def summary(data: Path) -> dict[str, int] | None:
    """What `council board status` shows. Read only, so it is safe beside the running server: the file is
    opened with `mode=ro` and nothing is created. None when there is no board yet; BoardError with the reason
    when the file is there but cannot be read."""
    path = Path(data) / DB
    if not path.is_file():
        return None
    try:
        db = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
    except sqlite3.Error as e:
        raise BoardError(str(e) or type(e).__name__) from None
    try:
        db.execute("PRAGMA busy_timeout=5000")
        marks = ",".join("?" * len(_OPEN))
        return {
            "projects": db.execute("SELECT COUNT(*) FROM projects").fetchone()[0],
            "open": db.execute(f"SELECT COUNT(*) FROM papers WHERE state IN ({marks})", _OPEN).fetchone()[0],
            "proofs": db.execute("SELECT COUNT(*) FROM proofs").fetchone()[0],
        }
    except sqlite3.Error as e:
        raise BoardError(str(e) or type(e).__name__) from None
    finally:
        db.close()


def _dump(value: list) -> str:
    return json.dumps(value, ensure_ascii=False)


def _host(host: object) -> str:
    """The program a signal or a start names, or "" when it is none of the known ones."""
    return host if host in HOSTS else ""


def _helper(helper: object) -> dict | None:
    """A helper start or end a signal carries, or None when it is malformed."""
    if not isinstance(helper, dict) or helper.get("state") not in ("start", "end"):
        return None
    helper_id = helper.get("id")
    if not isinstance(helper_id, str) or not helper_id or len(helper_id) > MAX_HELPER_ID:
        return None
    family = helper.get("family")
    # Only a digest is kept: start and end still match, and whatever the id says never reaches the record.
    digest = hashlib.sha256(helper_id.encode("utf-8")).hexdigest()[:16]
    return {"id": digest, "family": family if family in FAMILIES else "other", "state": helper["state"]}


def _signalled(paper: dict, host: str, family: str, kind: str, helper: dict | None, now: float) -> dict:
    """The open paper after a signal; the fields were checked by the caller."""
    new = {**paper, "touched": now, "helpers": [dict(one) for one in paper["helpers"]]}
    if kind:
        new["kind"] = kind
        if new["state"] == "waiting" and kind != "stopped":
            new.update(state="working", question="", asked=None)
    # The first signal that names them fills what start did not know.
    if family and new["family"] == "other":
        new["family"] = family
    if host and not new["host"]:
        new["host"] = host
    if helper:
        known = next((one for one in new["helpers"] if one["id"] == helper["id"]), None)
        if helper["state"] == "start" and known is None:
            new["helpers"].append({"id": helper["id"], "family": helper["family"], "started": now, "ended": None})
        elif helper["state"] == "end" and known is not None and known["ended"] is None:
            known["ended"] = now
    return new


def _names(names: object) -> list[str]:
    """Task names as a list, read once so a generator is not spent before it is used."""
    if names is None:
        return []
    if isinstance(names, str):
        raise BoardError("done_tasks must be a list of task names")
    try:
        names = list(names)
    except TypeError:
        raise BoardError("done_tasks must be a list of task names") from None
    if not all(isinstance(name, str) for name in names):
        raise BoardError("done_tasks must be a list of task names")
    return names


def _check_project(slug: object) -> None:
    """Which names exist is the API layer's question; the store only refuses a name that is no name at all."""
    if not isinstance(slug, str) or not slug.strip():
        raise BoardError("project is empty")


def _blank_sheet(slug: str) -> dict:
    return {"slug": slug, "name": slug, "summary": "", "stages": [], "current": None, "tasks": []}


def _paper(row: tuple) -> dict:
    paper = dict(zip(_PAPER, row))
    for key in _PAPER_LISTS:
        paper[key] = json.loads(paper[key])
    return paper


def _proofs(proofs: object, known: Callable[[object], bool]) -> list[dict]:
    if not isinstance(proofs, (list, tuple)):
        raise BoardError("proofs must be a list")
    if len(proofs) > MAX_PROOFS:
        raise BoardError(f"more than {MAX_PROOFS} proofs")
    kept = []
    for proof in proofs:
        if not isinstance(proof, dict):
            raise BoardError("a proof must be an object with an image or a text")
        image = proof.get("image") or None
        if image is not None and not known(image):
            raise BoardError("proof image is unknown: send it with council board proof first")
        text = clean(proof["text"], MAX_TEXT, "proof text") if proof.get("text") else ""
        if image is None and not text:
            raise BoardError("a proof needs an image or a text")
        caption = clean(proof["caption"], MAX_TEXT, "caption") if proof.get("caption") else ""
        chosen = proof.get("chosen", False)
        if not isinstance(chosen, bool):
            raise BoardError("chosen must be true or false")
        kept.append({"image": image, "text": text, "caption": caption, "mark": _mark(proof.get("mark")), "chosen": chosen})
    return kept


def _mark(mark: object) -> dict | None:
    """The marked region in percent of the image, or None."""
    if mark is None:
        return None
    if not isinstance(mark, dict) or set(mark) != {"x", "y", "w", "h"}:
        raise BoardError("mark must have x, y, w and h")
    for value in mark.values():
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 100:
            raise BoardError("mark values must be numbers between 0 and 100")
    return {key: mark[key] for key in ("x", "y", "w", "h")}


def _fold(name: str) -> str:
    # casefold() knows no Turkish: "İ" becomes "i" plus a combining dot and "I" becomes "i", never "ı".
    # Dropping the dot and folding "ı" to "i" lets "İMZASI" match "imzası".
    return " ".join(name.split()).casefold().replace("̇", "").replace("ı", "i")


def _tick(tasks: list[dict], names) -> tuple[list[dict], list[str]]:
    """The tasks with every named one set to done, and the names that matched none."""
    folded = {_fold(name): name.strip() for name in names}
    found = {_fold(task["text"]) for task in tasks} & folded.keys()
    ticked = [{**task, "state": "done"} if _fold(task["text"]) in found else task for task in tasks]
    return ticked, [name for key, name in folded.items() if key not in found]


def _sheet(row: tuple) -> dict:
    slug, name, summary, stages, current, tasks, updated = row
    return {"slug": slug, "name": name, "summary": summary, "stages": json.loads(stages),
            "current": current, "tasks": json.loads(tasks), "updated": updated}


def _stages(stages: object) -> list[str]:
    if not isinstance(stages, list):
        raise BoardError("stages must be a list")
    if len(stages) > MAX_STAGES:
        raise BoardError(f"more than {MAX_STAGES} stages")
    return [clean(stage, MAX_NAME, "stage") for stage in stages]


def _tasks(tasks: object) -> list[dict]:
    if not isinstance(tasks, list):
        raise BoardError("tasks must be a list")
    if len(tasks) > MAX_TASKS:
        raise BoardError(f"more than {MAX_TASKS} tasks")
    kept = []
    for task in tasks:
        if not isinstance(task, dict):
            raise BoardError("a task must be an object with text and state")
        state = task.get("state", "todo")
        if state not in TASK_STATES:
            raise BoardError(f"task state must be one of {', '.join(TASK_STATES)}")
        kept.append({"text": clean(task.get("text"), MAX_NAME, "task"), "state": state})
    return kept


def _check_current(current: object, stages: list[str]) -> None:
    """A current stage that is given must point into the stages."""
    if current is None:
        return
    if isinstance(current, bool) or not isinstance(current, int) or not 0 <= current < len(stages):
        raise BoardError("current is not the index of a stage")
