"""The hook's two transfer triggers and the caller's name: the first Stop of a session carries its record on the
request the Stop makes anyway, session start begins a background catch-up once the context is out, and the
session-start request names the assistant that asks (`council/hook.py`)."""

import io
import json
from pathlib import Path

import pytest
from claude_sessions import human, said, write_session

from council import hook, transfer

SID = "1a2b3c4d-0000-4000-8000-00000000abcd"
HANDLED = {"saved": 1, "same": 0, "rejected": 0, "total": 1}


@pytest.fixture
def home_session():
    """A Stop event of a session the owner started in Claude Code, in the fake home."""
    path = write_session(Path.home(), SID, [human("Sitenin sürümü kaç?"), said("1.4.2")])
    return {"hook_event_name": "Stop", "session_id": SID, "transcript_path": str(path)}


@pytest.fixture
def calls():
    """The keyword arguments of every request ``stop_check`` made to the memory."""
    return []


def asking(calls, answer):
    """A memory that answers ``answer`` and remembers what it was asked; three positional-style arguments as
    ``server_session`` takes them, ``history`` only when given."""

    def session_info(sid, review=False, read=None, **more):
        calls.append(more)
        return dict(answer)

    return session_info


def env():
    return hook.history_env(say=lambda *_: None)


def state():
    return json.loads((hook.STATE / "history.json").read_text(encoding="utf-8"))


def stop(event, session_info, history="env", reply=None):
    said_back = []
    hook.stop_check(event, session_info=session_info, reply=reply or said_back.append,
                    history=env() if history == "env" else history)
    return said_back


def test_the_first_stop_of_a_session_carries_its_record(home_session, calls):
    stop(home_session, asking(calls, {"last_log": None, "skills": [], "history": HANDLED}))
    (first,) = calls
    record = first["history"]
    assert record["id"] == SID and record["first_request"] == "Sitenin sürümü kaç?"
    assert state()["sessions"][SID]["record"] == record
    stop(home_session, asking(calls, {"last_log": None, "skills": [], "history": HANDLED}))
    assert calls[1] == {}  # sent already: no history argument


def test_a_stop_without_news_makes_the_same_single_request(home_session, calls):
    stop(home_session, asking(calls, {"last_log": None, "skills": [], "history": HANDLED}))
    assert len(calls) == 1 and "history" in calls[0]
    calls.clear()
    stop(home_session, asking(calls, {"last_log": None, "skills": []}))
    assert len(calls) == 1 and calls[0] == {}
    calls.clear()
    stop(home_session, asking(calls, {"last_log": None, "skills": []}), history=None)  # no transfer at all
    assert len(calls) == 1 and calls[0] == {}


def test_an_old_memorys_answer_stops_the_asking(home_session, monkeypatch):
    calls = []
    stop(home_session, asking(calls, {"last_log": None, "skills": [], "history": None}))  # as server_session gives it
    assert "history" in calls[0]
    assert state()["unsupported"] > 0 and state()["sessions"] == {}
    reads = []
    monkeypatch.setattr(transfer, "read_session", lambda *a, **k: reads.append(a) or pytest.fail("read again"))
    stop(home_session, asking(calls, {"last_log": None, "skills": []}))
    assert calls[1] == {} and reads == []


def test_an_unreachable_memory_marks_nothing(home_session, calls):
    stop(home_session, asking(calls, {}))  # server_session's answer when the memory could not be asked
    assert "history" in calls[0]
    assert not (hook.STATE / "history.json").exists()
    stop(home_session, asking(calls, {"last_log": None, "skills": [], "history": HANDLED}))
    assert calls[1]["history"]["id"] == SID  # tried again at the next Stop


def test_stop_hook_active_sends_nothing(home_session, calls):
    stop(dict(home_session, stop_hook_active=True), asking(calls, {"history": HANDLED}))
    assert calls == []
    assert not (hook.STATE / "history.json").exists()


