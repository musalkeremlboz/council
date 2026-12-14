"""The owner's answer to a board question, written by another session and given once to the session that asked."""

import json
import sqlite3

import pytest

from council import hook
from council.board import DB, DROP_AFTER
from council.board.store import Board
from council.board.rules import BoardError
from test_apps_board import call

ASKER, DESK = "0a1b2c3d", "9f8e7d6c"
TOLD = "answer to your question:"  # in both sentences, with and without the session that carried it
LINE = "[Board] Claude Duet brought the owner's answer to your question: Which logo file? → The round one."


def ask(mcp, store, question):
    """ASKER opens a paper (once) and asks; answers the id of the waiting paper, read from the board as a desk would."""
    if not store.list("projects/halka/"):
        store.write("projects/halka/project.md", "# Halka\n")
    if not any(entry["paper"] for project in call(mcp, "council_board_read")["projects"] for entry in project["live"]):
        assert call(mcp, "council_board", action="start", project="halka", topic="Logo", session_id=ASKER)["ok"] is True
    assert call(mcp, "council_board", action="ask", question=question, session_id=ASKER)["ok"] is True
    entry = call(mcp, "council_board_read")["projects"][0]["live"][0]
    assert entry["state"] == "waiting"
    return entry["paper"]


def answer(mcp, paper, text, agent="Claude Duet"):
    return call(mcp, "council_board", action="answer", paper=paper, answer=text, agent=agent, session_id=DESK)


def context(c, session, **body):
    return c.post("/api/context", json={"session_id": session, **body}).json()["context"]


def take(store, session):
    board = Board(store.data)
    try:
        return board.take_answers(session)
    finally:
        board.close()


def test_another_session_answers_and_the_asker_is_told_once(board_app):
    c, store, mcp = board_app
    paper = ask(mcp, store, "Which logo file?")
    assert answer(mcp, paper, "The round one.") == {"ok": True, "paper": paper}
    table = call(mcp, "council_board_read")
    assert table["projects"][0]["live"][0]["state"] != "waiting"
    assert "The round one." not in json.dumps(table, ensure_ascii=False)  # the page never shows the answer
    assert context(c, ASKER + "-rest", mode="prompt", query="next") == LINE  # nothing else was relevant
    assert TOLD not in context(c, ASKER + "-rest", mode="prompt", query="next")
    assert TOLD not in context(c, DESK, mode="prompt", query="next")


def test_council_context_delivers_too_and_start_mode_as_well(board_app):
    c, store, mcp = board_app
    answer(mcp, ask(mcp, store, "Which logo file?"), "The round one.")
    text = call(mcp, "council_context", app="duet", session_id=ASKER)
    lines = text.split("\n")
    assert lines[0].startswith("COUNCIL now=") and lines[1] == LINE and lines[2].startswith("[App]")
    assert TOLD not in call(mcp, "council_context", session_id=ASKER)
    answer(mcp, ask(mcp, store, "Which colour?"), "Green.", agent="")
    start = context(c, ASKER)
    assert start.startswith("[Board] The owner's answer to your question: Which colour? → Green.\n")
    assert TOLD not in context(c, ASKER)


def test_two_answers_arrive_in_order_each_once(board_app):
    c, store, mcp = board_app
    answer(mcp, ask(mcp, store, "First?"), "one")
    answer(mcp, ask(mcp, store, "Second?"), "two")
    text = context(c, ASKER, mode="prompt", query="next")
    told = [line for line in text.split("\n") if TOLD in line]
    assert told == ["[Board] Claude Duet brought the owner's answer to your question: First? → one",
                    "[Board] Claude Duet brought the owner's answer to your question: Second? → two"]
    assert TOLD not in context(c, ASKER, mode="prompt", query="next")


def test_what_cannot_be_answered(board_app):
    _, store, mcp = board_app
    store.write("projects/halka/project.md", "# Halka\n")
    assert "no such paper" in answer(mcp, "0123456789abcdef", "yes")["error"]
    call(mcp, "council_board", action="start", project="halka", topic="Logo", session_id=ASKER)
    working = call(mcp, "council_board_read")["projects"][0]["live"][0]["paper"]
    assert "not waiting" in answer(mcp, working, "yes")["error"]
    waiting = ask(mcp, store, "Which logo file?")
    assert "answer is empty" in answer(mcp, waiting, "")["error"]
    assert "longer than 1000" in answer(mcp, waiting, "x" * 1001)["error"]
    call(mcp, "council_board", action="finish", title="Logo", sentence="Done.", session_id=ASKER)
    assert "not waiting" in answer(mcp, waiting, "yes")["error"]
    assert "session_id" in call(mcp, "council_board", action="answer", paper=waiting, answer="yes")["error"]
    assert take(store, ASKER) == []


def test_a_dropped_paper_cannot_be_answered(tmp_path):
    clock = {"t": 1000.0}
    b = Board(tmp_path / "data", clock=lambda: clock["t"])
    b.start(ASKER, "halka", "Logo")
    paper = b.ask(ASKER, "Which logo file?")["id"]
    b.start(ASKER, "halka", "Another job")  # the waiting paper is dropped
    with pytest.raises(BoardError, match="not waiting"):
        b.answer(paper, "The round one.")
    b.close()


def test_old_undelivered_answers_are_dropped(tmp_path):
    clock = {"t": 1000.0}
    b = Board(tmp_path / "data", clock=lambda: clock["t"])
    b.start(ASKER, "halka", "Logo")
    paper = b.answer(b.ask(ASKER, "Which logo file?")["id"], "The round one.", by="Claude Duet")
    assert (paper["state"], paper["question"], paper["asked"]) == ("working", "", None)
    clock["t"] = 1000.0 + DROP_AFTER + 1
    assert b.take_answers(ASKER) == []
    b.close()


