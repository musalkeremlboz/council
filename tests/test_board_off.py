import asyncio
import json
import sys

from starlette.testclient import TestClient

from conftest import built

TODAY = {"council_context", "council_search", "council_read", "council_list", "council_write", "council_edit",
         "council_session", "council_log", "council_skill", "council_rule", "council_skill_feedback", "council_unlearn"}
BEARER = {"Authorization": "Bearer t0k"}


def test_off_by_default_nothing_of_the_board_exists(tmp_path, monkeypatch):
    app, store, mcp = built(tmp_path / "data", monkeypatch)
    with TestClient(app, base_url="http://127.0.0.1:8765", headers=BEARER) as c:
        assert c.post("/api/board/signal", json={}).status_code == 404
        assert c.post("/api/board/proof", content=b"x").status_code == 404
    assert {t.name for t in asyncio.run(mcp.list_tools())} == TODAY
    assert not (store.data / "board.sqlite3").exists() and not (store.data / "board").exists()


def test_a_flag_that_is_not_exactly_on_counts_as_off(tmp_path, monkeypatch):
    data = tmp_path / "data"; data.mkdir()
    (data / "board.json").write_text('{"on": "yes"', encoding="utf-8")  # broken JSON
    _, _, mcp = built(data, monkeypatch)
    assert {t.name for t in asyncio.run(mcp.list_tools())} == TODAY


def test_a_broken_board_leaves_the_memory_working(tmp_path, monkeypatch):
    from council.board import api
    data = tmp_path / "data"; data.mkdir()
    api.set_enabled(data, True)
    (data / "board.sqlite3").write_bytes(b"this is not a database" * 50)
    app, store, mcp = built(data, monkeypatch)
    with TestClient(app, base_url="http://127.0.0.1:8765", headers=BEARER) as c:
        assert c.get("/health").json()["ok"] is True
        assert c.post("/api/context", json={"mode": "start"}).status_code == 200
        assert c.post("/api/board/signal", json={"session": "0a1b2c3d", "kind": "read"}).status_code == 503
    out = json.loads(asyncio.run(mcp.call_tool("council_board", {"action": "start", "project": "x", "topic": "t",
                                                                 "session_id": "0a1b2c3d"})).content[0].text)
    assert out["error"].startswith("the board is unavailable")
    assert asyncio.run(mcp.call_tool("council_list", {})) is not None


def test_a_board_that_fails_without_a_message_still_names_the_error(tmp_path, monkeypatch):
    from council.board import api, store
    data = tmp_path / "data"; data.mkdir()
    api.set_enabled(data, True)

    def fail(*a, **k):
        raise RuntimeError()
    monkeypatch.setattr(store, "Board", fail)
    _, _, mcp = built(data, monkeypatch)
    out = json.loads(asyncio.run(mcp.call_tool("council_board", {"action": "start", "project": "x", "topic": "t",
                                                                 "session_id": "0a1b2c3d"})).content[0].text)
    assert out["error"] == "the board is unavailable: RuntimeError"


def test_the_switch_loads_nothing_of_the_sdk(tmp_path, monkeypatch):
    import importlib
    import council.board.api as api
    with monkeypatch.context() as m:
        for name in ("mcp", "mcp.types", "mcp.server.mcpserver", "mcp.server.mcpserver.utilities.types",
                     "starlette.requests", "starlette.responses"):
            m.setitem(sys.modules, name, None)  # importing any of these now fails
        importlib.reload(api)
        assert api.enabled(tmp_path) is False
        api.set_enabled(tmp_path, True)
        assert api.enabled(tmp_path) is True
    importlib.reload(api)
