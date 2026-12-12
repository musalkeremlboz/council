import pytest

from council import board, hook
from council.board import rules


def test_constants_match_the_server():
    assert hook.BOARD_KINDS == board.KINDS and hook.BOARD_HOSTS == board.HOSTS
    assert hook.BOARD_FAMILIES == board.FAMILIES


@pytest.mark.parametrize("model", ["claude-opus-5-5", "sonnet", "Fable 5.2", "mythos", "gemini-4-neon", "gpt-6", "", None, 3])
def test_family_agrees_with_the_server(model):
    assert hook.model_family(model) == rules.family_of(model)


def test_board_on_needs_exactly_on():
    assert hook.board_on({"board": "on"})
    assert not any(hook.board_on(c) for c in ({}, {"board": True}, {"board": "ON"}, None, "on", {"board": "off"}))


@pytest.mark.parametrize("command,kind", [
    ("pytest -q tests/test_x.py", "test"), ("python3 -m pytest -q", "test"), ("uv run pytest", "test"),
    ("cd app && npm test", "test"), ("npm run test -- --watch=false", "test"), ("node --test tests/js", "test"),
    ("FOO=1 go test ./...", "test"), ("/usr/local/bin/pytest", "test"), ("cargo test", "test"),
    ("git status", "run"), ("ls -la | grep test", "run"), ("echo pytest", "run"), ("npm install", "run"),
    ("python3 script.py --test", "run"), ("unterminated 'quote", "run"), ("", "run"),
])
def test_shell_kind(command, kind):
    assert hook.shell_kind(command) == kind


@pytest.mark.parametrize("command,n", [
    ("COUNCIL_WORKER=1 agy --model gemini-x -p 'find the bug'", 1),
    ("cd /tmp/w1 && COUNCIL_WORKER=1 agy -p a & cd /tmp/w2 && COUNCIL_WORKER=1 agy -p b & wait", 2),
    ("env COUNCIL_WORKER=1 gemini -p hi", 1), ("council delegate --model x 'brief'", 1),
    ("agy -p 'not a worker'", 0), ("COUNCIL_WORKER=0 agy -p x", 0), ("echo COUNCIL_WORKER=1 agy", 0),
])
def test_worker_runs(command, n):
    assert hook.worker_runs(command) == n


@pytest.mark.parametrize("tool,tool_input,kind", [
    ("Read", {}, "read"), ("Grep", {}, "search"), ("Glob", {}, "search"), ("Edit", {}, "write"),
    ("Write", {}, "write"), ("Agent", {}, "delegate"), ("Task", {}, "delegate"), ("TodoWrite", {}, "think"),
    ("Bash", {"command": "pytest -q"}, "test"), ("Bash", {"command": "git log"}, "run"),
    ("Bash", {"command": "COUNCIL_WORKER=1 agy -p x"}, "delegate"), ("Bash", None, "run"),
    ("mcp__council__council_read", {}, "read"), ("mcp__council__council_search", {}, "search"),
    ("mcp__council__council_edit", {}, "write"), ("mcp__council__council_log", {}, "write"),
    ("mcp__gen__generate_image", {}, "draw"), ("mcp__ccd_session__start_session", {}, "delegate"),
    ("mcp__ccd_turn__update_plan", {}, "think"), ("mcp__some__click", {}, "run"), ("Unknown", {}, "run"),
    ("mcp__council__council_board", {}, None), ("AskUserQuestion", {}, None),
    ("mcp__council__council_board_read", {}, "read"),
])
def test_tool_kind(tool, tool_input, kind):
    assert hook.tool_kind(tool, tool_input) == kind


def test_board_host(monkeypatch):
    assert hook.board_host(False) == "claude-code" and hook.board_host(True) == "antigravity"
    monkeypatch.setenv("OPENBOT_AGENT_PROCESS", "1")
    assert hook.board_host(False) == hook.board_host(True) == "openbot"
