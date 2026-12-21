import datetime as dt
import json

import pytest

from council import hook


@pytest.fixture(autouse=True)
def no_user_config(tmp_path, monkeypatch):
    """A developer's own config.json must not change the default review interval."""
    monkeypatch.setattr(hook, "CONFIG", tmp_path / "no-config.json")


def transcript(tmp_path, names, start=1000.0):          # same shape as _transcript in tests/test_council.py
    """``names`` entries are tool names, or (name, input) pairs for a call that carries an input."""
    f = tmp_path / "t.jsonl"
    lines = [json.dumps({"type": "user", "message": {"content": "hi"}})]
    for k, n in enumerate(names):
        n, args = n if isinstance(n, tuple) else (n, {})
        ts = dt.datetime.fromtimestamp(start + k * 10, dt.timezone.utc).isoformat().replace("+00:00", "Z")
        lines.append(json.dumps({"type": "assistant", "timestamp": ts,
                                 "message": {"content": [{"type": "tool_use", "name": n, "input": args}]}}))
    f.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return str(f)


INFO = lambda skills=(): (lambda sid, review=False, read=None: {"last_log": None, "skills": list(skills)})

def run(tmp_path, monkeypatch, capsys, names, info=INFO(), sid="s1"):
    monkeypatch.setattr(hook, "STATE", tmp_path / "state")
    hook.stop_check({"session_id": sid, "transcript_path": transcript(tmp_path, names)}, info)
    out = capsys.readouterr().out
    return json.loads(out)["reason"] if out else ""

def test_review_is_asked_after_fifteen_tool_calls_and_only_once(tmp_path, monkeypatch, capsys):
    assert run(tmp_path, monkeypatch, capsys, ["Read"] * 14) == ""
    reason = run(tmp_path, monkeypatch, capsys, ["Read"] * 15)
    assert "council_skill" in reason and "council_rule" in reason and "never" in reason
    assert all(field in reason for field in ("reuse", "necessity", "next_use", "benefit"))
    assert "session_id=s1" in reason
    assert run(tmp_path, monkeypatch, capsys, ["Read"] * 15) == ""           # same calls: not asked again
    assert run(tmp_path, monkeypatch, capsys, ["Read"] * 29) == ""           # 14 more: not yet
    assert "council_skill" in run(tmp_path, monkeypatch, capsys, ["Read"] * 30)

def test_review_names_the_skills_opened_and_joins_the_log_reminder(tmp_path, monkeypatch, capsys):
    reason = run(tmp_path, monkeypatch, capsys, ["Edit"] + ["Read"] * 15, INFO(["skills/beklet.md"]))
    assert "council_log" in reason and "council_skill_feedback" in reason and "skills/beklet.md" in reason
    assert "You opened these skills since the last review: skills/beklet.md. For each you have not reported on yet, " \
           "report with council_skill_feedback (name = its path) whether it helped." in reason


def test_review_without_a_skill_list_when_the_server_answer_has_none(tmp_path, monkeypatch, capsys):
    for answer in ({"last_log": None}, {"last_log": None, "skills": []}):
        info = lambda sid, review=False, read=None, a=answer: dict(a)
        reason = run(tmp_path, monkeypatch, capsys, ["Read"] * 15, info, sid="n" + str(len(answer)))
        assert "council_skill" in reason and "You opened" not in reason and "council_skill_feedback" not in reason


def test_review_names_only_skills_opened_since_the_previous_review(tmp_path, monkeypatch, capsys):
    sent = []
    def info(sid, review=False, read=None):
        sent.append(read)
        return {"last_log": None, "skills": list(read or [])}
    rd = lambda p: ("mcp__abc-123__council_read", {"path": p})
    first = [rd("skills/a.md")] + ["Read"] * 15
    reason = run(tmp_path, monkeypatch, capsys, first, info)
    assert "skills/a.md" in reason and sent[-1] == ["skills/a.md"]
    second = first + [rd("skills/b.md"), rd("skills/b.md")] + ["Read"] * 14
    reason = run(tmp_path, monkeypatch, capsys, second, info)
    assert "skills/b.md" in reason and "skills/a.md" not in reason and sent[-1] == ["skills/b.md"]


def test_opened_skills_are_counted_from_the_previous_review_not_from_a_learning_call(tmp_path, monkeypatch, capsys):
    sent = []
    info = lambda sid, review=False, read=None: sent.append(read) or {"last_log": None, "skills": list(read or [])}
    names = [("mcp__council__council_read", {"path": "skills/a.md"})] + ["Read"] * 5 \
        + ["mcp__council__council_skill_feedback"] + ["Read"] * 15
    run(tmp_path, monkeypatch, capsys, names, info)
    assert sent[-1] == ["skills/a.md"]       # the feedback call raised `reviewed`, but the read still counts


