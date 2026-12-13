import asyncio
import json

from starlette.testclient import TestClient

from conftest import built
from test_panel_leak import leaked  # finds every marker, folded the way the panel's leak test folds them

S = "0a1b2c3d"
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 64


def test_no_answer_of_the_board_carries_a_word_from_the_notes(leaky, monkeypatch):
    from council.board import api
    api.set_enabled(leaky, True)
    app, store, mcp = built(leaky, monkeypatch)
    said = []
    tool = lambda name, /, **args: said.append(asyncio.run(mcp.call_tool(name, args)).content[0].text)
    with TestClient(app, base_url="http://127.0.0.1:8765", headers={"Authorization": "Bearer t0k"}) as c:
        tool("council_board", action="start", project="no-such-project", topic="konu", session_id=S)  # lists folder names
        tool("council_board", action="project", project="ev", name="Ev")
        tool("council_board", action="start", project="ev", topic="konu", kind="write", session_id=S)
        said.append(c.post("/api/board/signal", json={"session": S, "kind": "read"}).text)
        said.append(c.post("/api/board/proof", content=PNG, headers={"Content-Type": "image/png"}).text)
        tool("council_board", action="ask", question="soru", session_id=S)
        tool("council_board", action="finish", title="başlık", sentence="cümle", session_id=S)
        tool("council_board_read")
        tool("council_board_read", project="ev")
    assert leaked("\n".join(said)) == []
    assert "ev" in json.loads(said[0])["error"]  # folder names may be named; nothing else from the notes
