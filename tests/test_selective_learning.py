import asyncio
import datetime as dt
import json

import pytest

from council import learn
from council.learn import Learning
from council.usage import Usage
from tests.conftest import built

RECIPE = dict(name="Dosya taşıma", when="Arşiv başka diske taşınırken",
              steps="Önce hedefteki dosyayı doğrula.", learned_from="Kopya yarım kaldı.")
EXCEPTION = dict(basis="requested", evidence="Kullanıcı bu yöntemi saklamamı istedi.")


@pytest.fixture
def agent(tmp_path, monkeypatch):
    _, store, mcp = built(tmp_path / "data", monkeypatch)

    def call(tool="council_skill", **args):
        return json.loads(asyncio.run(mcp.call_tool(tool, args)).content[0].text)

    call.store = store
    return call


def test_repetition_requires_independent_sessions_and_scopes(agent):
    for sid in ("alpha", "alpha", ""):
        out = agent(**RECIPE, project="x", session_id=sid)
        assert out.get("deferred") and "path" not in out and "display" not in out
    assert not Learning(agent.store).skills()
    assert agent(**RECIPE, project="y", session_id="beta")["deferred"]
    made = agent(**RECIPE, project="x", session_id="beta")
    assert made["path"] == "projects/x/skills/dosya-tasima.md"
    assert "sha" in made
    other = {**RECIPE, "name": "Önce doğrula"}
    assert agent(**other, project="x", session_id="gamma", **EXCEPTION)["similar"] == made["path"]
    assert len(Learning(agent.store).skills()) == 1
    assert agent(**RECIPE, project="x", expected_sha=made["sha"])["sha"]


def test_explicit_or_costly_and_no_unverified_shortcut(agent):
    assert "error" in agent(**RECIPE, basis="requested")
    assert "error" in agent(**RECIPE, basis="costly", evidence="password=abc123456789")
    assert "error" in agent(**RECIPE, basis="automatic")
    assert agent(**RECIPE, kind="lesson", new_lesson=True)["deferred"]
    saved = agent(**RECIPE, basis="costly", evidence="Tek kopyanın kaybı geri alınamaz.", session_id="one")
    assert agent.store.exists(saved["path"])
    assert agent(**RECIPE, kind="lesson", **EXCEPTION, project="a")["path"]


def test_failed_section_never_counts_as_an_open(agent):
    path = agent(**RECIPE, **EXCEPTION)["path"]
    assert "error" in agent("council_read", path=path, section="Missing")
    u = Usage(agent.store.data / "usage.sqlite3")
    assert not u.summary()["skills"]["opened"]
    assert not Learning(agent.store)._load().get("skills", {}).get(path, {}).get("opened")
    agent("council_read", path=path, section="Steps")
    assert u.summary()["skills"]["opened"] == 1


def test_wrong_retry_counts_once_even_across_restarts(agent):
    path = agent(**RECIPE, **EXCEPTION)["path"]
    for _ in range(2):
        assert Learning(agent.store).feedback(path, "wrong", "same")["status"] == "candidate"
    assert len(Learning(agent.store)._load()["feedback"]) == 1
    assert Learning(agent.store).feedback(path, "wrong", "other")["status"] == "retired"


def test_reuse_window_separates_creation_and_repeat_reports(agent, monkeypatch):
    now = dt.datetime(2026, 6, 1, tzinfo=dt.timezone.utc)
    monkeypatch.setattr(learn, "now_local", lambda: now)
    l = Learning(agent.store)
    path = agent(**RECIPE, **EXCEPTION, session_id="created")["path"]
    l.feedback(path, "helped", "created")
    assert l.reuse()["eligible"] == 0
    now += dt.timedelta(days=4)
    for _ in range(2):
        l.feedback(path, "applied", "used")
        l.feedback(path, "helped", "used")
    assert len(l._load()["feedback"]) == 3
    assert l._load()["skills"][path]["helped"] == ["used"]
    now += dt.timedelta(days=27)
    assert l.reuse() == {"eligible": 1, "applied": 1, "helped": 1, "rate": 1}
    assert l.feedback(path, "helped", "second")["status"] == "candidate"
    assert l.feedback(path, "helped", "third")["status"] == "established"


def test_free_note_writes_cannot_silently_create_a_skill(agent):
    normal = "skills/ordinary.md"
    draft = "# Ordinary"
    fields = {**RECIPE, "title": RECIPE["name"]}
    fields.pop("name")
    text = learn.render_skill(**fields)
    assert "error" in agent("council_write", path=normal, content=text)
    sha = agent("council_write", path=normal, content=draft)["sha"]
    out = agent("council_edit", path=normal, expected_sha=sha, edits=[{"old": draft, "new": text}])
    assert "error" in out and agent.store.read(normal).text == draft


def test_retries_do_not_mute_a_skill_and_missing_sessions_do_not_retire_it(agent):
    path = agent(**RECIPE, **EXCEPTION)["path"]
    l = Learning(agent.store)
    for _ in range(6):
        l.note_pointed([path], session="same")
        l.feedback(path, "wrong")
    assert path not in l._muted() and l.is_live_skill(path)
    assert l._load()["skills"][path]["unopened"] == 1
