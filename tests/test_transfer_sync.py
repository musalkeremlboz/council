"""Sending session records to the memory: local state, the bulk run, the catch-up starter, the Stop hook's cheap
check and the `sessions` command line (`council/transfer.py`, `council/hook.py`)."""

import io
import json
import os
import sys
import threading
import urllib.error

import pytest
from claude_sessions import agent_sent, human, titled, write_session

from council import hook, transfer

FINAL = transfer.FINAL_AFTER + 1
DETACHED = transfer.detached  # the real starter: tests/conftest.py puts a stand-in in its place for every test


@pytest.fixture
def posted():
    return []


@pytest.fixture
def env(tmp_path, posted):
    """An Env on ``tmp_path`` whose memory takes every record and remembers each request."""
    held = set()

    def post(records):
        posted.append([dict(r) for r in records])
        held.update(r["id"] for r in records)
        return {"saved": len(records), "same": 0, "rejected": 0, "total": len(held)}

    switched = []
    return transfer.Env(home=tmp_path / "home", state=tmp_path / "state", hook=tmp_path / "hook.py", enabled=True,
                        post=post, set_enabled=switched.append, say=lambda *_: None)


def owner(env, sid, text="Sitenin sürümü kaç?", **extra):
    return write_session(env.home, sid, [human(text, **extra)])


def state_of(env):
    return json.loads((env.state / "history.json").read_text(encoding="utf-8"))


def later(path, seconds=10):
    return path.stat().st_mtime + seconds


def test_a_bulk_run_sends_each_owner_session_once(env, posted):
    paths = [owner(env, f"aaaaaaa{i}-1111") for i in range(3)]
    write_session(env.home, "bbbbbbbb-2222", [agent_sent("Do the task in the brief")])
    now = later(paths[-1])
    result = transfer.sync(env, now=now)
    assert len(posted) == 1 and sorted(r["id"] for r in posted[0]) == [f"aaaaaaa{i}-1111" for i in range(3)]
    assert result == {"found": 3, "changed": 3, "sent": 3, "total": 3, "problem": None}
    assert set(state_of(env)["sessions"]) == {f"aaaaaaa{i}-1111" for i in range(3)} | {"bbbbbbbb-2222"}
    assert state_of(env)["sessions"]["bbbbbbbb-2222"]["record"] is None
    again = transfer.sync(env, now=now)
    assert len(posted) == 1 and again["changed"] == 0 and again["found"] == 3


def test_a_changed_title_is_sent_again(env, posted):
    path = owner(env, "aaaaaaaa-1111")
    transfer.sync(env, now=later(path))
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(titled("ORNEK · Site sürümü")) + "\n")
    os.utime(path, (path.stat().st_atime, path.stat().st_mtime + 5))
    transfer.sync(env, now=later(path))
    assert len(posted) == 2 and posted[1][0]["title"] == "ORNEK · Site sürümü"


def test_a_session_is_finished_on_a_later_run(env, posted):
    path = write_session(env.home, "aaaaaaaa-1111", [human("Bir"), human("İki")])
    transfer.sync(env, now=later(path))
    assert posted[0][0]["ended"] is None and posted[0][0]["requests"] is None
    transfer.sync(env, now=later(path, FINAL))
    assert len(posted) == 2 and posted[1][0]["ended"] and posted[1][0]["requests"] == 2
    transfer.sync(env, now=later(path, FINAL + 100))  # final and unchanged: not read, not sent
    assert len(posted) == 2


def test_more_than_200_go_in_batches(env, posted):
    for i in range(450):
        path = owner(env, f"s{i:07d}-0000")
    result = transfer.sync(env, now=later(path))
    assert [len(b) for b in posted] == [200, 200, 50]
    assert result["sent"] == 450 and result["total"] == 450
    assert len({r["id"] for b in posted for r in b}) == 450


def test_an_unreachable_memory_marks_nothing(env, posted):
    path = owner(env, "aaaaaaaa-1111")
    owner(env, "aaaaaaab-1111")
    down = env._replace(post=lambda records: None)
    result = transfer.sync(down, now=later(path))
    assert result["problem"] and result["sent"] == 0
    transfer.sync(env, now=later(path))
    assert len(posted) == 1 and len(posted[0]) == 2  # everything goes again


def test_an_old_memory_is_asked_once_a_day(env):
    path = owner(env, "aaaaaaaa-1111")
    old = env._replace(post=lambda records: {"unsupported": True})
    now = later(path)
    assert transfer.sync(old, now=now)["problem"]
    assert state_of(env)["unsupported"] == now
    started = []
    assert transfer.catch_up(old, spawn=started.append, now=now) is False
    assert transfer.catch_up(old, spawn=started.append, now=now + 700) is False  # still within the day
    assert transfer.catch_up(old, spawn=started.append, now=now + 86401) is True
    assert len(started) == 1
    assert "aaaaaaaa-1111" not in state_of(env)["sessions"]  # not marked as sent


