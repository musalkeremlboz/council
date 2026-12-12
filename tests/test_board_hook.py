import json
import os
import shutil
import subprocess
import sys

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


S = "0a1b2c3d-1111-4222-8333-444455556666"
ON = {"url": "https://m.example", "token": "t", "board": "on"}


@pytest.fixture
def sent(monkeypatch):
    monkeypatch.setattr(hook, "load_config", lambda: dict(ON))
    out = []
    return out, lambda e, t: hook.board_event(e, send=lambda cfg, body: out.append(body), now=t)


def ev(name, **kw):
    return {"hook_event_name": name, "session_id": S, "transcript_path": "", **kw}


def body(kind, family="", **kw):
    return {"session": "0a1b2c3d", "host": "claude-code", "family": family, "kind": kind, **kw}


def test_change_or_heartbeat(sent):
    out, run = sent
    run(ev("PreToolUse", tool_name="Read"), 0)
    run(ev("PreToolUse", tool_name="Read"), 5)          # same kind, too soon
    run(ev("PreToolUse", tool_name="Grep"), 6)          # changed
    run(ev("PreToolUse", tool_name="Glob"), 26.1)       # same kind, BEAT passed
    assert out == [body("read"), body("search"), body("search")]


def test_message_and_stop_always_go(sent):
    out, run = sent
    for t in (0, 1):
        run(ev("UserPromptSubmit", prompt="secret prompt words"), t)
        run(ev("Stop"), t)
    assert [b["kind"] for b in out] == ["think", "stopped", "think", "stopped"]


def test_off_or_worker_sends_and_writes_nothing(monkeypatch, sent):
    out, run = sent
    monkeypatch.setattr(hook, "load_config", lambda: {"url": "https://m.example", "token": "t"})
    run(ev("PreToolUse", tool_name="Read"), 0)
    monkeypatch.setattr(hook, "load_config", lambda: dict(ON))
    monkeypatch.setenv("COUNCIL_WORKER", "1")
    run(ev("PreToolUse", tool_name="Read"), 0)
    assert out == [] and not hook.STATE.exists()


def test_the_board_tool_and_asking_send_nothing(sent):
    out, run = sent
    run(ev("PreToolUse", tool_name="mcp__council__council_board", tool_input={"action": "ask"}), 0)
    run(ev("PreToolUse", tool_name="AskUserQuestion"), 1)
    assert out == []


def test_family_from_the_session_record(sent, tmp_path):
    out, run = sent
    record = tmp_path / "s.jsonl"
    record.write_text(json.dumps({"type": "assistant", "message": {"model": "claude-opus-5-5"}}) + "\n", encoding="utf-8")
    run(ev("PreToolUse", tool_name="Read", transcript_path=str(record)), 0)
    record.unlink()  # read once, then kept in the state
    run(ev("PreToolUse", tool_name="Edit", transcript_path=str(record)), 1)
    assert [b["family"] for b in out] == ["claude", "claude"]


def test_sub_agent_is_a_helper_and_its_tools_are_heartbeats(sent):
    out, run = sent
    run(ev("SubagentStart", agent_id="a1b2c3d4e5f60718", agent_type="general-purpose"), 0)
    run(ev("PreToolUse", tool_name="Read", agent_id="a1b2c3d4e5f60718"), 1)
    run(ev("PreToolUse", tool_name="Edit", agent_id="a1b2c3d4e5f60718"), 21)
    run(ev("SubagentStop", agent_id="a1b2c3d4e5f60718"), 22)
    helper = {"id": "a1b2c3d4e5f60718", "family": "claude"}
    assert out == [body("delegate", helper={**helper, "state": "start"}), body(""),
                   body("", helper={**helper, "state": "end"})]


