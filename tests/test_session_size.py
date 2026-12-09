"""The hook tells the agent when a session has grown large, and when it comes back to it cold."""
import io
import json
import sys

import pytest

from council import hook

NOW = 1_800_000_000.0
BIG, WARM, COLD = hook.BIG_SESSION, hook.WARM_FROM, hook.COLD_FROM


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setattr(hook, "CONFIG", tmp_path / "no-config.json")
    monkeypatch.setattr(hook, "STATE", tmp_path / "state")


def stamp(seconds_ago):
    import datetime as dt
    return dt.datetime.fromtimestamp(NOW - seconds_ago, dt.timezone.utc).isoformat().replace("+00:00", "Z")


def reply(read=0, written=0, fresh=0, ago=60, **extra):
    usage = {"input_tokens": fresh, "cache_read_input_tokens": read, "cache_creation_input_tokens": written,
             "output_tokens": 500}
    return {"type": "assistant", "timestamp": stamp(ago), "message": {"model": "claude-opus-5-5", "usage": usage}, **extra}


def record(tmp_path, lines, name="t.jsonl"):
    f = tmp_path / name
    f.write_text("\n".join(json.dumps(x) if isinstance(x, dict) else x for x in lines) + "\n", encoding="utf-8")
    return str(f)


def event(path, sid="s1"):
    return {"hook_event_name": "UserPromptSubmit", "session_id": sid, "transcript_path": path, "prompt": "devam"}


def test_last_turn_adds_up_the_context_of_the_last_main_reply(tmp_path):
    path = record(tmp_path, [reply(read=10, written=5, fresh=1, ago=900), {"type": "user"},
                             reply(read=100_000, written=20_000, fresh=3, ago=120)])
    assert hook.last_turn(path) == (120_003, NOW - 120)


def test_last_turn_skips_sub_agents_empty_usage_and_broken_lines(tmp_path):
    path = record(tmp_path, [reply(read=7000, ago=300), reply(read=900_000, isSidechain=True), reply(),
                             {"type": "assistant", "message": {"model": "<synthetic>", "usage": {"input_tokens": 0}}},
                             '{"type": "assistant", "message": {"usage": {"input_tok'])
    assert hook.last_turn(path) == (7000, NOW - 300)
    assert hook.last_turn(str(tmp_path / "missing.jsonl")) is None
    assert hook.last_turn(record(tmp_path, [{"type": "user"}], "u.jsonl")) is None


def test_a_session_below_the_thresholds_gets_no_note(tmp_path):
    path = record(tmp_path, [reply(read=WARM - 1, ago=600)])                   # warm, large, but not large enough
    assert hook.session_note(event(path), now=NOW) == ""
    path = record(tmp_path, [reply(read=COLD - 1, ago=10 * 3600)])             # cold, below the cold threshold
    assert hook.session_note(event(path), now=NOW) == ""


def test_a_large_warm_session_is_told_once_and_again_at_the_next_step(tmp_path):
    path = record(tmp_path, [reply(read=WARM + 10, ago=600)])
    note = hook.session_note(event(path), now=NOW)
    assert note.startswith("[Session size]") and "300 thousand tokens" in note and "idle" not in note
    assert "council_session" in note and "new session" in note and "cost, not" in note
    assert hook.session_note(event(path), now=NOW) == ""                       # said once
    path = record(tmp_path, [reply(read=WARM + BIG - 5, ago=600)])
    assert hook.session_note(event(path), now=NOW) == ""                       # still the same step
    path = record(tmp_path, [reply(read=WARM + BIG + 5, ago=600)])
    assert "450 thousand tokens" in hook.session_note(event(path), now=NOW)    # the next step
    assert hook.session_note(event(path, sid="s2"), now=NOW) != ""             # another session has its own count


def test_a_warm_note_waits_for_a_pause_in_the_work(tmp_path):
    path = record(tmp_path, [reply(read=WARM + 10, ago=hook.SETTLED - 1)])
    assert hook.session_note(event(path), now=NOW) == ""                       # in the middle of a run of work
    path = record(tmp_path, [reply(read=WARM + 10, ago=hook.SETTLED)])
    assert hook.session_note(event(path), now=NOW) != ""                       # held back, not dropped