def test_a_dry_run_sends_and_marks_nothing(env, posted):
    said = []
    path = owner(env, "aaaaaaaa-1111", text="Sitenin sürümü kaç?")
    result = transfer.sync(env._replace(say=said.append), dry_run=True, now=later(path))
    assert posted == [] and not (env.state / "history.json").exists()
    assert result["changed"] == 1 and result["sent"] == 0
    assert any("Claude Code" in line and "aaaaaaaa" in line and "Sitenin sürümü kaç?" in line for line in said)


def test_switched_off_nothing_runs(env, posted, capsys):
    path = owner(env, "aaaaaaaa-1111")
    off = env._replace(enabled=False, say=print)
    transfer.sync(off, now=later(path))
    assert transfer.catch_up(off, spawn=lambda argv: pytest.fail("started"), now=later(path)) is False
    assert transfer.pending({"transcript_path": str(path), "session_id": "aaaaaaaa-1111"}, off) is None
    assert transfer.cli(["sync"], off) == 0
    assert "off" in capsys.readouterr().out
    assert posted == []


def test_catch_up_starts_one_background_run_per_ten_minutes(env):
    started = []
    assert transfer.catch_up(env, spawn=started.append, now=1_000_000.0) is True
    assert transfer.catch_up(env, spawn=started.append, now=1_000_030.0) is False
    assert len(started) == 1
    argv = started[0]
    assert argv[0] == sys.executable and argv[1] == str(env.hook) and argv[-3:] == ["sessions", "sync", "--quiet"]
    assert state_of(env)["synced"] == 1_000_000.0  # stored before the run is started
    assert transfer.catch_up(env, spawn=started.append, now=1_000_601.0) is True


def test_the_background_run_is_detached_without_a_window(monkeypatch):
    import subprocess

    seen = []
    monkeypatch.setattr(subprocess, "Popen", lambda argv, **kw: seen.append((argv, kw)))
    DETACHED(["python3", "hook.py", "sessions", "sync", "--quiet"])
    argv, kw = seen[0]
    assert kw["stdin"] == kw["stdout"] == kw["stderr"] == subprocess.DEVNULL
    assert kw.get("start_new_session") is True if os.name != "nt" else kw["creationflags"]


def test_pending_reads_the_whole_file_only_when_it_must(env, monkeypatch):
    reads = []
    real = transfer.read_session
    monkeypatch.setattr(transfer, "read_session", lambda *a, **k: reads.append(a[0]) or real(*a, **k))
    path = write_session(env.home, "aaaaaaaa-1111", [human("Sitenin sürümü kaç?"), titled("Eski başlık")])
    event = {"session_id": "aaaaaaaa-1111", "transcript_path": str(path)}
    record = transfer.pending(event, env)
    assert record["title"] == "Eski başlık" and len(reads) == 1
    transfer.mark_sent(record, env)
    assert transfer.pending(event, env) is None and len(reads) == 1
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(titled("Yeni başlık password=hunter22")) + "\n")
    renamed = transfer.pending(event, env)
    assert len(reads) == 1
    assert renamed["title"] == "Yeni başlık password=[hidden]"
    assert {k: v for k, v in renamed.items() if k != "title"} == {k: v for k, v in record.items() if k != "title"}
    transfer.mark_sent(renamed, env)
    assert transfer.pending(event, env) is None

    monkeypatch.setattr(transfer, "PENDING_MAX_BYTES", 100)
    big = write_session(env.home, "cccccccc-3333", [human("x" * 200)])
    assert transfer.pending({"session_id": "cccccccc-3333", "transcript_path": str(big)}, env) is None
    assert len(reads) == 1


def test_pending_reads_a_session_without_a_record_once(env, posted, monkeypatch):
    reads = []
    real = transfer.read_session
    monkeypatch.setattr(transfer, "read_session", lambda *a, **k: reads.append(a[0]) or real(*a, **k))
    path = write_session(env.home, "bbbbbbbb-2222", [agent_sent("Do the task in the brief")])
    event = {"session_id": "bbbbbbbb-2222", "transcript_path": str(path)}
    assert transfer.pending(event, env) is None and len(reads) == 1
    entry = state_of(env)["sessions"]["bbbbbbbb-2222"]
    assert entry["record"] is None and entry["sig"] == "" and entry["size"] == path.stat().st_size
    assert transfer.pending(event, env) is None and len(reads) == 1  # the second Stop reads nothing
    with path.open("a", encoding="utf-8") as f:  # the owner types into it after all
        f.write(json.dumps(dict(human("Bunu da ekle"), sessionId="bbbbbbbb-2222", cwd=str(env.home))) + "\n")
    transfer.sync(env, now=later(path))
    assert [r["id"] for r in posted[0]] == ["bbbbbbbb-2222"] and posted[0][0]["first_request"] == "Bunu da ekle"