def test_gemini_workers_in_a_shell_command(sent):
    out, run = sent
    cmd = {"command": "COUNCIL_WORKER=1 agy -p a & COUNCIL_WORKER=1 agy -p b & wait"}
    run(ev("PreToolUse", tool_name="Bash", tool_input=cmd, tool_use_id="toolu_01ExampleExample"), 0)
    run(ev("PostToolUse", tool_name="Bash", tool_input=cmd, tool_use_id="toolu_01ExampleExample"), 9)
    run(ev("PostToolUse", tool_name="Bash", tool_input={"command": "ls"}, tool_use_id="toolu_02"), 10)
    run(ev("PreToolUse", tool_name="Bash", tool_input={**cmd, "run_in_background": True}, tool_use_id="toolu_03"), 40)
    ids = [b["helper"]["id"] for b in out if "helper" in b]
    states = [b["helper"]["state"] for b in out if "helper" in b]
    assert ids == ["toolu_01ExampleExample:0", "toolu_01ExampleExample:1"] * 2 and states == ["start"] * 2 + ["end"] * 2
    assert {b["helper"]["family"] for b in out if "helper" in b} == {"gemini"}
    assert out[-1] == body("delegate")  # in the background: the kind, no helper


def test_no_command_text_leaves(sent):
    out, run = sent
    run(ev("PreToolUse", tool_name="Bash", tool_input={"command": "API_KEY=supersecret42 pytest /home/someone/x.py"}), 0)
    run(ev("PreToolUse", tool_name="Read", tool_input={"file_path": "/home/someone/diary.md"}), 1)
    wire = json.dumps(out)
    assert out and not any(word in wire for word in ("supersecret42", "someone", "diary", "pytest"))
    for b in out:
        assert set(b) <= {"session", "host", "family", "kind", "helper"} and len(json.dumps(b)) <= 4096


def test_post_signal_never_raises():
    for cfg in ({"url": "http://127.0.0.1:9", "token": "t"}, {}, {"url": "not a url", "token": "t"}, None):
        assert hook.post_signal(cfg, {"session": "0a1b2c3d"}, timeout=0.5) is None


def test_waiting_survives_the_hook_end_to_end(board_app, sent):
    from test_board_api import call
    c, store, mcp = board_app
    out, run = sent
    store.write("projects/ev/project.md", "# Ev\n")
    call(mcp, "council_board", action="start", project="ev", topic="Kapı zili", kind="write", session_id=S)
    call(mcp, "council_board", action="ask", question="Hangi renk?", session_id=S)
    run(ev("PreToolUse", tool_name="mcp__council__council_board", tool_input={"action": "ask"}), 0)
    run(ev("Stop"), 1)
    for b in out:
        assert c.post("/api/board/signal", json=b).json() == {}
    assert call(mcp, "council_board_read")["projects"][0]["live"][0]["state"] == "waiting"
    assert c.post("/api/board/signal", json=body("read")).json() == {}
    assert call(mcp, "council_board_read")["projects"][0]["live"][0]["state"] == "working"


def config_file(tmp_path, url="http://127.0.0.1:9"):
    f = tmp_path / "cfg.json"
    f.write_text(json.dumps({"url": url, "token": "t", "board": "on"}), encoding="utf-8")
    return f


def test_the_board_process_prints_nothing_and_exits_0(tmp_path):
    env = {**os.environ, "COUNCIL_CONFIG": str(config_file(tmp_path)), "HOME": str(tmp_path), "USERPROFILE": str(tmp_path)}
    env.pop("COUNCIL_WORKER", None)
    for stdin in (json.dumps(ev("PreToolUse", tool_name="Read")), "not json", "[]"):
        done = subprocess.run([sys.executable, hook.__file__, "board"], input=stdin.encode(), env=env,
                              capture_output=True, timeout=20)
        assert done.returncode == 0 and done.stdout == b"" and done.stderr == b""


def test_the_lone_hook_file_runs(tmp_path):
    lone = tmp_path / "lone" / "hook.py"
    lone.parent.mkdir()
    shutil.copyfile(hook.__file__, lone)
    env = {"COUNCIL_CONFIG": str(config_file(tmp_path)), "HOME": str(tmp_path), "USERPROFILE": str(tmp_path),
           "PATH": os.environ.get("PATH", ""), "SYSTEMROOT": os.environ.get("SYSTEMROOT", "")}
    done = subprocess.run([sys.executable, "-I", str(lone), "board"], cwd=tmp_path / "lone",
                          input=json.dumps(ev("Stop")).encode(), env=env, capture_output=True, timeout=20)
    assert done.returncode == 0 and done.stderr == b""


