"""The worker switch: a session started as a worker gets nothing from the memory.

A worker is a session another agent started for one piece of work: it is briefed in full by that agent, which
also records the work. Two things make a session a worker: `COUNCIL_WORKER=1` in the hook's environment (any
program), and, on Antigravity, a conversation that is not its own root (a sub-agent). For a worker the hook adds
no context, stamps no session, asks nothing at the end and makes no request to the memory."""

import io
import json

import pytest

from council import hook

SID = "1a2b3c4d-0000-4000-8000-00000000abcd"
CHILD = "9f8e7d6c-0000-4000-8000-00000000dcba"


@pytest.fixture(autouse=True)
def own_state(tmp_path, monkeypatch):
    monkeypatch.setattr(hook, "STATE", tmp_path / "state")
    monkeypatch.setattr(hook, "CONFIG", tmp_path / "no-config.json")
    monkeypatch.setattr(hook, "load_config", lambda: {"url": "http://x", "token": "t"})
    monkeypatch.delenv(hook.HOST_ENV, raising=False)
    monkeypatch.delenv(hook.WORKER_ENV, raising=False)


def run(monkeypatch, capsys, ev):
    """What the hook printed for the event, the requests it made to the memory, and whether it asked the
    end-of-work questions."""
    asked, stops = [], []
    monkeypatch.setattr(hook, "fetch", lambda cfg, payload, timeout=8.0: asked.append(payload) or "NOTES")
    monkeypatch.setattr(hook, "server_session", lambda *a, **k: stops.append("server") or {})
    monkeypatch.setattr(hook, "stop_check", lambda *a, **k: stops.append("stop"))
    monkeypatch.setattr(hook.sys, "stdin", io.TextIOWrapper(io.BytesIO(json.dumps(ev).encode("utf-8")), encoding="utf-8"))
    assert hook.main() == 0
    return capsys.readouterr().out, asked, stops


def claude(name, **more):
    return {"hook_event_name": name, "session_id": SID, "transcript_path": "", "cwd": "/work", **more}


def agy(name, conversation=SID, root=SID, **more):
    ev = {"hookEventName": name, "conversationId": conversation, "cwd": "/work", "modelName": "gemini-x",
          "lastUserInput": "havuz vardiyası ne zaman", **more}
    if root is not None:
        ev["rootConversationId"] = root
    return ev


# ---------- the environment switch ----------
@pytest.mark.parametrize("ev", [claude("SessionStart", source="startup"), claude("UserPromptSubmit", prompt="merhaba"),
                                claude("Stop")])
def test_a_claude_code_worker_gets_nothing_and_the_memory_is_not_asked(monkeypatch, capsys, tmp_path, ev):
    monkeypatch.setenv(hook.WORKER_ENV, "1")
    out, asked, stops = run(monkeypatch, capsys, ev)
    assert out == "" and asked == [] and stops == []
    assert not (tmp_path / "state").exists()  # no session stamp, no kept rest, no reminder state


@pytest.mark.parametrize("ev", [agy("SessionStart"), agy("PreInvocation", invocationNum=0), agy("Stop"),
                                agy("PostInvocation")])
def test_an_antigravity_worker_gets_an_empty_answer_and_the_memory_is_not_asked(monkeypatch, capsys, tmp_path, ev):
    monkeypatch.setenv(hook.WORKER_ENV, "1")
    out, asked, stops = run(monkeypatch, capsys, ev)
    assert json.loads(out) == {} and asked == [] and stops == []
    assert not (tmp_path / "state").exists()


@pytest.mark.parametrize("value", ["", "0", "true", "yes", " 1"])
def test_only_the_value_one_makes_a_worker(monkeypatch, capsys, value):
    monkeypatch.setenv(hook.WORKER_ENV, value)
    out, asked, _ = run(monkeypatch, capsys, claude("SessionStart", source="startup"))
    assert asked == [{"mode": "start", "session_id": SID, "app": "claude-code"}] and f"COUNCIL session={SID}" in out


def test_without_the_switch_a_session_is_served_as_before(monkeypatch, capsys):
    out, asked, _ = run(monkeypatch, capsys, claude("UserPromptSubmit", prompt="havuz vardiyası ne zaman"))
    assert asked == [{"mode": "prompt", "query": "havuz vardiyası ne zaman", "session_id": SID}] and "NOTES" in out
    out, asked, _ = run(monkeypatch, capsys, agy("SessionStart"))
    assert asked == [{"mode": "start", "session_id": SID, "app": "antigravity"}] and "injectSteps" in json.loads(out)


def test_a_workers_own_sub_agent_calls_are_still_held_to_the_ceiling(monkeypatch, capsys):
    """The ceiling is a guard on spending, not memory: it stays."""
    monkeypatch.setenv(hook.WORKER_ENV, "1")
    seen = []
    monkeypatch.setattr(hook, "delegation_check", lambda event: seen.append(event["tool_name"]))
    out, asked, _ = run(monkeypatch, capsys, claude("PreToolUse", tool_name="Agent", tool_input={"prompt": "x"}))
    assert seen == ["Agent"] and asked == []


# ---------- Antigravity's own sub-agents ----------
@pytest.mark.parametrize("ev", [agy("SessionStart", CHILD, SID), agy("PreInvocation", CHILD, SID, invocationNum=0),
                                agy("Stop", CHILD, SID)])
def test_an_antigravity_sub_agent_is_a_worker_without_any_switch(monkeypatch, capsys, tmp_path, ev):
    out, asked, stops = run(monkeypatch, capsys, ev)
    assert json.loads(out) == {} and asked == [] and stops == []
    assert not (tmp_path / "state").exists()


@pytest.mark.parametrize("root", [SID, None, ""])
def test_a_root_conversation_or_one_that_names_no_root_is_not_a_worker(monkeypatch, capsys, root):
    out, asked, _ = run(monkeypatch, capsys, agy("SessionStart", SID, root))
    assert asked == [{"mode": "start", "session_id": SID, "app": "antigravity"}] and "injectSteps" in json.loads(out)


def test_a_claude_code_event_that_happens_to_name_a_root_is_not_a_worker(monkeypatch, capsys):
    out, asked, _ = run(monkeypatch, capsys, claude("SessionStart", source="startup", rootConversationId=CHILD))
    assert asked == [{"mode": "start", "session_id": SID, "app": "claude-code"}]