def test_mark_sent_without_an_answer_marks_the_memory_old(env):
    path = owner(env, "aaaaaaaa-1111")
    record = transfer.pending({"transcript_path": str(path)}, env)
    transfer.mark_sent(record, env, answered=False)
    assert state_of(env)["sessions"] == {} and state_of(env)["unsupported"] > 0
    assert transfer.pending({"transcript_path": str(path)}, env) is None  # asked again a day later


def test_pending_ignores_a_transcript_that_is_not_claude_codes(env, tmp_path):
    path = write_session(tmp_path / "elsewhere", "aaaaaaaa-1111", [human("Sitenin sürümü kaç?")])
    assert transfer.pending({"transcript_path": str(path)}, env) is None
    assert transfer.pending({"transcript_path": ""}, env) is None
    assert transfer.pending({}, env) is None


def test_a_broken_state_file_counts_as_empty(env, posted):
    path = owner(env, "aaaaaaaa-1111")
    env.state.mkdir(parents=True)
    (env.state / "history.json").write_text("{", encoding="utf-8")
    assert transfer.sync(env, now=later(path))["sent"] == 1
    assert set(state_of(env)["sessions"]) == {"aaaaaaaa-1111"}


def test_two_runs_at_once_leave_a_readable_state(env):
    for i in range(40):
        path = owner(env, f"s{i:07d}-0000")
    now = later(path)
    errors = []

    def run():
        try:
            transfer.sync(env, now=now)
        except Exception as e:  # noqa: BLE001 - a thread's error is the test's failure
            errors.append(e)

    threads = [threading.Thread(target=run) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert errors == []
    assert set(state_of(env)["sessions"]) == {f"s{i:07d}-0000" for i in range(40)}
    assert list(env.state.iterdir()) == [env.state / "history.json"]  # no temporary file left behind


def test_show_takes_a_prefix_and_refuses_an_unclear_one(env, capsys):
    loud = env._replace(say=print)
    write_session(env.home, "abcdefgh-1111", [human("Birinci oturum")])
    write_session(env.home, "abcdefgh-2222", [human("İkinci oturum")])
    assert transfer.cli(["show", "abcdefgh-1"], loud) == 0
    assert "User: Birinci oturum" in capsys.readouterr().out
    assert transfer.cli(["show", "abcdefgh"], loud) == 1
    assert "2 sessions" in capsys.readouterr().out
    assert transfer.cli(["show", "zzzzzzzz"], loud) == 1
    out = capsys.readouterr().out
    assert "not on this computer" in out and "record in the memory" in out
    assert transfer.cli(["show", "abc"], loud) == 1
    assert "8" in capsys.readouterr().out
    assert transfer.cli(["show", "abcdefgh-2222", "--max-chars", "10"], loud) == 0
    assert "left out" in capsys.readouterr().out


def test_list_shows_only_owner_sessions_newest_first(env, capsys):
    write_session(env.home, "aaaaaaaa-1111", [human("Eski iş", at="2026-12-17T09:00:00.000Z")])
    write_session(env.home, "bbbbbbbb-2222", [human("Yeni iş", at="2026-12-19T09:00:00.000Z"), titled("Yeni başlık")])
    write_session(env.home, "cccccccc-3333", [agent_sent("Bir ajanın görevi", at="2026-12-19T10:00:00.000Z")])
    assert transfer.cli(["list"], env._replace(say=print)) == 0
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 2
    assert "bbbbbbbb" in lines[0] and lines[0].endswith("  ornek  Yeni başlık")
    assert "aaaaaaaa" in lines[1] and lines[1].endswith("  ornek  Eski iş")
    assert lines[1].startswith("2026-12-1")
    assert transfer.cli(["list", "--limit", "1"], env._replace(say=print)) == 0
    assert len(capsys.readouterr().out.splitlines()) == 1


def test_sync_says_one_closing_line(env, capsys):
    path = owner(env, "aaaaaaaa-1111")
    owner(env, "aaaaaaab-1111")
    loud = env._replace(say=print)
    assert transfer.cli(["sync"], loud) == 0
    assert capsys.readouterr().out.strip() == ("2 sessions found · 2 new or changed · 2 sent · "
                                               "the memory holds 2 session records")
    assert transfer.cli(["sync"], loud) == 0
    assert capsys.readouterr().out.strip() == "2 sessions found · nothing new"
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(titled("Yeni başlık")) + "\n")
    assert transfer.cli(["sync", "--quiet"], loud._replace(post=lambda r: None)) == 1
    assert capsys.readouterr().out == ""