def test_no_argument_is_todays_hook(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["hook.py"])
    monkeypatch.setattr(sys, "stdin", type("I", (), {"buffer": __import__("io").BytesIO(b'{"hook_event_name": "PreToolUse", "tool_name": "Read"}')})())
    assert hook.main() == 0 and capsys.readouterr().out == ""


def test_helper_without_an_id_sends_only_the_kind(sent):
    out, run = sent
    cmd = {"command": "COUNCIL_WORKER=1 agy -p a"}
    run(ev("PreToolUse", tool_name="Bash", tool_input=cmd), 0)
    run(ev("PostToolUse", tool_name="Bash", tool_input=cmd, tool_use_id=""), 1)
    run(ev("SubagentStart", agent_id=""), 2)
    assert out == [body("delegate")]


def test_helper_ids_are_clipped(sent):
    out, run = sent
    run(ev("SubagentStart", agent_id="x" * 200), 0)
    assert len(out[0]["helper"]["id"]) == 64


A = "0a1b2c3d-1111-4222-8333-444455556666"


def agy(name, **kw):
    return {"hookEventName": name, "conversationId": A, "rootConversationId": A, "modelName": "gemini-4-neon", **kw}


@pytest.fixture
def later(monkeypatch):
    monkeypatch.setattr(hook, "load_config", lambda: dict(ON))
    out = []
    return out, lambda e, first, t: hook.board_turn(e, first, later=out.append, now=t)


def test_turn_start_heartbeat_and_stop(later):
    out, run = later
    run(agy("PreInvocation", invocationNum=0), True, 0)
    run(agy("PreInvocation", invocationNum=1), False, 5)
    run(agy("PreInvocation", invocationNum=2), False, 25.5)
    run(agy("Stop", terminationReason="MAX_TURNS"), False, 26)
    g = {"session": "0a1b2c3d", "host": "antigravity", "family": "gemini"}
    assert out == [{**g, "kind": "think"}, {**g, "kind": ""}, {**g, "kind": "stopped"}]


@pytest.mark.parametrize("model,family", [("claude-sonnet-x", "claude"), ("", "gemini"), (None, "gemini"), ("gemini-3", "gemini")])
def test_turn_family(later, model, family):
    out, run = later
    run(agy("PreInvocation", modelName=model), True, 0)
    assert out[0]["family"] == family


def test_turn_host_in_openbot(later, monkeypatch):
    out, run = later
    monkeypatch.setenv("OPENBOT_AGENT_PROCESS", "1")
    run(agy("Stop"), False, 0)
    assert out[0]["host"] == "openbot"


def test_turn_off_sends_nothing(later, monkeypatch):
    out, run = later
    monkeypatch.setattr(hook, "load_config", lambda: {"url": "https://m.example", "token": "t"})
    run(agy("PreInvocation"), True, 0)
    assert out == []


def test_turn_without_a_config_does_not_raise(monkeypatch):
    def boom():
        raise RuntimeError("no config")

    monkeypatch.setattr(hook, "load_config", boom)
    assert hook.board_turn(agy("Stop"), False, later=lambda b: 1 / 0) is None


def test_antigravity_output_is_unchanged_and_the_signal_is_handed_off(monkeypatch, capsys):
    calls = []
    monkeypatch.setattr(hook, "context_for", lambda *a, **k: "CTX")
    monkeypatch.setattr(hook, "send_later", calls.append)
    monkeypatch.setattr(hook, "load_config", lambda: {"url": "https://m.example", "token": "t"})
    hook.antigravity(agy("PreInvocation", invocationNum=0, lastUserInput="merhaba"))
    off = capsys.readouterr().out
    monkeypatch.setattr(hook, "load_config", lambda: dict(ON))
    hook.antigravity(agy("PreInvocation", invocationNum=0, lastUserInput="selam"))
    assert capsys.readouterr().out == off  # the board prints nothing of its own
    assert [b["kind"] for b in calls] == ["think"]


