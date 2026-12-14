import asyncio
import json

import pytest

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 64
S = "0a1b2c3d"


def call(mcp, name, /, **args):
    """A tool's answer as a dict, read the way tests/test_check.py reads council_search."""
    return json.loads(asyncio.run(mcp.call_tool(name, args)).content[0].text)


def test_start_needs_a_project_that_memory_knows(board_app):
    c, store, mcp = board_app
    store.write("projects/halka/project.md", "# Halka\n")
    out = call(mcp, "council_board", action="start", project="Halka-app", topic="konu", session_id=S)
    assert "no project named 'Halka-app'" in out["error"] and "halka" in out["error"]
    assert call(mcp, "council_board", action="start", project="halka", topic="konu", kind="write", session_id=S)["ok"] is True


def test_the_whole_life_of_a_paper_through_the_tools(board_app):
    c, store, mcp = board_app
    store.write("projects/halka/project.md", "# Halka\n")
    call(mcp, "council_board", action="project", project="halka", name="Halka", stages=["Fikir", "Tasarım", "Yapım"], current=2,
         tasks=[{"text": "Giriş ekranı imzası", "state": "doing"}])
    call(mcp, "council_board", action="start", project="halka", topic="Giriş ekranına imza koyuyor", kind="write", session_id=S)
    assert c.post("/api/board/signal", json={"session": S, "host": "claude-code", "family": "claude", "kind": "test"}).json() == {}
    table = call(mcp, "council_board_read")
    assert table["projects"][0]["live"][0]["kind"] == "test" and table["projects"][0]["live"][0]["family"] == "claude"
    call(mcp, "council_board", action="ask", question="Logoyu hangi dosyadan alayım?", session_id=S)
    assert call(mcp, "council_board_read")["projects"][0]["live"][0]["state"] == "waiting"
    pid = c.post("/api/board/proof", content=PNG, headers={"Content-Type": "image/png"}).json()["id"]
    done = call(mcp, "council_board", action="finish", title="İmza kondu", sentence="Herkes görüyor.",
                proofs=[{"image": pid, "caption": "sade giriş"}], done_tasks=["Giriş ekranı imzası"], session_id=S)
    assert done["ok"] is True and done["unknown_tasks"] == []
    page = call(mcp, "council_board_read", project="halka")
    assert page["papers"][0]["proofs"][0]["image"] == pid and page["project"]["tasks"][0]["state"] == "done"
    assert call(mcp, "council_board_read", since=call(mcp, "council_board_read")["mark"])["changed"] is False


def test_the_proof_tool_returns_the_picture(board_app):
    c, store, mcp = board_app
    pid = c.post("/api/board/proof", content=PNG, headers={"Content-Type": "image/png"}).json()["id"]
    import base64
    image = asyncio.run(mcp.call_tool("council_board_proof", {"id": pid})).content[0]
    assert image.type == "image" and image.mime_type == "image/png" and base64.b64decode(image.data) == PNG


def test_the_read_tools_say_they_only_read(board_app):
    _, _, mcp = board_app
    tools = {t.name: t for t in asyncio.run(mcp.list_tools())}
    assert tools["council_board_read"].annotations.read_only_hint is True
    assert tools["council_board_proof"].annotations.read_only_hint is True
    assert tools["council_board"].annotations is None or not tools["council_board"].annotations.read_only_hint


def test_tools_without_a_session_or_with_a_wrong_action(board_app):
    _, store, mcp = board_app
    store.write("projects/halka/project.md", "# Halka\n")
    assert call(mcp, "council_board", action="start", project="halka", topic="konu")["error"] == "pass your session_id"
    assert "start, ask, finish, answer or project" in call(mcp, "council_board", action="delete", session_id=S)["error"]


def test_the_routes_need_the_token(board_app):
    c, _, _ = board_app
    bare = {"Authorization": ""}
    assert c.post("/api/board/signal", json={"session": S}, headers=bare).status_code == 401
    assert c.post("/api/board/proof", content=PNG, headers={"Content-Type": "image/png", **bare}).status_code == 401