def test_off_and_on_flip_the_switch(env, capsys):
    switched = []
    loud = env._replace(say=print, set_enabled=switched.append)
    assert transfer.cli(["off"], loud) == 0 and transfer.cli(["on"], loud) == 0
    assert switched == [False, True]
    out = capsys.readouterr().out.splitlines()
    assert len(out) == 2 and "off" in out[0] and "on" in out[1]


def test_the_hook_runs_the_sessions_command(tmp_path, monkeypatch, capsys):
    from pathlib import Path

    write_session(Path.home(), "aaaaaaaa-1111", [human("Sitenin sürümü kaç?"), titled("ORNEK · Site sürümü")])

    class NoInput:
        buffer = property(lambda self: pytest.fail("standard input was read"))

    monkeypatch.setattr(hook.sys, "stdin", NoInput())
    monkeypatch.setattr(hook.sys, "argv", ["hook.py", "sessions", "list"])
    assert hook.main() == 0
    assert "aaaaaaaa  ornek  ORNEK · Site sürümü" in capsys.readouterr().out
    assert hook.transfer is transfer


def test_the_hook_works_without_the_transfer_file(monkeypatch, capsys):
    monkeypatch.setattr(hook, "transfer", None)
    monkeypatch.setattr(hook, "load_config", lambda: {"url": "http://x", "token": "t", "delegation": "off"})
    monkeypatch.setattr(hook, "fetch", lambda cfg, payload, timeout=8.0: "NOTES")
    stopped = []
    monkeypatch.setattr(hook, "stop_check", lambda event, **kw: stopped.append(event))

    def run(event, *argv):
        monkeypatch.setattr(hook.sys, "argv", ["hook.py", *argv])
        monkeypatch.setattr(hook.sys, "stdin", io.TextIOWrapper(io.BytesIO(json.dumps(event).encode()), encoding="utf-8"))
        return hook.main()

    assert run({"hook_event_name": "SessionStart", "session_id": "s1"}) == 0
    assert "NOTES" in json.loads(capsys.readouterr().out)["hookSpecificOutput"]["additionalContext"]
    assert run({"hook_event_name": "Stop", "session_id": "s1", "transcript_path": ""}) == 0
    assert len(stopped) == 1
    assert hook.history_env() is None
    assert run({}, "sessions", "list") == 1
    assert "missing" in capsys.readouterr().out


def test_post_history_reads_404_as_an_old_memory(monkeypatch):
    monkeypatch.setattr(hook, "load_config", lambda: {"url": "https://memory.example/", "token": "t0k"})
    asked = []

    class Answer(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    def answering(req, timeout, context):
        asked.append((req, timeout))
        return Answer(b'{"saved": 1, "same": 0, "rejected": 0, "total": 1}')

    monkeypatch.setattr(hook.urllib.request, "urlopen", answering)
    assert hook.post_history([{"id": "x"}]) == {"saved": 1, "same": 0, "rejected": 0, "total": 1}
    req, timeout = asked[0]
    assert req.full_url == "https://memory.example/api/history" and req.get_method() == "POST" and timeout == 8
    assert req.get_header("Authorization") == "Bearer t0k"
    assert json.loads(req.data) == {"records": [{"id": "x"}]}

    def failing(error):
        def urlopen(req, timeout, context):
            raise error
        return urlopen

    monkeypatch.setattr(hook.urllib.request, "urlopen",
                        failing(urllib.error.HTTPError("u", 404, "Not Found", {}, None)))
    assert hook.post_history([{"id": "x"}]) == {"unsupported": True}
    monkeypatch.setattr(hook.urllib.request, "urlopen", failing(urllib.error.HTTPError("u", 500, "x", {}, None)))
    assert hook.post_history([{"id": "x"}]) is None
    monkeypatch.setattr(hook.urllib.request, "urlopen", failing(urllib.error.URLError("refused")))
    assert hook.post_history([{"id": "x"}]) is None


def test_the_switch_rewrites_only_its_own_key(monkeypatch):
    hook.CONFIG.parent.mkdir(parents=True)
    hook.CONFIG.write_text(json.dumps({"url": "https://memory.example", "token": "t0k"}), encoding="utf-8")
    os.chmod(hook.CONFIG, 0o600)
    env = hook.history_env(say=lambda *_: None)
    assert env.enabled is True and env.state == hook.STATE
    env.set_enabled(False)
    assert json.loads(hook.CONFIG.read_text()) == {"url": "https://memory.example", "token": "t0k", "history": False}
    if os.name != "nt":
        assert oct(hook.CONFIG.stat().st_mode & 0o777) == "0o600"
    assert hook.history_env().enabled is False
    env.set_enabled(True)
    assert hook.history_env().enabled is True
    assert list(hook.CONFIG.parent.iterdir()) == [hook.CONFIG]
