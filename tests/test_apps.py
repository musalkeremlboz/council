import asyncio

from conftest import built

from council import apps


def test_known_apps_fold_case_and_space():
    assert [apps.known(v) for v in ("Duet", " duet ", "DUET", "claude")] == ["duet", "duet", "duet", "claude"]
    assert [apps.known(v) for v in ("chatgpt", "", None, 7)] == ["", "", "", ""]


def test_the_note_says_what_a_hook_would():
    text = apps.note("duet", board=True)
    assert text.startswith("[App] You run in Claude Duet")
    assert 'agent="Claude Duet"' in text and 'action="answer"' in text and "council_board_read" in text
    plain = apps.note("claude", board=False)
    assert "council_board" not in plain and "Channel instructions" not in plain and 'agent="Claude"' in plain
    assert apps.note("", board=True) == ""


def test_kinds_by_tool():
    assert [apps.kind_of(t) for t in ("council_search", "council_read", "council_list", "council_context",
                                      "council_board", "council_log", "council_rule")] == \
        ["search", "read", "read", "think", "think", "write", "write"]


def test_sessions_are_keyed_by_eight_characters_and_bounded():
    s = apps.Sessions()
    s.put("0a1b2c3d-ffff-4000-8000-000000000000", "duet")
    assert s.get("0a1b2c3d") == "duet" and s.get(" 0a1b2c3d-other ") == "duet" and s.get("ffffffff") == ""
    for n in range(apps.Sessions.LIMIT):
        s.put(f"{n:08x}", "claude")
    assert s.get("0a1b2c3d") == ""


def context(mcp, **args) -> list[str]:
    """council_context's text as lines, the way an agent receives it."""
    return asyncio.run(mcp.call_tool("council_context", args)).content[0].text.split("\n")


def test_council_context_without_app_is_what_it_was(tmp_path, monkeypatch):
    _, _, mcp = built(tmp_path / "data", monkeypatch)
    plain = context(mcp, query="vardiya", session_id="0a1b2c3d")
    other = context(mcp, query="vardiya", session_id="0a1b2c3d", app="chatgpt")
    assert plain[0].startswith("COUNCIL now=") and plain[1:] == other[1:]
    assert not any("[App]" in line for line in plain + other)


def test_council_context_with_app_puts_the_note_after_the_stamp(tmp_path, monkeypatch):
    _, _, mcp = built(tmp_path / "data", monkeypatch)
    lines = context(mcp, query="vardiya", session_id="0a1b2c3d", app=" Duet ")
    assert lines[0].startswith("COUNCIL now=") and lines[1].startswith("[App] You run in Claude Duet")
    assert not any("council_board" in line for line in lines)  # the board is off
    tool = next(t for t in asyncio.run(mcp.list_tools()) if t.name == "council_context")
    assert "duet" in tool.description and "claude" in tool.description


def test_with_the_board_on_the_note_has_its_lines(board_app):
    _, _, mcp = board_app
    text = "\n".join(context(mcp, session_id="0a1b2c3d", app="duet"))
    assert 'action="answer"' in text and "council_board_read" in text


def test_the_note_follows_the_tools_the_server_registered_not_the_flag_file(tmp_path, monkeypatch):
    from council.board import api

    _, store, mcp = built(tmp_path / "data", monkeypatch)  # the board is off at build time
    api.set_enabled(store.data, True)
    text = "\n".join(context(mcp, session_id="0a1b2c3d", app="duet"))
    assert text.count("[App]") == 1 and "council_board" not in text
