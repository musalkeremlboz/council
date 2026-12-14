"""An app without hooks that named itself shows as working on the board while it uses the memory."""

import asyncio
import json
import re

from starlette.testclient import TestClient

from conftest import built
from council.board.store import Board

S = "0a1b2c3d"


def call(mcp, name, /, **args):
    """A tool's answer: a dict when it is JSON, the text otherwise (council_context answers text)."""
    text = asyncio.run(mcp.call_tool(name, args)).content[0].text
    try:
        return json.loads(text)
    except ValueError:
        return text


def live(store, session):
    board = Board(store.data)
    try:
        return board.live(session)
    finally:
        board.close()


def test_an_app_that_named_itself_shows_as_working_while_it_uses_the_memory(board_app):
    _, store, mcp = board_app
    store.write("projects/halka/project.md", "# Halka\n")
    call(mcp, "council_context", app="duet", session_id=S + "-rest-of-id")
    assert call(mcp, "council_board", action="start", project="halka", topic="Giriş ekranı",
                agent="Claude Duet", session_id=S)["ok"] is True
    call(mcp, "council_search", query="x", session_id=S)
    row = live(store, S)
    assert (row["host"], row["family"], row["kind"]) == ("duet", "claude", "search")
    call(mcp, "council_read", path="projects/halka/project.md", session_id=S)
    assert live(store, S)["kind"] == "read"
    call(mcp, "council_log", summary="Giriş ekranı bitti", refs=["projects/halka/project.md"], session_id=S)
    assert live(store, S)["kind"] == "write"


def test_a_session_that_named_no_app_sends_no_beat(board_app):
    _, store, mcp = board_app
    call(mcp, "council_context", app="duet", session_id=S)
    call(mcp, "council_search", query="x", session_id="ffffffff")
    call(mcp, "council_context", session_id="ffffffff")
    assert live(store, "ffffffff") is None


def test_a_hooked_session_is_left_to_its_hook(board_app):
    c, store, mcp = board_app
    assert c.post("/api/board/signal", json={"session": S, "host": "claude-code", "family": "claude",
                                              "kind": "test"}).json() == {}
    call(mcp, "council_search", query="x", session_id=S)
    assert (live(store, S)["host"], live(store, S)["kind"]) == ("claude-code", "test")


def test_the_app_is_read_back_from_the_board_after_a_restart(board_app, monkeypatch):
    _, store, mcp = board_app
    call(mcp, "council_context", app="claude", session_id=S)
    assert live(store, S)["kind"] == "think"
    app, _, again = built(store.data, monkeypatch)  # a fresh server: its Sessions knows nobody
    with TestClient(app, base_url="http://127.0.0.1:8765", headers={"Authorization": "Bearer t0k"}):
        call(again, "council_search", query="x", session_id=S)
    row = live(store, S)
    assert (row["kind"], row["host"]) == ("search", "claude-app")


def test_a_broken_board_never_fails_the_tool(board_app, monkeypatch):
    _, _, mcp = board_app
    call(mcp, "council_context", app="duet", session_id=S)

    def boom(*a, **k):
        raise RuntimeError("the board broke")

    monkeypatch.setattr(Board, "signal", boom)
    out = call(mcp, "council_search", query="x", session_id=S)
    assert "hits" in out and "not_found" in out


def test_an_apps_question_and_kind_stay_on_the_board(board_app):
    _, store, mcp = board_app
    store.write("projects/halka/project.md", "# Halka\n")
    call(mcp, "council_context", app="duet", session_id=S)
    call(mcp, "council_board", action="start", project="halka", topic="Giriş ekranı", kind="write",
         agent="Claude Duet", session_id=S)
    call(mcp, "council_board", action="ask", question="Logoyu hangi dosyadan alayım?", session_id=S)
    row = call(mcp, "council_board_read")["projects"][0]["live"][0]
    assert (row["state"], row["kind"]) == ("waiting", "write")
    assert row["question"] == "Logoyu hangi dosyadan alayım?"


def test_a_board_that_cannot_read_its_live_row_never_fails_the_tool(board_app, monkeypatch):
    _, _, mcp = board_app

    def boom(*a, **k):
        raise RuntimeError("the board broke")

    monkeypatch.setattr(Board, "live", boom)  # a session no app named: beat reads the live row
    out = call(mcp, "council_search", query="x", session_id=S)
    assert "hits" in out and "not_found" in out


def stamped_id(text: str) -> str:
    """The session id council_context hands out on its first line."""
    found = re.search(r"yours is (\S+): pass it", text.split("\n")[0])
    assert found, text.split("\n")[0]
    return found.group(1)


def test_an_app_that_names_itself_without_an_id_is_remembered_by_the_id_it_is_given(board_app):
    _, store, mcp = board_app
    text = call(mcp, "council_context", app="duet")
    given = stamped_id(text)
    assert live(store, given)["host"] == "duet"  # the row exists before the next call
    call(mcp, "council_search", query="x", session_id=given)
    row = live(store, given)
    assert (row["host"], row["family"], row["kind"]) == ("duet", "claude", "search")


def test_an_app_without_an_id_and_the_board_off_gets_the_note_and_no_error(tmp_path, monkeypatch):
    _, _, mcp = built(tmp_path / "data", monkeypatch)
    text = call(mcp, "council_context", app="duet")
    assert text.split("\n")[1].startswith("[App] You run in Claude Duet")
    out = call(mcp, "council_search", query="x", session_id=stamped_id(text))
    assert "hits" in out and "error" not in out


def test_no_app_and_no_id_registers_nothing(board_app):
    _, store, mcp = board_app
    given = stamped_id(call(mcp, "council_context"))
    call(mcp, "council_search", query="x", session_id=given)
    assert live(store, given) is None
