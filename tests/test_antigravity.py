"""Agents that run on Antigravity (Gemini): its hooks file, and the hook's translation of its events and answers.

The shapes below are the ones a real session sent and read: camelCase fields, `injectSteps` for added context,
`{"decision": "continue"}` to keep the agent going, a session record whose steps carry `tool_calls`."""

import datetime as dt
import io
import json

import pytest

from council import hook, local, openbot

SID = "1a2b3c4d-0000-4000-8000-00000000abcd"


@pytest.fixture(autouse=True)
def own_state(tmp_path, monkeypatch):
    monkeypatch.setattr(hook, "STATE", tmp_path / "state")
    monkeypatch.setattr(hook, "CONFIG", tmp_path / "no-config.json")
    monkeypatch.setattr(hook, "load_config", lambda: {"url": "http://x", "token": "t"})
    monkeypatch.delenv(hook.HOST_ENV, raising=False)


def event(name, **more):
    return {"hookEventName": name, "conversationId": SID, "rootConversationId": SID, "cwd": "/work",
            "workspacePaths": ["/work"], "modelName": "gemini-x", "lastUserInput": "havuz vardiyası ne zaman", **more}


def run(monkeypatch, capsys, ev, served="NOTES"):
    asked = []
    monkeypatch.setattr(hook, "fetch", lambda cfg, payload, timeout=8.0: asked.append(payload) or served)
    monkeypatch.setattr(hook.sys, "stdin", io.TextIOWrapper(io.BytesIO(json.dumps(ev).encode("utf-8")), encoding="utf-8"))
    assert hook.main() == 0
    return json.loads(capsys.readouterr().out), asked


def injected(out):
    (step,) = out["injectSteps"]
    return step["systemMessage"]["systemMessage"]


# ---------- the hook ----------
def test_session_start_gives_the_start_context_as_a_system_message(monkeypatch, capsys):
    out, asked = run(monkeypatch, capsys, event("SessionStart"), "MEMORY\n[Core · core.md]\nad\n")
    text = injected(out)
    assert asked == [{"mode": "start", "session_id": SID, "app": "antigravity"}]
    assert text.startswith(f"COUNCIL session={SID} now=") and "[Core · core.md]\nad" in text
    assert "[Host app]" in text  # an Antigravity agent of ours runs inside a host app
    assert "[Delegation]" not in text  # the tiers of that note are Claude's models
    assert "hookSpecificOutput" not in out


def test_the_first_model_call_of_a_turn_gets_the_notes_for_the_users_words(monkeypatch, capsys):
    out, asked = run(monkeypatch, capsys, event("PreInvocation", invocationNum=0, initialNumSteps=1))
    assert asked == [{"mode": "prompt", "query": "havuz vardiyası ne zaman", "session_id": SID}]
    assert injected(out).endswith("NOTES")


def test_later_model_calls_of_the_same_turn_add_nothing(monkeypatch, capsys):
    run(monkeypatch, capsys, event("PreInvocation", invocationNum=0))
    out, asked = run(monkeypatch, capsys, event("PreInvocation", invocationNum=1, initialNumSteps=5))
    assert out == {} and asked == []


def test_a_new_message_is_answered_even_if_the_call_number_did_not_start_over(monkeypatch, capsys):
    run(monkeypatch, capsys, event("PreInvocation", invocationNum=0))
    out, asked = run(monkeypatch, capsys, event("PreInvocation", invocationNum=3, lastUserInput="kulüp ödemeleri"))
    assert asked[0]["query"] == "kulüp ödemeleri" and "injectSteps" in out
    out, asked = run(monkeypatch, capsys, event("PreInvocation", invocationNum=4, lastUserInput="kulüp ödemeleri"))
    assert out == {} and asked == []


def test_the_same_words_sent_again_open_a_new_turn(monkeypatch, capsys):
    run(monkeypatch, capsys, event("PreInvocation", invocationNum=0))
    out, asked = run(monkeypatch, capsys, event("PreInvocation", invocationNum=0))
    assert len(asked) == 1 and "injectSteps" in out


