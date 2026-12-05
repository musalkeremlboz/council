"""A skill that keeps being pointed at and is never opened stops being offered; a candidate nobody uses retires."""
import datetime as dt
import json

import pytest

from council import learn
from council.learn import Learning
from council.store import Store

SK = dict(when="Çalışan bir servisin üstüne yeniden kurulum yapılırken",
          steps="1. Eski işi durdur\n2. Bittiğini doğrula\n3. Yenisini yükle",
          learned_from="Yeniden kurulum hata verdi; bekleyince düzeldi.")
ASK = "servisin üstüne yeniden kurulum yapılırken ne yapmalı"
PATH = "skills/servisi-yeniden-kurarken-beklet.md"


@pytest.fixture
def store(tmp_path):
    return Store(tmp_path / "data")


@pytest.fixture
def L(store):
    learning = Learning(store)
    assert learning.write_skill("Servisi yeniden kurarken beklet", session="s1", **SK)["path"] == PATH
    return learning


def state(L):
    return json.loads(L.state_path.read_text(encoding="utf-8"))


def day(n):
    return dt.date.fromisoformat(SOURCE) + dt.timedelta(days=n)


SOURCE = learn.now_local().date().isoformat()


# ---------- pointers nobody opens ----------

def test_the_measured_values_are_the_ones_in_force():
    """Chosen on the usage log of 2026-11-16..12-05 (projects/council/benchmark.md): change them with a new measurement."""
    assert (learn.MUTE_AFTER, learn.RETIRE_UNUSED_DAYS) == (4, 30)


def test_a_skill_pointed_at_and_never_opened_stops_being_offered(L):
    for _ in range(learn.MUTE_AFTER):
        assert [m["path"] for m in L.match(ASK)] == [PATH]
        L.note_pointed([PATH])
    assert L.match(ASK) == []
    assert state(L)["skills"][PATH]["unopened"] == learn.MUTE_AFTER


def test_opening_it_brings_the_pointer_back_and_starts_the_count_again(L):
    L.note_pointed([PATH] * 1)
    for _ in range(learn.MUTE_AFTER):
        L.note_pointed([PATH])
    assert L.match(ASK) == []
    L.note_opened(PATH)
    assert [m["path"] for m in L.match(ASK)] == [PATH]
    entry = state(L)["skills"][PATH]
    assert entry["unopened"] == 0 and entry["opened"][:10] == SOURCE
    L.note_pointed([PATH])
    assert state(L)["skills"][PATH]["unopened"] == 1


def test_counts_are_per_skill_and_ignore_what_is_not_a_live_skill(L):
    other = L.write_skill("Yedekten geri dönerken sırayı koru", session="s1", when="Yedekten geri dönülürken",
                          steps="1. Servisi durdur\n2. Yedeği aç", learned_from="Sıra bozulunca veri eksik kaldı.")["path"]
    for _ in range(learn.MUTE_AFTER):
        L.note_pointed([other, "projects/x/project.md", "skills/yok.md", 7])
    assert [m["path"] for m in L.match(ASK)] == [PATH]
    assert set(state(L)["skills"]) >= {other} and "projects/x/project.md" not in state(L)["skills"]
    assert "skills/yok.md" not in state(L)["skills"]
    L.note_opened("projects/x/project.md")
    L.note_opened("skills/yok.md")
    assert "skills/yok.md" not in state(L)["skills"]


def test_a_muted_skill_is_still_in_the_index_and_still_takes_feedback(L):
    for _ in range(learn.MUTE_AFTER):
        L.note_pointed([PATH])
    assert PATH in L.index()[0]
    assert L.feedback(PATH, "helped", "s2")["status"] == "candidate"
    assert state(L)["skills"][PATH]["unopened"] == learn.MUTE_AFTER  # feedback is not an opening


# ---------- candidates nobody uses ----------

def test_nothing_retires_before_the_days_are_up_or_on_the_first_run(L):
    assert L.tidy(day(0)) == []                                    # the first run only starts the clock
    assert L.tidy(day(learn.RETIRE_UNUSED_DAYS - 1)) == []
    assert L.is_live_skill(PATH)


def test_an_unused_candidate_retires_after_the_days_are_up(L, store):
    L.tidy(day(0))
    assert L.tidy(day(learn.RETIRE_UNUSED_DAYS)) == [PATH]
    assert not L.is_live_skill(PATH) and "skills/retired/servisi-yeniden-kurarken-beklet.md" in store.list()
    assert L.match(ASK) == []
    gone = state(L)["retired_unused"]
    assert gone[-1]["path"] == PATH and gone[-1]["ts"][:10] == day(learn.RETIRE_UNUSED_DAYS).isoformat()


def test_the_clock_starts_when_tracking_started_not_when_the_skill_was_written(L):
    """A memory that gets this version later must not lose every old skill on the first day."""
    assert L.tidy(day(400)) == []                                  # first run, long after the skill's date
    assert L.tidy(day(400 + learn.RETIRE_UNUSED_DAYS - 1)) == []
    assert L.tidy(day(400 + learn.RETIRE_UNUSED_DAYS)) == [PATH]


