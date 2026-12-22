"""A skill that keeps being pointed at and is never opened stops being offered. What leaves the shelf for disuse is in test_librarian."""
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


SOURCE = learn.now_local().date().isoformat()


# ---------- pointers nobody opens ----------

def test_the_measured_values_are_the_ones_in_force():
    """Chosen on the usage log of 2026-11-16..12-05 (projects/council/benchmark.md): change them with a new measurement."""
    assert learn.MUTE_AFTER == 4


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


# ---------- nothing retires for its age ----------

def test_no_age_retirement(L):
    assert not hasattr(learn, "RETIRE_UNUSED_DAYS") and not hasattr(Learning, "tidy")
    entry = learn.parse_skill(L.store.read(PATH).text)
    assert entry["status"] == "candidate"
    text = L.store.read(PATH).text.replace(f"- **Source:** {SOURCE}", "- **Source:** 2025-01-01")
    L.store.write(PATH, text, L.store.read(PATH).sha, "old")
    assert L.skills()[PATH][1]["status"] == "candidate"            # untouched for 400+ days
    assert L.is_live_skill(PATH) and [m["path"] for m in L.match(ASK)] == [PATH]


def test_a_broken_state_file_never_breaks_matching(L):
    L.state_path.write_text('{"skills": {"%s": {"unopened": "çok", "opened": 5}}, "tracking_since": 7, "tidied": []}' % PATH,
                            encoding="utf-8")
    assert [m["path"] for m in L.match(ASK)] == [PATH]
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
    assert f"- {PATH}\n" not in started(c)  # the inventory still has it, the automatic index respects mute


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


def test_a_failing_count_does_not_stop_the_context(api, monkeypatch, caplog):
    c, store, _ = api

    def boom(*a, **k):
        raise RuntimeError("disk")

    monkeypatch.setattr(Learning, "note_pointed", boom)
    assert pointed(c, "s1")
    assert f"- {PATH}\n" in started(c)
    assert "pointers not counted" in caplog.text