def test_the_host_apps_wrapping_is_not_what_the_notes_are_matched_to(monkeypatch, capsys):
    wrapped = "<USER_REQUEST>\n<openbot_turn_style>\nplain line\n</openbot_turn_style> kulüp ödemelerini özetle\n</USER_REQUEST>"
    out, asked = run(monkeypatch, capsys, event("PreInvocation", invocationNum=0, lastUserInput=wrapped))
    assert asked[0]["query"] == "kulüp ödemelerini özetle"


def test_the_rest_of_a_long_start_context_comes_with_the_first_message(monkeypatch, capsys):
    long = "Instructions.\n" * 30 + "".join(f"[Rules · rules.md]\n" + "".join(f"rule {s} {i:04d} " + "x" * 60 + "\n" for i in range(60))
                                           for s in "ab")
    first = injected(run(monkeypatch, capsys, event("SessionStart"), long)[0])
    assert hook.size(first) <= hook.CAP and "more characters" in first
    second = injected(run(monkeypatch, capsys, event("PreInvocation", invocationNum=0), "NOTES")[0])
    assert hook.REST_HEAD in second
    lines = {l for l in (first + second).splitlines() if l.startswith("rule ")}
    assert len(lines) == 120  # nothing lost between the two


def test_events_we_do_not_use_get_an_empty_answer(monkeypatch, capsys):
    for name in ("PostInvocation", "PostToolUse", "PreToolUse", "SomethingNew"):
        out, asked = run(monkeypatch, capsys, event(name))
        assert out == {} and asked == []


def test_an_unreachable_memory_is_said_once_and_fails_nothing(monkeypatch, capsys):
    def down(cfg, payload, timeout=8.0):
        raise OSError("down")

    monkeypatch.setattr(hook, "fetch", down)
    monkeypatch.setattr(hook.sys, "stdin", io.TextIOWrapper(io.BytesIO(json.dumps(event("SessionStart")).encode()), encoding="utf-8"))
    assert hook.main() == 0
    assert "unreachable" in injected(json.loads(capsys.readouterr().out))


def test_a_claude_code_event_is_still_answered_in_its_own_form(monkeypatch, capsys):
    out, _ = run(monkeypatch, capsys, {"hook_event_name": "UserPromptSubmit", "session_id": "s1", "prompt": "merhaba"})
    assert out["hookSpecificOutput"]["additionalContext"].endswith("NOTES") and "injectSteps" not in out


# ---------- the end of a turn ----------
def record(tmp_path, names, start=1000.0):
    """A session record as Antigravity writes it: one step a line, tool calls on the model's steps."""
    f = tmp_path / "transcript_full.jsonl"
    lines = [json.dumps({"step_index": 0, "source": "USER_EXPLICIT", "type": "USER_INPUT", "content": "hi"})]
    for k, n in enumerate(names):
        n, args = n if isinstance(n, tuple) else (n, {})
        ts = dt.datetime.fromtimestamp(start + k * 10, dt.timezone.utc).isoformat().replace("+00:00", "Z")
        lines.append(json.dumps({"step_index": k + 1, "source": "MODEL", "type": "PLANNER_RESPONSE", "created_at": ts,
                                 "tool_calls": [{"name": n, "args": {**args, "toolSummary": "x"}}]}))
    f.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return str(f)


def stop(tmp_path, monkeypatch, capsys, names, skills=(), **more):
    asked = []

    def info(sid, review=False, read=None):
        asked.append({"sid": sid, "review": review, "read": read})
        return {"last_log": None, "skills": list(skills)}

    monkeypatch.setattr(hook, "server_session", info)
    monkeypatch.setattr(hook, "load_config", lambda: {})
    ev = event("Stop", **{"transcriptPath": record(tmp_path, names), "terminationReason": "NO_TOOL_CALL",
                          "continuationActive": False, "executionNum": 0, "fullyIdle": True, **more})
    monkeypatch.setattr(hook.sys, "stdin", io.TextIOWrapper(io.BytesIO(json.dumps(ev).encode("utf-8")), encoding="utf-8"))
    assert hook.main() == 0
    return json.loads(capsys.readouterr().out), asked


