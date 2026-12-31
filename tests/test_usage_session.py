"""MCP tool calls are logged with the connection they came over, so calls of one conversation can be grouped."""
import asyncio
import json
import sqlite3

import pytest

from council import server
from council.learn import Learning

SK = dict(when="Çalışan bir servisin üstüne yeniden kurulum yapılırken",
          steps="1. Eski işi durdur\n2. Bittiğini doğrula\n3. Yenisini yükle",
          learned_from="Yeniden kurulum hata verdi; bekleyince düzeldi.")
ASK = "servisin üstüne yeniden kurulum yapılırken ne yapmalı"
ACCEPT = {"Authorization": "Bearer t0k", "Accept": "application/json, text/event-stream"}


class Ctx:
    def __init__(self, headers):
        self._headers = headers

    @property
    def headers(self):
        if isinstance(self._headers, Exception):
            raise self._headers
        return self._headers


def test_caller_is_the_start_of_the_mcp_session_id_and_fits_the_log_column():
    assert server.caller(Ctx({"mcp-session-id": "6f48697e3a3f4162afe2299f47bdce91"})) == "m:6f48697e3a3f41"
    assert len(server.caller(Ctx({"mcp-session-id": "x" * 64}))) == 16
    assert server.caller(Ctx({"mcp-session-id": "ab"})) == "m:ab"


@pytest.mark.parametrize("ctx", [None, Ctx(None), Ctx({}), Ctx({"mcp-session-id": ""}), Ctx({"mcp-session-id": 7}),
                                 Ctx(RuntimeError("no request"))])
def test_caller_is_empty_and_never_raises_without_a_session(ctx):
    assert server.caller(ctx) == ""


@pytest.fixture
def mcp(tmp_path, monkeypatch):
    from starlette.testclient import TestClient

    made = []
    real = server.MCPServer
    monkeypatch.setattr(server, "MCPServer", lambda *a, **k: made.append(real(*a, **k)) or made[-1])
    monkeypatch.setenv("COUNCIL_TOKEN", "t0k")
    app, store = server.build(str(tmp_path / "data"))
    store.write("projects/havuz/turnike.md", "# Turnike\n\nTurnike kartı okumazsa kayıt tarihine bakılır.")
    skill = Learning(store).write_skill("Servisi yeniden kurarken beklet", session="s1", **SK)["path"]
    events = lambda: sqlite3.connect(store.data / "usage.sqlite3").execute(
        "select kind, session from events order by ts, rowid").fetchall()
    with TestClient(app, base_url="http://127.0.0.1:8765", headers=ACCEPT) as c:
        def connect():
            r = c.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
                "protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}})
            sid = r.headers["mcp-session-id"]
            c.post("/mcp", json={"jsonrpc": "2.0", "method": "notifications/initialized"}, headers={"mcp-session-id": sid})

            def call(name, **args):
                r = c.post("/mcp", headers={"mcp-session-id": sid}, json={
                    "jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": name, "arguments": args}})
                assert r.status_code == 200 and '"isError":true' not in r.text.replace(" ", "")
            return f"m:{sid}"[:16], call
        yield connect, events, made[0], skill


def test_search_read_open_and_context_are_logged_with_the_connection(mcp):
    connect, events, _, skill = mcp
    me, call = connect()
    call("council_search", query="turnike")
    call("council_read", path="projects/havuz/turnike.md")
    call("council_read", path=skill)
    call("council_context", query=ASK)
    assert events() == [("search", me), ("read", me), ("read", me), ("open", me), ("context", me), ("pointer", me)]


def test_two_connections_are_told_apart(mcp):
    connect, events, _, _ = mcp
    one, call1 = connect()
    two, call2 = connect()
    assert one != two
    call1("council_search", query="turnike"); call2("council_search", query="turnike"); call1("council_search", query="kart")
    assert [s for _, s in events()] == [one, two, one]


def test_a_call_without_a_connection_is_logged_without_a_session_and_identity_is_optional(mcp):
    _, events, made, _ = mcp
    asyncio.run(made.call_tool("council_search", {"query": "turnike"}))
    asyncio.run(made.call_tool("council_read", {"path": "projects/havuz/turnike.md"}))
    assert events() == [("search", ""), ("read", "")]
    shown = {t.name: t.input_schema for t in asyncio.run(made.list_tools())}
    assert sorted(shown["council_search"]["properties"]) == ["limit", "path", "query", "session_id"]
    assert sorted(shown["council_read"]["properties"]) == ["full", "part", "path", "section", "session_id"]
    assert sorted(shown["council_context"]["properties"]) == ["app", "member", "query", "role", "session_id"]
    assert not shown["council_context"].get("required")
    assert shown["council_search"]["required"] == ["query"] and shown["council_read"]["required"] == ["path"]


def test_the_session_id_an_agent_passes_is_logged_as_the_hooks_log_it(mcp):
    connect, events, made, skill = mcp
    sid = "632260f1-9247-4424-8e2f-0a90bd9019ab"
    asyncio.run(made.call_tool("council_search", {"query": "turnike", "session_id": sid}))
    asyncio.run(made.call_tool("council_read", {"path": skill, "session_id": f"  {sid} "}))
    asyncio.run(made.call_tool("council_context", {"query": ASK, "session_id": sid}))
    assert events() == [(k, sid[:16]) for k in ("search", "read", "open", "context", "pointer")]
    me, call = connect()
    call("council_search", query="turnike", session_id=sid)          # the agent's own id wins over the connection's
    call("council_search", query="turnike", session_id="   ")        # blank: the connection's
    assert events()[-2:] == [("search", sid[:16]), ("search", me)]


def test_instructions_ask_for_the_session_id_on_search_and_read():
    assert "`session_id` to council_search and council_read" in server.INSTRUCTIONS