def test_a_cold_return_to_a_large_session_is_always_told(tmp_path):
    path = record(tmp_path, [reply(read=COLD + 10, ago=hook.COLD_AFTER - 1)])
    assert hook.session_note(event(path), now=NOW) == ""                       # warm: below the warm threshold
    path = record(tmp_path, [reply(read=COLD + 10, ago=3 * 3600)])
    for _ in range(2):                                                         # every cold return, not once
        note = hook.session_note(event(path), now=NOW)
        assert "idle for 3 hours" in note and "re-writes" in note and "cost, not" in note


def test_a_cold_note_counts_for_the_step_it_was_given_at(tmp_path):
    path = record(tmp_path, [reply(read=WARM + 10, ago=3 * 3600)])
    assert hook.session_note(event(path), now=NOW) != ""
    path = record(tmp_path, [reply(read=WARM + 20, ago=600)])
    assert hook.session_note(event(path), now=NOW) == ""                       # the same step, already said


def test_the_note_can_be_switched_off_and_never_raises(tmp_path, monkeypatch):
    path = record(tmp_path, [reply(read=WARM + 10, ago=600)])
    assert hook.session_note({"hook_event_name": "UserPromptSubmit", "session_id": "s1"}, now=NOW) == ""
    assert hook.session_note({"session_id": "s1", "transcript_path": 7}, now=NOW) == ""
    cfg = tmp_path / "c.json"
    cfg.write_text(json.dumps({"session_note": "off"}))
    monkeypatch.setattr(hook, "CONFIG", cfg)
    assert hook.session_note(event(path), now=NOW) == ""
    cfg.write_text("{}")
    assert hook.session_note(event(path), now=NOW) != ""


def run_main(monkeypatch, capsys, ev, fetched="[COUNCIL · notes relevant to this message]\n- a.md\nx"):
    monkeypatch.setattr(hook, "load_config", lambda: {"url": "http://x", "token": "t"})
    monkeypatch.setattr(hook, "fetch", lambda cfg, payload, timeout=8.0: fetched)
    monkeypatch.setattr(hook.time, "time", lambda: NOW)
    monkeypatch.setattr(sys, "stdin", type("S", (), {"buffer": io.BytesIO(json.dumps(ev).encode("utf-8"))})())
    assert hook.main() == 0
    out = capsys.readouterr().out
    return json.loads(out)["hookSpecificOutput"]["additionalContext"] if out.strip() else ""


def test_the_note_comes_with_the_message_context_and_not_with_machine_events(tmp_path, monkeypatch, capsys):
    path = record(tmp_path, [reply(read=WARM + 10, ago=2 * 3600)])
    context = run_main(monkeypatch, capsys, event(path))
    assert "notes relevant to this message" in context and "[Session size]" in context
    machine = {**event(path), "prompt": "<task-notification>done</task-notification>"}
    assert "[Session size]" not in run_main(monkeypatch, capsys, machine)
    behind = {**event(path), "prompt": "<system-reminder>a session ended</system-reminder>\n"
                                       "<side-sessions-event>nothing is working now</side-sessions-event>"}
    assert "[Session size]" not in run_main(monkeypatch, capsys, behind)
    start = {"hook_event_name": "SessionStart", "session_id": "s1", "transcript_path": path}
    assert "[Session size]" not in run_main(monkeypatch, capsys, start)


def test_a_failing_note_never_costs_the_message_its_context(tmp_path, monkeypatch, capsys):
    path = record(tmp_path, [reply(read=WARM + 10, ago=600)])
    monkeypatch.setattr(hook, "last_turn", lambda p: 1 / 0)
    assert "notes relevant to this message" in run_main(monkeypatch, capsys, event(path))


def test_the_note_is_a_section_of_its_own_when_the_context_is_cut_into_pieces():
    assert hook.SECTION.search("x\n[Session size] This session")