def test_a_turn_that_changed_notes_without_a_log_is_kept_going_once(tmp_path, monkeypatch, capsys):
    out, _ = stop(tmp_path, monkeypatch, capsys, ["read_file", "mcp_COUNCIL_council_edit"])
    assert out["decision"] == "continue" and "council_log" in out["reason"] and f"session_id={SID}" in out["reason"]
    out, _ = stop(tmp_path, monkeypatch, capsys, ["read_file", "mcp_COUNCIL_council_edit"])
    assert out == {}  # reminded once


def test_a_turn_that_logged_its_work_or_changed_nothing_ends(tmp_path, monkeypatch, capsys):
    assert stop(tmp_path, monkeypatch, capsys, ["mcp_COUNCIL_council_edit", "mcp_COUNCIL_council_log"])[0] == {}
    assert stop(tmp_path, monkeypatch, capsys, ["read_file", "run_command"])[0] == {}


def test_file_edits_count_as_work_to_record(tmp_path, monkeypatch, capsys):
    for tool in ("edit_file", "write_file"):
        own = tool + "-conversation"  # a conversation of its own, and its own root: not a sub-agent
        out, _ = stop(tmp_path, monkeypatch, capsys, ["read_file", tool], conversationId=own, rootConversationId=own)
        assert out.get("decision") == "continue" and "edited files" in out["reason"], tool


def test_the_review_question_names_the_skills_this_agent_opened(tmp_path, monkeypatch, capsys):
    names = ["run_command"] * 14 + [("mcp_COUNCIL_council_read", {"path": "skills/a.md"})]
    out, asked = stop(tmp_path, monkeypatch, capsys, names, skills=["skills/a.md"])
    assert out["decision"] == "continue" and "council_skill" in out["reason"] and "skills/a.md" in out["reason"]
    assert asked[-1]["review"] is True and asked[-1]["read"] == ["skills/a.md"]


def test_work_the_stop_hook_asked_for_is_not_asked_again(tmp_path, monkeypatch, capsys):
    out, _ = stop(tmp_path, monkeypatch, capsys, ["mcp_COUNCIL_council_edit"], continuationActive=True)
    assert out == {}


@pytest.mark.parametrize("reason", ["USER_CANCELED", "ERROR", "MAX_INVOCATIONS"])
def test_a_turn_that_did_not_end_by_itself_is_left_alone(tmp_path, monkeypatch, capsys, reason):
    out, asked = stop(tmp_path, monkeypatch, capsys, ["mcp_COUNCIL_council_edit"], terminationReason=reason)
    assert out == {} and asked == []


def test_tool_calls_are_read_from_both_records(tmp_path):
    f = tmp_path / "mixed.jsonl"
    f.write_text("\n".join([
        json.dumps({"type": "assistant", "timestamp": "2026-01-01T00:00:00Z",
                    "message": {"content": [{"type": "tool_use", "name": "Edit", "input": {}}]}}),
        json.dumps({"step_index": 3, "created_at": "2026-01-01T00:00:10Z",
                    "tool_calls": [{"name": "mcp_COUNCIL_council_read", "args": {"path": "skills/b.md"}}, {"name": "edit_file"}]}),
        json.dumps({"step_index": 4, "tool_calls": "not a list"}),
        json.dumps(["tool_calls"]),
    ]) + "\n", encoding="utf-8")
    uses = hook.tool_uses(str(f))
    assert [(i, n) for i, n, _ in uses] == [(0, "Edit"), (1, "mcp_COUNCIL_council_read"), (1, "edit_file")]
    assert uses[1][2] - uses[0][2] == 10
    assert hook.read_paths(str(f), -1) == ["skills/b.md"] and hook.read_paths(str(f), 1) == []