def test_a_log_reminder_between_does_not_drop_an_opened_skill_from_the_next_review(tmp_path, monkeypatch, capsys):
    sent = []
    info = lambda sid, review=False, read=None: sent.append(read) or {"last_log": None, "skills": list(read or [])}
    names = [("mcp__council__council_read", {"path": "skills/a.md"}), "mcp__council__council_rule", "Edit"]
    assert "council_log" in run(tmp_path, monkeypatch, capsys, names, info)          # log reminder only
    reason = run(tmp_path, monkeypatch, capsys, names + ["Read"] * 15, info)
    assert sent[-1] == ["skills/a.md"] and "skills/a.md" in reason


def test_read_paths_collects_council_read_inputs_under_any_server_prefix_and_skips_malformed(tmp_path):
    t = transcript(tmp_path, [
        ("mcp__council__council_read", {"path": "skills/a.md"}),
        ("mcp__0f3a-uuid__council_read", {"path": "projects/p/skills/b.md"}),
        ("council_read", {"path": "skills/a.md"}),                    # repeat
        ("mcp__council__council_read", {"path": 7}),
        ("mcp__council__council_read", {}),
        ("mcp__council__council_list", {"path": "skills/c.md"}),      # another tool
        ("Read", {"path": "skills/d.md"}),
        ("mcp__council__council_read", {"path": "skills/e.md"}),
    ])
    assert hook.read_paths(t, -1) == ["skills/a.md", "projects/p/skills/b.md", "skills/e.md"]
    assert hook.read_paths(t, 7) == ["skills/e.md"]
    assert hook.read_paths(str(tmp_path / "missing.jsonl"), -1) == []

def test_learning_by_itself_counts_as_a_review(tmp_path, monkeypatch, capsys):
    names = ["Read"] * 15 + ["mcp__council__council_skill"] + ["Read"] * 5
    assert run(tmp_path, monkeypatch, capsys, names) == ""

def test_review_can_be_turned_off_and_is_told_to_the_server(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(hook, "load_config", lambda: {"review_every": 0})
    assert run(tmp_path, monkeypatch, capsys, ["Read"] * 40) == ""
    monkeypatch.setattr(hook, "load_config", lambda: {})
    asked = []
    info = lambda sid, review=False, read=None: asked.append(review) or {"last_log": None, "skills": []}
    run(tmp_path, monkeypatch, capsys, ["Read"] * 15, info, sid="s9")
    assert asked[-1] is True

def test_no_review_when_the_server_does_not_answer_and_it_is_asked_later(tmp_path, monkeypatch, capsys):
    down = lambda sid, review=False, read=None: {}
    assert run(tmp_path, monkeypatch, capsys, ["Read"] * 15, down) == ""
    assert "council_skill" in run(tmp_path, monkeypatch, capsys, ["Read"] * 15)    # not consumed

def test_log_reminder_still_fires_alone_when_the_server_is_down(tmp_path, monkeypatch, capsys):
    asked = []
    down = lambda sid, review=False, read=None: asked.append(review) or {}
    reason = run(tmp_path, monkeypatch, capsys, ["Edit"] + ["Read"] * 5, down)
    assert "council_log" in reason and "council_skill" not in reason
    assert asked == [False]

def test_server_session_is_empty_not_an_error_when_unreachable(tmp_path, monkeypatch):
    assert hook.server_session("s1") == {}                                          # no config file
    cfg = tmp_path / "config.json"
    cfg.write_text(json.dumps({"url": "http://127.0.0.1:9", "token": "t"}))        # nothing listens
    monkeypatch.setattr(hook, "CONFIG", cfg)
    assert hook.server_session("s1", review=True) == {}


def test_server_session_sends_read_only_when_given(tmp_path, monkeypatch):
    cfg = tmp_path / "config.json"
    cfg.write_text(json.dumps({"url": "http://x", "token": "t"}))
    monkeypatch.setattr(hook, "CONFIG", cfg)
    sent = []

    class R:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self): return json.dumps({"last_log": None, "skills": ["skills/a.md"]}).encode()

    monkeypatch.setattr(hook.urllib.request, "urlopen", lambda req, **k: sent.append(json.loads(req.data)) or R())
    assert hook.server_session("s1")["skills"] == ["skills/a.md"]
    hook.server_session("s1", review=True, read=["skills/a.md"])
    assert "read" not in sent[0] and sent[1]["read"] == ["skills/a.md"]


# ---------- the line the user is shown after a save ----------