def test_the_store_gives_each_answer_once(tmp_path):
    b = Board(tmp_path / "data", clock=lambda: 1000.0)
    b.start(ASKER, "halka", "Logo")
    b.answer(b.ask(ASKER, "Which logo file?")["id"], "The round one.")
    assert b.take_answers(ASKER + "-rest") == [{"question": "Which logo file?", "answer": "The round one.", "by": ""}]
    assert b.take_answers(ASKER) == []
    b.close()


@pytest.mark.parametrize("name, prompt", [("SessionStart", ""), ("UserPromptSubmit", "next")])
def test_the_hook_passes_the_line_on(monkeypatch, name, prompt):
    monkeypatch.setattr(hook, "load_config", lambda: {"url": "https://m.example", "token": "t"})
    monkeypatch.setattr(hook, "fetch", lambda cfg, payload, timeout=8.0: LINE + "\nCOUNCIL is the user's memory.")
    assert LINE in hook.context_for(name, ASKER, prompt)


def test_a_broken_board_never_fails_the_context(board_app, monkeypatch):
    c, store, mcp = board_app
    answer(mcp, ask(mcp, store, "Which logo file?"), "The round one.")

    def boom(*a, **k):
        raise RuntimeError("the board broke")

    monkeypatch.setattr(Board, "take_answers", boom)
    assert call(mcp, "council_context", session_id=ASKER).startswith("COUNCIL now=")
    assert TOLD not in context(c, ASKER, mode="prompt", query="next")


def test_a_paper_quiet_past_drop_after_cannot_be_answered(tmp_path):
    clock = {"t": 1000.0}
    b = Board(tmp_path / "data", clock=lambda: clock["t"])
    b.start(ASKER, "halka", "Logo")
    paper = b.ask(ASKER, "Which logo file?")["id"]
    clock["t"] = 1000.0 + DROP_AFTER + 1
    with pytest.raises(BoardError, match="this paper is not waiting for an answer"):
        b.answer(paper, "The round one.")
    assert rows(tmp_path / "data") == 0
    b.close()


def rows(data) -> int:
    db = sqlite3.connect(data / DB)
    try:
        return db.execute("SELECT COUNT(*) FROM answers").fetchone()[0]
    finally:
        db.close()


def test_a_session_with_no_answers_causes_no_write(tmp_path):
    b = Board(tmp_path / "data", clock=lambda: 1000.0)
    b._db.execute("PRAGMA busy_timeout=0")
    other = sqlite3.connect(tmp_path / "data" / DB, isolation_level=None)
    other.execute("BEGIN IMMEDIATE")  # another writer holds the write lock: a read still goes through
    try:
        assert b.take_answers(ASKER) == []
    finally:
        other.execute("ROLLBACK")
        other.close()
        b.close()


def test_a_delivered_answer_leaves_no_row_behind(tmp_path):
    b = Board(tmp_path / "data", clock=lambda: 1000.0)
    b.start(ASKER, "halka", "Logo")
    b.answer(b.ask(ASKER, "Which logo file?")["id"], "The round one.")
    assert rows(tmp_path / "data") == 1
    assert len(b.take_answers(ASKER)) == 1
    assert rows(tmp_path / "data") == 0
    b.close()


def test_old_answers_are_pruned_when_another_is_written(tmp_path):
    clock = {"t": 1000.0}
    b = Board(tmp_path / "data", clock=lambda: clock["t"])
    b.start(ASKER, "halka", "Logo")
    b.answer(b.ask(ASKER, "Which logo file?")["id"], "The round one.")
    clock["t"] = 1000.0 + DROP_AFTER + 1
    b.start(DESK, "halka", "Colour")
    b.answer(b.ask(DESK, "Which colour?")["id"], "Green.")
    assert rows(tmp_path / "data") == 1
    b.close()


def test_a_board_with_this_branchs_first_answers_table_still_opens(tmp_path):
    """A board written before delivery deleted rows: its `delivered` column stays, rows already given go."""
    data = tmp_path / "data"
    Board(data).close()
    db = sqlite3.connect(data / DB)
    with db:
        db.execute("DROP TABLE answers")
        db.execute('CREATE TABLE answers (id INTEGER PRIMARY KEY, paper TEXT NOT NULL, session TEXT NOT NULL, '
                   'question TEXT NOT NULL, answer TEXT NOT NULL, "by" TEXT NOT NULL, at REAL NOT NULL, '
                   'delivered INTEGER NOT NULL DEFAULT 0)')
        db.execute("CREATE INDEX answers_session ON answers (session, delivered)")
        db.execute('INSERT INTO answers (paper, session, question, answer, "by", at, delivered) '
                   "VALUES ('p', ?, 'Old?', 'given', '', 1000, 1)", (ASKER,))
    db.close()
    b = Board(data, clock=lambda: 1000.0)
    b.start(ASKER, "halka", "Logo")
    b.answer(b.ask(ASKER, "Which logo file?")["id"], "The round one.")
    assert b.take_answers(ASKER) == [{"question": "Which logo file?", "answer": "The round one.", "by": ""}]
    assert rows(data) == 0
    b.close()


def test_a_board_without_an_answers_table_opens_and_makes_one(tmp_path):
    data = tmp_path / "data"
    Board(data).close()
    db = sqlite3.connect(data / DB)
    with db:
        db.execute("DROP TABLE answers")
    db.close()
    b = Board(data, clock=lambda: 1000.0)
    b.start(ASKER, "halka", "Logo")
    b.answer(b.ask(ASKER, "Which logo file?")["id"], "The round one.")
    assert len(b.take_answers(ASKER)) == 1
    b.close()
