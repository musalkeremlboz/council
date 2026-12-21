import asyncio
import json
from concurrent.futures import ThreadPoolExecutor

import pytest
from conftest import approve_scope, built
from council.store import Store, StoreError
from council.workshop import Workshop, APPS, PRIVATE


@pytest.fixture
def shop(tmp_path):
    w = Workshop(Store(tmp_path))
    w.identify("codex", session_id="one")
    w.identify("claude-code", session_id="two")
    for sid in ("one", "two"):
        approve_scope(w, sid)
    return w


def test_personas_follow_roles_and_individuals(shop):
    profiles = [shop.identify(app) for app in APPS if app not in PRIVATE]
    assert len({x["agent"] for x in profiles}) == 7
    assert {x["profile"] for x in profiles} == {"role/assistant"}
    shop.work("start", "one", "atlas", ".", "Observe")
    shop.experience("one", "atlas", "ölç", "kayma", "düzeldi", "geç bakıldı")
    w = Workshop(shop.store)
    assert w.identify("gemini")["experience"][0]["mistake"] == "geç bakıldı"
    assert not w.identify("gemini", "reviewer")["experience"]
    uid = w.identify("gemini")["agent"]
    w.decide(uid, "separate")
    assert not w.identify("gemini")["experience"]
    for app in PRIVATE:
        with pytest.raises(StoreError):
            w.identify(app)
        a, b = (w.identify(app, member=x) for x in ("Ada", "Ege"))
        assert a["profile"] != b["profile"] and not a["experience"]
        with pytest.raises(StoreError):
            w.decide(a["agent"], "share")
    with pytest.raises(StoreError):
        w.identify("gemini", session_id="one")


def test_race_and_reassessment(shop):
    def claim(sid):
        return Workshop(shop.store).work("start", sid, "atlas", "src", "Düzenle")
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(claim, ["one", "two"]))
    assert sorted(r["status"] for r in results) == ["active", "waiting"]
    i = next(i for i,r in enumerate(results) if r["status"] == "active")
    active, waiting = results[i]["job"], results[1-i]["job"]
    owner, other = ["one", "two"][::1-2*i]
    assert shop.work("start", other, "atlas", "src2", "Test")["status"] == "active"
    with pytest.raises(StoreError):
        shop.work("finish", other, job=active)
    shop.work("propose", other, job=waiting, peer=active, message="İki aşama")
    with pytest.raises(StoreError):
        shop.work("agree", owner, job=active, peer=waiting, message="Tek aşama")
    shop.work("agree", owner, job=active, peer=waiting, message="İki aşama")
    assert "Uzlaşı" in shop.overview()["journal"][-1]["text"]
    shop.store.write("projects/atlas/src/a.md", "A")
    shop.work("finish", owner, job=active)
    r = shop.work("resume", other, job=waiting)
    assert r["changed"] == ["projects/atlas/src/a.md"]
    shop.store.write("projects/atlas/src/b.md", "B")
    assert shop.work("resume", other, job=waiting, review=r["revision"], message="OK")["status"] == "review"
    r = shop.work("resume", other, job=waiting)
    assert shop.work("resume", other, job=waiting, review=r["revision"], message="OK")["status"] == "active"


def test_expiry_requires_review(shop):
    job = shop.work("start", "one", "atlas", ".", "Tüm proje")["job"]
    with shop.change() as state:
        state["jobs"][job]["expires"] = 1
    assert not shop.overview()["jobs"]
    assert shop.work("renew", "one", job=job)["status"] == "review"
    assert shop.work("start", "two", "atlas", "tests", "Deneme")["status"] == "active"
    assert shop.work("resume", "one", job=job)["status"] == "waiting"


def test_end_to_end_mcp(tmp_path, monkeypatch):
    _, store, mcp = built(tmp_path / "data", monkeypatch)

    def call(tool, sid, **args):
        out = asyncio.run(mcp.call_tool("council_" + tool, dict(session_id=sid, **args)))
        text = out.content[0].text
        return text if tool == "context" else json.loads(text)

    assert "role/assistant" in call("context", "one", app="codex")
    approve_scope(Workshop(store), "one")
    job = call("work", "one", action="start", project="atlas", purpose="Check")
    call("experience", "one", project="atlas", stance="Koruduk", reason="Önemli", outcome="Bitti")
    assert "Koruduk" in call("context", "two", app="gemini")
    ask = call("work", "one", action="ask", project="atlas", purpose="Yeni yön", message="İstek")
    assert ask["status"] == "pending"
    assert "error" in call("work", "one", action="approved", job=ask["id"])
    Workshop(store).decide(ask["id"], "approved")
    assert call("work", "one", action="status")["decisions"][0]["status"] == "approved"
    job = call("work", "one", action="start", project="atlas", purpose="Check")
    path = "projects/atlas/test.md"
    assert "error" in call("write", "two", path=path, content="X")
    assert "sha" in call("rule", "two", project="atlas", text="X")  # a correction never waits for a job
    assert "sha" in call("write", "one", path=path, content="X")
    call("work", "one", action="finish", job=job["job"])
    assert "error" in call("write", "two", path="projects/atlas/other.md", content="X")
    approve_scope(Workshop(store), "two")
    call("work", "two", action="start", project="atlas", purpose="Check")
    assert "sha" in call("write", "two", path="projects/atlas/other.md", content="X")