def test_opening_or_revising_a_skill_keeps_it(L, store, monkeypatch):
    L.tidy(day(0))
    monkeypatch.setattr(learn, "now_local", lambda: dt.datetime.combine(day(20), dt.time(12)).astimezone())
    L.note_opened(PATH)
    assert L.tidy(day(learn.RETIRE_UNUSED_DAYS + 5)) == []          # opened 20 days in
    assert L.tidy(day(20 + learn.RETIRE_UNUSED_DAYS)) == [PATH]     # and unused ever since


def test_a_skill_that_helped_or_is_established_never_retires_for_lack_of_use(L):
    L.tidy(day(0))
    L.feedback(PATH, "helped", "s2")
    assert L.tidy(day(1000)) == []
    for s in ("s3", "s4"):
        L.feedback(PATH, "helped", s)
    assert L.skills()[PATH][1]["status"] == "established"
    assert L.tidy(day(2000)) == []


def test_tidy_runs_once_a_day(L, monkeypatch):
    L.tidy(day(0))
    calls = []
    monkeypatch.setattr(L, "skills", lambda: calls.append(1) or {})
    L.tidy(day(50)); L.tidy(day(50))
    assert len(calls) == 1


def test_a_retired_skill_written_again_starts_fresh(L):
    L.tidy(day(0))
    for _ in range(learn.MUTE_AFTER):
        L.note_pointed([PATH])
    L.tidy(day(learn.RETIRE_UNUSED_DAYS))
    assert L.write_skill("Servisi yeniden kurarken beklet", session="s9", **SK)["path"] == PATH
    assert [m["path"] for m in L.match(ASK)] == [PATH]              # no count carried over


def test_a_broken_state_file_never_breaks_matching_or_tidying(L):
    L.state_path.write_text('{"skills": {"%s": {"unopened": "çok", "opened": 5}}, "tracking_since": 7, "tidied": []}' % PATH,
                            encoding="utf-8")
    assert [m["path"] for m in L.match(ASK)] == [PATH]
    assert L.tidy(day(0)) == []
    L.note_pointed([PATH])
    assert state(L)["skills"][PATH]["unopened"] == 1


# ---------- the server keeps the counts ----------

@pytest.fixture
def api(tmp_path, monkeypatch):
    from starlette.testclient import TestClient
    from council import server

    made = []
    real = server.MCPServer
    monkeypatch.setattr(server, "MCPServer", lambda *a, **k: made.append(real(*a, **k)) or made[-1])
    monkeypatch.setenv("COUNCIL_TOKEN", "t0k")
    app, store = server.build(str(tmp_path / "data"))
    assert Learning(store).write_skill("Servisi yeniden kurarken beklet", session="s1", **SK)["path"] == PATH
    with TestClient(app, base_url="http://127.0.0.1:8765", headers={"Authorization": "Bearer t0k"}) as c:
        yield c, store, made[0]


def pointed(c, sid):
    text = c.post("/api/context", json={"mode": "prompt", "query": ASK, "session_id": sid}).json()["context"]
    return "skill may fit" in text and PATH in text


def started(c, sid="start"):
    return c.post("/api/context", json={"query": "", "session_id": sid}).json()["context"]


def test_the_server_stops_pointing_at_a_skill_no_session_opens(api):
    c, store, _ = api
    assert [pointed(c, f"s{n}") for n in range(learn.MUTE_AFTER + 1)] == [True] * learn.MUTE_AFTER + [False]
    assert f"- {PATH}\n" in started(c)                              # the session start still lists it


def test_reading_the_skill_through_the_tool_brings_the_pointer_back(api):
    import asyncio
    c, store, mcp = api
    for n in range(learn.MUTE_AFTER):
        assert pointed(c, f"s{n}")
    assert not pointed(c, "muted")
    asyncio.run(mcp.call_tool("council_read", {"path": PATH}))
    assert pointed(c, "after")
    assert state(Learning(store))["skills"][PATH]["unopened"] == 1


def test_the_council_context_tool_counts_its_pointers_too(api):
    from council.server import context_for_tool
    from council.usage import Usage
    c, store, _ = api
    usage = Usage(store.data / "usage.sqlite3")
    texts = [context_for_tool(store, Learning(store), usage, ASK) for _ in range(learn.MUTE_AFTER + 1)]
    assert ["skill may fit" in t for t in texts] == [True] * learn.MUTE_AFTER + [False]


def test_a_failing_count_or_tidy_does_not_stop_the_context(api, monkeypatch, caplog):
    c, store, _ = api

    def boom(*a, **k):
        raise RuntimeError("disk")

    monkeypatch.setattr(Learning, "note_pointed", boom)
    monkeypatch.setattr(Learning, "tidy", boom)
    assert pointed(c, "s1")
    assert f"- {PATH}\n" in started(c)
    assert "pointers not counted" in caplog.text and "unused skills not tidied" in caplog.text


def test_a_session_start_retires_what_is_due(api, monkeypatch):
    c, store, _ = api
    real = learn.now_local
    assert f"- {PATH}\n" in started(c)                              # the first start only starts the clock
    monkeypatch.setattr(learn, "now_local", lambda: real() + dt.timedelta(days=learn.RETIRE_UNUSED_DAYS - 1))
    assert f"- {PATH}\n" in started(c)
    monkeypatch.setattr(learn, "now_local", lambda: real() + dt.timedelta(days=learn.RETIRE_UNUSED_DAYS))
    assert PATH not in started(c)
    assert not Learning(store).is_live_skill(PATH)