LINE = '◉ COUNCIL · Beceri öğrenildi · Servisi yeniden kurarken beklet · aday · "geri al" yazarsanız geri alınır'
ANSWER = {"path": "skills/x.md", "sha": "abc", "status": "candidate", "display": LINE, "notice": "..."}
SAVE = {"hook_event_name": "PostToolUse", "session_id": "s1", "tool_name": "mcp__council__council_skill",
        "tool_input": {"name": "x"}, "tool_response": ANSWER}


def shown(capsys, event, **how):
    hook.learning_notice(event, **how)
    out = capsys.readouterr().out
    return json.loads(out) if out.strip() else {}


@pytest.mark.parametrize("answer", [
    ANSWER,                                                             # the object itself
    json.dumps(ANSWER, ensure_ascii=False),                             # its JSON text
    [{"type": "text", "text": json.dumps(ANSWER, ensure_ascii=False)}],  # content blocks holding that text
    {"content": [{"type": "text", "text": json.dumps(ANSWER)}], "structuredContent": ANSWER},
    {"result": ANSWER},
])
def test_the_hook_shows_the_memorys_line_however_the_answer_is_handed_over(capsys, answer):
    out = shown(capsys, {**SAVE, "tool_response": answer}, mode="hook", host=False)
    assert out["systemMessage"] == LINE
    told = out["hookSpecificOutput"]
    assert told["hookEventName"] == "PostToolUse" and told["additionalContext"].endswith(LINE)
    assert "do not write it" in told["additionalContext"]


@pytest.mark.parametrize("tool", ["mcp__council__council_rule", "mcp__0a1b2c3d-0000-4000-8000-000000000000__council_unlearn"])
def test_a_rule_and_an_undo_are_shown_too_under_any_server_name(capsys, tool):
    assert shown(capsys, {**SAVE, "tool_name": tool}, mode="hook", host=False)["systemMessage"] == LINE


def test_by_default_the_agent_writes_the_line_and_the_hook_says_nothing(capsys, tmp_path, monkeypatch):
    assert shown(capsys, SAVE, host=False) == {}                       # no config: "reply"
    cfg = tmp_path / "config.json"
    monkeypatch.setattr(hook, "CONFIG", cfg)
    cfg.write_text(json.dumps({"notice": "reply"}), encoding="utf-8")
    assert shown(capsys, SAVE, host=False) == {}
    cfg.write_text(json.dumps({"notice": "hook"}), encoding="utf-8")
    assert shown(capsys, SAVE, host=False)["systemMessage"] == LINE


def test_a_session_a_host_app_runs_keeps_the_line_in_the_reply(capsys, monkeypatch):
    assert shown(capsys, SAVE, mode="hook", host=True) == {}
    monkeypatch.setenv(hook.HOST_ENV, "1")
    assert shown(capsys, SAVE, mode="hook") == {}


@pytest.mark.parametrize("event", [
    {**SAVE, "tool_name": "mcp__council__council_search"},              # another tool of the memory
    {**SAVE, "tool_name": "Bash"},
    {**SAVE, "tool_response": {"error": "refused: looks like a secret"}},  # the save failed: nothing to show
    {**SAVE, "tool_response": "Error: connection closed"},
    {**SAVE, "tool_response": None},
    {**SAVE, "tool_response": {**ANSWER, "display": "one\ntwo"}},        # not the memory's one line
    {**SAVE, "tool_response": {**ANSWER, "display": "x" * 500}},
])
def test_nothing_is_shown_for_another_tool_a_failed_save_or_a_line_that_is_not_one(capsys, event):
    assert shown(capsys, event, mode="hook", host=False) == {}


def test_main_answers_a_save_and_never_fails_over_it(capsys, tmp_path, monkeypatch):
    import io, sys, types
    cfg = tmp_path / "config.json"
    cfg.write_text(json.dumps({"notice": "hook"}), encoding="utf-8")
    monkeypatch.setattr(hook, "CONFIG", cfg)
    monkeypatch.delenv(hook.HOST_ENV, raising=False)
    feed = lambda event: monkeypatch.setattr(sys, "stdin", types.SimpleNamespace(buffer=io.BytesIO(json.dumps(event).encode())))
    feed(SAVE)
    assert hook.main() == 0 and json.loads(capsys.readouterr().out)["systemMessage"] == LINE
    monkeypatch.setattr(hook, "display_of", lambda answer: 1 / 0)
    feed(SAVE)
    assert hook.main() == 0 and capsys.readouterr().out == ""


def test_the_review_question_asks_for_the_memorys_line_not_for_words_of_the_agents():
    text = hook.review_question("s1", [])
    assert "`display`" in text and "exactly as they are" in text and "one line telling the user" not in text