def test_send_later_starts_a_detached_child(monkeypatch):
    seen = {}

    class FakePopen:
        def __init__(self, argv, **kw):
            seen.update(argv=argv, **kw)

    monkeypatch.setattr(hook.subprocess, "Popen", FakePopen)
    hook.send_later({"session": "0a1b2c3d", "kind": "think"})
    assert seen["argv"][1:3] == [hook.__file__, "board-send"] and json.loads(seen["argv"][3])["kind"] == "think"
    assert seen["stdin"] is seen["stdout"] is seen["stderr"] is hook.subprocess.DEVNULL
    assert seen.get("start_new_session") is True or seen.get("creationflags")


def test_board_send_posts_the_body(monkeypatch):
    got = []
    monkeypatch.setattr(hook, "load_config", lambda: dict(ON))
    monkeypatch.setattr(hook, "post_signal", lambda cfg, b, timeout=3.0: got.append(b))
    assert hook.board_main(["board-send", json.dumps({"session": "0a1b2c3d", "kind": "think"})]) == 0
    assert hook.board_main(["board-send", "not json"]) == 0
    assert got == [{"session": "0a1b2c3d", "kind": "think"}]


def test_turn_does_nothing_for_a_worker(later):
    out, run = later
    run(agy("PreInvocation", rootConversationId="9f9f9f9f-0000-4000-8000-000000000000"), True, 0)
    run(agy("Stop", rootConversationId="9f9f9f9f-0000-4000-8000-000000000000"), False, 1)
    assert out == [] and not hook.STATE.exists()


def test_worker_helper_id_keeps_its_suffix(sent):
    out, run = sent
    cmd = {"command": "COUNCIL_WORKER=1 agy -p a && COUNCIL_WORKER=1 agy -p b"}
    run(ev("PreToolUse", tool_name="Bash", tool_input=cmd, tool_use_id="t" * 200), 0)
    ids = [b["helper"]["id"] for b in out if "helper" in b]
    assert len(ids) == 2 and all(len(i) <= 64 for i in ids) and [i[-2:] for i in ids] == [":0", ":1"]


def test_a_blank_agent_id_is_missing(sent):
    out, run = sent
    run(ev("SubagentStart", agent_id="   "), 0)
    run(ev("SubagentStop", agent_id="  "), 1)
    assert all("helper" not in b for b in out)


def test_note_is_short_and_only_with_the_board_on(monkeypatch):
    assert len(hook.BOARD_NOTE) <= 500
    monkeypatch.setattr(hook, "fetch", lambda cfg, payload, timeout=8.0: "MEMORY")
    monkeypatch.setattr(hook, "load_config", lambda: {"url": "https://m.example", "token": "t"})
    off = hook.context_for("SessionStart", S, "")
    monkeypatch.setattr(hook, "load_config", lambda: dict(ON))
    on = hook.context_for("SessionStart", S, "")
    assert "[Board]" not in off and on == off + "\n\n" + hook.BOARD_NOTE
    assert "[Board]" not in hook.context_for("UserPromptSubmit", S, "selam")
    assert hook.BOARD_NOTE in hook.context_for("SessionStart", S, "", delegation=False, host=True)