def test_a_signal_with_free_text_or_a_broken_body_changes_nothing(board_app):
    c, store, mcp = board_app
    store.write("projects/halka/project.md", "# Halka\n")
    call(mcp, "council_board", action="start", project="halka", topic="konu", kind="write", session_id=S)
    assert c.post("/api/board/signal", content=b"not json", headers={"Content-Type": "application/json"}).json() == {}
    assert c.post("/api/board/signal", json=["a", "list"]).json() == {}
    assert c.post("/api/board/signal", json={"session": S, "kind": "rm -rf /tmp/secret"}).json() == {}
    assert call(mcp, "council_board_read")["projects"][0]["live"][0]["kind"] == "write"


def test_a_body_that_is_not_the_picture_it_claims(board_app, tmp_path):
    c, _, _ = board_app
    post = lambda body, kind: c.post("/api/board/proof", content=body, headers={"Content-Type": kind}).status_code
    assert post(b"I am text", "image/png") == 415
    assert post(b"", "image/png") == 415
    assert post(PNG, "text/plain") == 415
    assert post(PNG + b"0" * 300_000, "image/png") == 413
    assert list((tmp_path / "data" / "board" / "proofs").iterdir()) == []


def test_a_body_without_a_length_that_grows_too_long_is_refused(board_app, tmp_path):
    c, _, _ = board_app

    def chunks():  # a generator makes the body chunked: no Content-Length to check first
        yield PNG
        for _ in range(4):
            yield b"0" * 100_000

    r = c.post("/api/board/proof", content=chunks(), headers={"Content-Type": "image/png"})
    assert r.status_code == 413
    assert list((tmp_path / "data" / "board" / "proofs").iterdir()) == []


def stored_rows(data):
    import sqlite3
    db = sqlite3.connect(data / "board.sqlite3")
    try:
        return repr(db.execute("SELECT * FROM live").fetchall() + db.execute("SELECT * FROM papers").fetchall())
    finally:
        db.close()


def test_a_signal_through_the_route_stores_no_free_text(board_app, tmp_path):
    c, store, mcp = board_app
    store.write("projects/halka/project.md", "# Halka\n")
    call(mcp, "council_board", action="start", project="halka", topic="konu", kind="write", session_id=S)
    free = ("src/secret_payroll.py", "rm -rf customer-db", "cat ~/.ssh/id_rsa")
    for word in free:
        c.post("/api/board/signal", json={"session": S, "host": word, "family": word, "kind": word, "note": word,
                                          "helper": {"id": word, "family": word, "state": "start"}})
        c.post("/api/board/signal", json={"session": S, "helper": {"id": "h1", "state": word}})
        c.post("/api/board/signal", json={"session": word, "kind": "read"})
    rows = stored_rows(tmp_path / "data")
    assert all(word not in rows and word[:8] not in rows for word in free)


def test_a_signal_body_over_four_kilobytes_is_ignored(board_app):
    c, store, mcp = board_app
    store.write("projects/halka/project.md", "# Halka\n")
    call(mcp, "council_board", action="start", project="halka", topic="konu", kind="write", session_id=S)
    body = json.dumps({"session": S, "kind": "test", "pad": "x" * 5000}).encode()
    assert c.post("/api/board/signal", content=body, headers={"Content-Type": "application/json"}).json() == {}
    assert call(mcp, "council_board_read")["projects"][0]["live"][0]["kind"] == "write"


@pytest.mark.parametrize("agent,family", [("Claude", "claude"), ("Atlas", "other")])
def test_the_agent_name_alone_gives_the_family(board_app, agent, family):
    _, store, mcp = board_app
    store.write("projects/halka/project.md", "# Halka\n")
    call(mcp, "council_board", action="start", project="halka", topic="konu", agent=agent, session_id=S)
    assert call(mcp, "council_board_read")["projects"][0]["live"][0]["family"] == family


@pytest.mark.parametrize("method,args", [
    ("start", {"action": "start", "project": "halka", "topic": "konu"}),
    ("ask", {"action": "ask", "question": "soru"}),
    ("finish", {"action": "finish", "title": "t", "sentence": "s"}),
    ("put_project", {"action": "project", "project": "halka", "name": "Halka"}),
])
def test_a_database_failure_is_an_error_answer(board_app, monkeypatch, method, args):
    import sqlite3
    from council.board.store import Board
    _, store, mcp = board_app
    store.write("projects/halka/project.md", "# Halka\n")

    def fail(*a, **k):
        raise sqlite3.OperationalError("disk I/O error")
    monkeypatch.setattr(Board, method, fail)
    assert call(mcp, "council_board", session_id=S, **args) == {"error": "the board is unavailable: disk I/O error"}
