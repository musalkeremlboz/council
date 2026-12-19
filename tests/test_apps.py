import asyncio

from conftest import built

from council import apps


def test_known_apps_fold_case_and_space():
    assert [apps.known(v) for v in ("Duet", " duet ", "DUET", "claude")] == ["duet", "duet", "duet", "claude"]
    assert [apps.known(v) for v in ("unknown", "", None, 7)] == ["", "", "", ""]


def test_the_note_says_what_a_hook_would():
    text = apps.note("duet")
    assert text.startswith("[App] You run in Claude Duet")
    assert 'agent="Claude Duet"' in text and "Channel instructions" in text
    plain = apps.note("claude")
    assert "Channel instructions" not in plain and 'agent="Claude"' in plain
    assert apps.note("") == ""


def test_the_note_mentions_no_board():
    for app in ("duet", "claude", "chatgpt"):
        assert "council_board" not in apps.note(app)


def context(mcp, **args) -> list[str]:
    """council_context's text as lines, the way an agent receives it."""
    return asyncio.run(mcp.call_tool("council_context", args)).content[0].text.split("\n")


def test_council_context_without_app_is_what_it_was(tmp_path, monkeypatch):
    _, _, mcp = built(tmp_path / "data", monkeypatch)
    plain = context(mcp, query="vardiya", session_id="0a1b2c3d")
    other = context(mcp, query="vardiya", session_id="0a1b2c3d", app="unknown")
    assert plain[0].startswith("COUNCIL now=") and plain[1:] == other[1:]
    assert not any("[App]" in line for line in plain + other)


def test_council_context_with_app_puts_the_note_after_the_stamp(tmp_path, monkeypatch):
    _, _, mcp = built(tmp_path / "data", monkeypatch)
    lines = context(mcp, query="vardiya", session_id="0a1b2c3d", app=" Duet ")
    assert lines[0].startswith("COUNCIL now=") and lines[1].startswith("[App] You run in Claude Duet")
    assert not any("council_board" in line for line in lines)
    tool = next(t for t in asyncio.run(mcp.list_tools()) if t.name == "council_context")
    assert "duet" in tool.description and "claude" in tool.description and "chatgpt" in tool.description


def test_chatgpt_context(tmp_path, monkeypatch):
    _, _, mcp = built(tmp_path / "data", monkeypatch)
    lines = context(mcp, query="vardiya", app=" ChatGPT ")
    assert lines[1].startswith("[App] You run in ChatGPT")
    assert 'agent="ChatGPT"' in "\n".join(lines)


def test_codex_is_a_known_app(tmp_path, monkeypatch):
    assert apps.known(" Codex ") == "codex"
    assert 'agent="Codex"' in apps.note("codex") and "You run in Codex" in apps.note("codex")
    _, _, mcp = built(tmp_path / "data", monkeypatch)
    tool = next(t for t in asyncio.run(mcp.list_tools()) if t.name == "council_context")
    assert '"codex" in Codex' in tool.description