def test_the_record_rides_on_the_request_server_session_makes(home_session, monkeypatch):
    hook.CONFIG.parent.mkdir(parents=True, exist_ok=True)
    hook.CONFIG.write_text(json.dumps({"url": "http://x", "token": "t"}))
    sent = []

    class Answer:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self): return json.dumps({"last_log": None, "skills": [], "history": HANDLED}).encode()

    monkeypatch.setattr(hook.urllib.request, "urlopen", lambda req, **k: sent.append(json.loads(req.data)) or Answer())
    record = transfer.pending(home_session, env())
    assert hook.server_session(SID, history=record)["history"] == HANDLED
    assert hook.server_session(SID)["history"] == HANDLED
    assert sent[0]["history"] == [record] and "history" not in sent[1]

    class Old(Answer):
        def read(self): return json.dumps({"last_log": None, "skills": []}).encode()

    monkeypatch.setattr(hook.urllib.request, "urlopen", lambda req, **k: Old())
    assert hook.server_session(SID, history=record) == {"last_log": None, "skills": [], "history": None}


def test_antigravity_never_sends_a_record(monkeypatch, capsys):
    path = write_session(Path.home(), SID, [human("Sitenin sürümü kaç?")])  # where pending would find it
    calls = []
    monkeypatch.setattr(hook, "server_session", asking(calls, {"last_log": None, "skills": []}))
    ev = {"hookEventName": "Stop", "conversationId": SID, "rootConversationId": SID, "transcriptPath": str(path)}
    monkeypatch.setattr(hook.sys, "stdin", io.TextIOWrapper(io.BytesIO(json.dumps(ev).encode()), encoding="utf-8"))
    assert hook.main() == 0
    assert calls == [{}]
    assert json.loads(capsys.readouterr().out) == {}


def test_main_gives_a_claude_code_stop_the_transfer(home_session, monkeypatch, capsys):
    hook.CONFIG.parent.mkdir(parents=True, exist_ok=True)
    hook.CONFIG.write_text(json.dumps({"url": "http://x", "token": "t"}))
    sent = []

    class Answer:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self): return json.dumps({"last_log": None, "skills": [], "history": HANDLED}).encode()

    monkeypatch.setattr(hook.urllib.request, "urlopen", lambda req, **k: sent.append(json.loads(req.data)) or Answer())
    monkeypatch.setattr(hook.sys, "stdin",
                        io.TextIOWrapper(io.BytesIO(json.dumps(home_session).encode()), encoding="utf-8"))
    assert hook.main() == 0
    (request,) = sent
    assert request["history"][0]["id"] == SID and capsys.readouterr().out == ""
    assert state()["sessions"][SID]["record"] == request["history"][0]


def test_a_failing_transfer_never_fails_the_stop(monkeypatch):
    path = write_session(Path.home(), SID, [human("Siteyi güncelle"), said("Tamam", tools=["Edit"])])
    event = {"hook_event_name": "Stop", "session_id": SID, "transcript_path": str(path)}
    calls = []

    def broken(*a, **k):
        raise RuntimeError("boom")

    real_pending = transfer.pending
    monkeypatch.setattr(transfer, "pending", broken)
    reminders = stop(event, asking(calls, {"last_log": None, "skills": []}))
    assert calls == [{}] and len(reminders) == 1 and "council_log" in reminders[0]

    monkeypatch.setattr(transfer, "pending", real_pending)
    monkeypatch.setattr(transfer, "mark_sent", broken)
    (hook.STATE / f"{SID[:16]}.json").unlink()  # the reminder is given once: forget it was
    reminders = stop(event, asking(calls, {"last_log": None, "skills": [], "history": HANDLED}))
    assert "history" in calls[1] and len(reminders) == 1 and "council_log" in reminders[0]