# ---------- the hooks file ----------
@pytest.fixture
def home(tmp_path, monkeypatch):
    h = tmp_path / "home"
    for name in ("agent-a", "agent-b"):
        (h / "OpenBot" / "Agents" / name).mkdir(parents=True)
    monkeypatch.setattr(openbot, "reachable", lambda url: "9.9.9")
    token = h / "secrets" / "COUNCIL_TOKEN"
    token.parent.mkdir()
    token.write_text("t0k\n", encoding="utf-8")
    return h


def setup(home):
    said = []
    s = local.Setup(home / ".council", home=home, system="Linux", say=said.append)
    s.said = said
    return s


def connect(home, **more):
    s = setup(home)
    return s, openbot.connect(s, openbot.default_root(home), url="http://127.0.0.1:8765",
                              token_file=str(home / "secrets" / "COUNCIL_TOKEN"), **more)


def hooks_file(home, agent):
    return openbot.default_root(home) / agent / ".agents" / "hooks.json"


def test_connect_writes_antigravitys_hooks_beside_claudes_in_every_agent_folder(home):
    s, code = connect(home)
    assert code == 0
    for agent in ("agent-a", "agent-b"):
        ours = json.loads(hooks_file(home, agent).read_text(encoding="utf-8"))["council"]
        assert set(ours) == {"SessionStart", "PreInvocation", "Stop"}
        for handlers in ours.values():  # the flat form: a list of handlers, no matcher
            (h,) = handlers
            assert h["type"] == "command" and local.HOOK_MARK in h["command"] and h["timeout"] > 0
        assert (openbot.default_root(home) / agent / ".claude" / "settings.json").exists()
        assert openbot.agy_connected(s, openbot.default_root(home) / agent)


def test_connect_keeps_other_entries_of_the_hooks_file_and_refreshes_ours(home):
    f = hooks_file(home, "agent-a")
    f.parent.mkdir()
    f.write_text(json.dumps({"lint": {"PostToolUse": [{"matcher": "run_command", "hooks": [{"command": "./lint.sh"}]}]},
                             "council": {"SessionStart": [{"command": "old"}]}}), encoding="utf-8")
    connect(home)
    connect(home)
    data = json.loads(f.read_text(encoding="utf-8"))
    assert data["lint"]["PostToolUse"][0]["hooks"][0]["command"] == "./lint.sh"
    assert len(data["council"]["SessionStart"]) == 1 and data["council"]["SessionStart"][0]["command"] != "old"


def test_a_hooks_file_that_cannot_be_read_is_left_alone_and_said(home):
    f = hooks_file(home, "agent-a")
    f.parent.mkdir()
    f.write_text("{not json", encoding="utf-8")
    s, code = connect(home)
    assert code == 1 and f.read_text(encoding="utf-8") == "{not json"
    assert any("agent-a" in line and "hooks.json" in line for line in s.said)
    assert hooks_file(home, "agent-b").exists()


def test_disconnect_and_skip_take_out_only_our_entry(home):
    f = hooks_file(home, "agent-a")
    f.parent.mkdir()
    f.write_text(json.dumps({"lint": {"Stop": [{"command": "./x.sh"}]}}), encoding="utf-8")
    connect(home)
    s, code = connect(home, skip=["agent-b"])
    assert code == 0 and not hooks_file(home, "agent-b").exists()  # held nothing else: the file goes
    assert any("agent-b" in line and "hooks removed" in line for line in s.said)
    assert openbot.disconnect(setup(home), openbot.default_root(home)) == 0
    assert json.loads(f.read_text(encoding="utf-8")) == {"lint": {"Stop": [{"command": "./x.sh"}]}}


def test_status_says_when_an_agent_connected_earlier_has_no_antigravity_hooks(home):
    connect(home)
    hooks_file(home, "agent-b").unlink()
    s = setup(home)
    assert openbot.status(s, openbot.default_root(home)) == 0
    assert any("agent-b" in line and "Antigravity" in line for line in s.said)
    assert not any("agent-a" in line and "Antigravity" in line for line in s.said)