def record(tmp_path, calls, flavour="claude"):
    f = tmp_path / "rec.jsonl"
    lines = []
    for name, args in calls:
        if flavour == "claude":
            lines.append({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": name, "input": args}]}})
        else:
            lines.append({"tool_calls": [{"name": name, "args": json.dumps(args)}]})
    f.write_text("\n".join(json.dumps(x) for x in lines) + "\n", encoding="utf-8")
    return str(f)


B = "mcp__council__council_board"


@pytest.mark.parametrize("calls,expected", [
    ([("Edit", {})], "not on the owner's board"),
    ([(B, {"action": "start"}), ("Edit", {})], "still open"),
    ([(B, {"action": "start"}), ("Edit", {}), (B, {"action": "ask"})], None),
    ([(B, {"action": "start"}), ("Edit", {}), (B, {"action": "finish"})], None),
    ([(B, {"action": "start"}), (B, {"action": "project"})], None),  # no file changed
])
def test_reminder(tmp_path, monkeypatch, calls, expected):
    monkeypatch.setattr(hook, "load_config", lambda: dict(ON))
    said = []
    event = {"session_id": S, "transcript_path": record(tmp_path, calls)}
    hook.stop_check(event, session_info=lambda *a, **k: {"last_log": 9e12}, reply=said.append)
    text = "\n".join(said)
    assert (expected in text) if expected else ("owner's board" not in text)


def test_reminder_once_per_session_and_never_when_off(tmp_path, monkeypatch):
    said = []
    event = {"session_id": S, "transcript_path": record(tmp_path, [("Edit", {})])}
    info = lambda *a, **k: {"last_log": 9e12}
    monkeypatch.setattr(hook, "load_config", lambda: {"url": "https://m.example", "token": "t"})
    hook.stop_check(event, session_info=info, reply=said.append)
    monkeypatch.setattr(hook, "load_config", lambda: dict(ON))
    hook.stop_check(event, session_info=info, reply=said.append)
    hook.stop_check(event, session_info=info, reply=said.append)
    assert sum("owner's board" in s for s in said) == 1


def test_reminder_reads_an_antigravity_record(tmp_path, monkeypatch):
    monkeypatch.setattr(hook, "load_config", lambda: dict(ON))
    path = record(tmp_path, [(B, {"action": "start"}), ("write_file", {})], flavour="agy")
    assert hook.board_actions(path) == ["start"]
    said = []
    hook.stop_check({"session_id": S, "transcript_path": path}, session_info=lambda *a, **k: {"last_log": 9e12},
                    reply=said.append)
    assert "still open" in "\n".join(said)


def test_reminder_keeps_the_other_state_keys(tmp_path, monkeypatch):
    monkeypatch.setattr(hook, "load_config", lambda: dict(ON))
    event = {"session_id": S, "transcript_path": record(tmp_path, [("Edit", {})])}
    hook.stop_check(event, session_info=lambda *a, **k: {"last_log": 0}, reply=lambda t: None)
    state = json.loads((hook.STATE / f"{S[:16]}.json").read_text())
    assert state["board"] is True and {"line", "review_line"} <= set(state)


def test_a_background_helper_keeps_its_agent_on_the_board_end_to_end(board_app, sent):
    # The order seen on the board: message, helper launched, paper opened, the agent's turn ends, the helper works on.
    from test_board_api import call
    c, store, mcp = board_app
    out, run = sent
    store.write("projects/ev/project.md", "# Ev\n")
    helper = "a1b2c3d4e5f60718"

    def deliver(*events):
        del out[:]
        for e, t in events:
            run(e, t)
        for b in out:
            assert c.post("/api/board/signal", json=b).json() == {}

    deliver((ev("UserPromptSubmit"), 0), (ev("PreToolUse", tool_name="Agent"), 70), (ev("SubagentStart", agent_id=helper), 77))
    call(mcp, "council_board", action="start", project="ev", topic="Kapı zili", kind="delegate", session_id=S)
    deliver((ev("Stop"), 107), (ev("PreToolUse", tool_name="Read", agent_id=helper), 130))
    live = call(mcp, "council_board_read")["projects"][0]["live"][0]
    assert (live["kind"], live["state"], live["helpers"]) == ("delegate", "working", ["claude"])
    deliver((ev("SubagentStop", agent_id=helper), 200))
    live = call(mcp, "council_board_read")["projects"][0]["live"][0]
    assert (live["state"], live["helpers"]) == ("stopped", [])


def test_the_note_asks_for_the_paper_before_anything_else():
    # Seen on the board: a paper opened 90 seconds after the owner's message, after the helper had started.
    assert "before you read, plan or start a helper" in hook.BOARD_NOTE