class Stdout(io.StringIO):
    """Standard output that says when it was written to and when flushed."""

    def __init__(self, events):
        super().__init__()
        self.events = events

    def write(self, text):
        self.events.append(("write", text))
        return super().write(text)

    def flush(self):
        self.events.append(("flush", None))


def test_session_start_starts_the_catch_up_after_the_context(monkeypatch):
    monkeypatch.setattr(hook, "load_config", lambda: {"url": "http://x", "token": "t", "delegation": "off"})
    monkeypatch.setattr(hook, "fetch", lambda cfg, payload, timeout=8.0: "NOTES")
    events = []
    monkeypatch.setattr(transfer, "detached", lambda argv: events.append(("spawn", argv)))
    monkeypatch.setattr(hook.sys, "stdout", Stdout(events))

    def start():
        ev = {"hook_event_name": "SessionStart", "session_id": SID, "source": "startup"}
        monkeypatch.setattr(hook.sys, "stdin", io.TextIOWrapper(io.BytesIO(json.dumps(ev).encode()), encoding="utf-8"))
        assert hook.main() == 0

    start()
    kinds = [kind for kind, _ in events]
    assert kinds.count("spawn") == 1
    spawned = kinds.index("spawn")
    assert "flush" in kinds[:spawned]
    written = "".join(text for kind, text in events[:spawned] if kind == "write")
    assert "NOTES" in json.loads(written)["hookSpecificOutput"]["additionalContext"]
    assert events[spawned][1][-3:] == ["sessions", "sync", "--quiet"]

    def broken(*a, **k):
        raise RuntimeError("boom")

    events.clear()
    monkeypatch.setattr(transfer, "catch_up", broken)
    start()
    written = "".join(text for kind, text in events if kind == "write")
    assert "NOTES" in json.loads(written)["hookSpecificOutput"]["additionalContext"]
    assert "spawn" not in [kind for kind, _ in events]


def test_a_worker_reaches_neither_trigger(home_session, monkeypatch, capsys):
    monkeypatch.setenv(hook.WORKER_ENV, "1")
    seen = []
    monkeypatch.setattr(transfer, "pending", lambda *a, **k: seen.append("pending"))
    monkeypatch.setattr(transfer, "catch_up", lambda *a, **k: seen.append("catch_up"))
    for ev in (home_session, {"hook_event_name": "SessionStart", "session_id": SID}):
        monkeypatch.setattr(hook.sys, "stdin", io.TextIOWrapper(io.BytesIO(json.dumps(ev).encode()), encoding="utf-8"))
        assert hook.main() == 0
    assert seen == [] and capsys.readouterr().out == ""


def test_the_start_request_names_the_caller(monkeypatch, capsys):
    monkeypatch.setattr(hook, "load_config", lambda: {"url": "http://x", "token": "t", "delegation": "off"})
    asked = []
    monkeypatch.setattr(hook, "fetch", lambda cfg, payload, timeout=8.0: asked.append(payload) or "NOTES")
    hook.context_for("SessionStart", SID, "")
    hook.context_for("UserPromptSubmit", SID, "havuz vardiyası ne zaman")
    assert asked[0] == {"mode": "start", "session_id": SID, "app": "claude-code"}
    assert "app" not in asked[1]  # only the start request names the caller
    monkeypatch.setenv(hook.HOST_ENV, "1")
    hook.context_for("SessionStart", SID, "")
    assert asked[2]["app"] == "openbot"
    hook.antigravity({"hookEventName": "SessionStart", "conversationId": SID})
    assert asked[3]["app"] == "antigravity"
    capsys.readouterr()


def test_the_new_section_is_cut_as_a_section():
    text = "[Core · core.md]\nad\n[Other assistants' sessions · history/2026-12.md]\n- one\n"
    parts = hook.sections(text)
    assert parts[-1].startswith("[Other assistants' sessions · history/2026-12.md]")
    assert hook.SECTION.search("[Other assistants' sessions · history/2026-12.md]")
