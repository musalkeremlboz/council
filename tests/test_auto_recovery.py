"""Crash windows, durable waits and replay through the same MCP surface as real clients."""
import asyncio
import json
import os
import time

import pytest

from council import hook
from council.store import Store, StoreError
from council.workshop import Workshop
from tests.test_workshop_recovery import clients, NOTE


def start(shop, sid, **kwargs):
    return shop.work("start", sid, "atlas", "list.md", "Append", **kwargs)["job"]


def test_timed_out_queue_is_advanced_without_polling_and_rejoins(clients):
    shop, call = clients
    a = shop.work("start", "a", "atlas", ".", "Inspect")["job"]
    args = dict(project="atlas", area="list.md", purpose="Append", wait_seconds=0)
    b = asyncio.run(call("b", "start", **args))["job"]
    c = asyncio.run(call("c", "start", **args))["job"]
    shop.work("finish", "a", job=a)
    state = Workshop(shop.store).load()["jobs"]
    assert state[b]["status"] == "review" and state[c]["status"] == "waiting"
    assert state[b]["turn_until"] > time.time()
    with pytest.raises(StoreError):
        shop.check_write(NOTE, "b")
    ctx = asyncio.run(call("b", "", tool="context", app="openbot", member="b"))
    row, = json.loads(ctx.split("[Workshop · data] ")[-1])["unfinished"]
    assert row["job"] == b and row["status"] == "active" and row["auto_resumed"]
    assert "sha" in asyncio.run(call("b", "", tool="write", path=NOTE, content="Blue"))
    shop.work("finish", "b", job=b)
    row = shop.reconnect("c")[0]
    assert row["status"] == "review" and NOTE in row["changed"]
    assert "error" in asyncio.run(call("c", "", tool="write", path=NOTE, content="Red"))
    assert shop.work("resume", "c", job=c, review=row["revision"], message="Preserve Blue")["status"] == "active"


def test_abandoned_and_revoked_waiters_do_not_block_the_next(clients):
    shop, _ = clients
    a, b, c = (start(shop, sid) for sid in "abc")
    with shop.change() as state:
        state["jobs"][a]["expires"] = 0
    shop.tick()
    with shop.change() as state:
        assert state["jobs"][b]["status"] == "review"
        state["jobs"][b]["turn_until"] = 0
    shop.tick()
    assert shop.load()["jobs"][c]["status"] == "review"
    assert shop.reconnect("b")[0]["status"] == "waiting"
    shop.decide(shop.load()["jobs"][c]["grant"], "revoke")
    assert shop.reconnect("c")[0]["status"] == "permission_required"
    assert shop.reconnect("b")[0]["status"] == "active"
    assert shop.reconnect("a")[0]["status"] == "waiting"


def test_returning_owner_gets_checkpoint_not_a_second_lease(clients):
    shop, _ = clients
    job = start(shop, "a")
    shop.work("renew", "a", job=job, message="Read source")
    with shop.change() as state:
        state["jobs"][job]["expires"] = 0
    before = shop.path.read_bytes()
    assert shop.work("status", "a")["jobs"][0]["status"] == "expired"
    assert shop.path.read_bytes() == before
    row, = shop.overview()["recoverable"]
    assert row["status"] == "expired" and row["checkpoint"] == "Read source"
    assert shop.reconnect("a")[0]["status"] == "review"
    assert shop.reconnect("b") == []
    assert "Read source" not in str(shop.work("status", "b"))


@pytest.mark.parametrize("point", ["before", "after", "committed", "replaced"])
def test_restart_at_file_boundary(clients, monkeypatch, point):
    shop, call = clients
    job = start(shop, "a")
    store = shop.store
    class Crash(Exception):
        pass

    def crash(*args):
        raise Crash()

    with monkeypatch.context() as m:
        if point == "before":
            replace = os.replace
            def stop(src, dst):
                if str(dst).endswith("list.md"):
                    crash()
                return replace(src, dst)
            m.setattr(os, "replace", stop)
        elif point == "after":
            m.setattr(store, "_finish", crash)
        else:
            m.setattr(store, "after_write", crash)
        try:
            asyncio.run(call("a", "", tool="write", path=NOTE, content="Blue"))
        except Exception:
            pass
    assert "pending_write" in shop.load()["jobs"][job]
    if point == "replaced":
        note = store.read(NOTE)
        store.write(NOTE, "Other", note.sha)
        store.write(NOTE, "Blue", store.read(NOTE).sha)
    reopened = Store(store.data)
    try:
        w = Workshop(reopened)
        w.tick()
        assert "pending_write" not in w.load()["jobs"][job]
        response = w.reconnect("a")[0]
        if point in ("before", "replaced"):
            assert "last_write" not in response
            with pytest.raises(StoreError):
                w.work("finish", "a", job=job)
        else:
            assert response["last_write"] == {"path": NOTE, "sha": reopened.read(NOTE).sha, "current": True}
            assert reopened.read(NOTE).text == "Blue"
            assert w.work("finish", "a", job=job)["verified"]["path"] == NOTE
            assert w.work("recover", "a", job=job)["status"] == "finish"
    finally:
        reopened.index.db.close()


def test_lost_start_and_close_are_idempotent(clients):
    shop, call = clients
    args = dict(project="atlas", purpose="Check", request_id="retry_1")
    job = asyncio.run(call("a", "start", **args))["job"]
    assert asyncio.run(call("a", "start", **args))["job"] == job
    done = asyncio.run(call("a", "finish", job=job))
    assert asyncio.run(call("a", "start", **args)) == done
    assert "error" in asyncio.run(call("a", "start", **dict(args, purpose="Other")))
    assert not shop.load()["jobs"]
    assert asyncio.run(call("b", "start", **args))["job"] != job


def test_manual_wait_requires_explicit_review(clients):
    shop, _ = clients
    a = start(shop, "a")
    b = start(shop, "b", auto_resume=False)
    shop.work("cancel", "a", job=a)
    result = shop.reconnect("b")[0]
    assert result["status"] == "review" and result["job"] == b
    with pytest.raises(StoreError):
        shop.check_write(NOTE, "b")
    assert shop.work("resume", "b", job=b, review=result["revision"], message="No changes")["status"] == "active"


def test_new_transport_sees_directory_write_and_does_not_replay(clients):
    shop, call = clients
    job = shop.work("start", "a", "atlas", ".", "Append")["job"]
    first = asyncio.run(call("a", "", tool="write", path=NOTE, content="Blue"))
    before = shop.store._head()
    ctx = asyncio.run(call("a", "", tool="context"))
    row, = json.loads(ctx.split("[Workshop · data] ")[-1])["unfinished"]
    assert row["last_write"] == {"path": NOTE, "sha": first["sha"], "current": True}
    assert shop.store._head() == before
    shop.store.write(NOTE, "Changed", first["sha"])
    assert not shop.reconnect("a")[0]["last_write"]["current"]
    assert "last_write" not in str(shop.work("status", "b"))
    shop.work("finish", "a", job=job)


def test_stop_hook_requests_continuation_once_per_job(tmp_path, monkeypatch):
    monkeypatch.setattr(hook, "STATE", tmp_path)
    event = dict(session_id="same", transcript_path="")
    job = "a" * 32
    replies = []
    for status in ("permission_required", "waiting", "waiting"):
        def info(*a, **kw):
            return {"unfinished": [{"job": job, "status": status, "purpose": "Never inject me"}]}
        hook.stop_check(event, session_info=info, reply=replies.append)
    assert len(replies) == 1 and job in replies[0] and "Never inject me" not in replies[0]
    hook.stop_check(dict(event, stop_hook_active=True), session_info=info, reply=replies.append)
    assert len(replies) == 1


def test_server_start_reconciles_a_real_process_exit(tmp_path, monkeypatch):
    import subprocess
    import sys
    from pathlib import Path
    from starlette.testclient import TestClient
    from council.server import build
    from tests.conftest import approve_scope

    data = tmp_path / "data"
    store = Store(data)
    shop = Workshop(store)
    shop.identify("codex", session_id="stable")
    approve_scope(shop, "stable")
    job = start(shop, "stable")
    store.index.db.close()
    child = """
import os, sys
from council.store import Store
from council.workshop import Workshop
s = Store(sys.argv[1])
w = Workshop(s)
s.write_guard = lambda p: w.check_write(p, "stable")
s.before_write = w.prepare_write
s.after_write = lambda *a: os._exit(83)
s.write("projects/atlas/list.md", "Blue")
"""
    crashed = subprocess.run([sys.executable, "-c", child, str(data)], cwd=Path(__file__).resolve().parents[1],
                             timeout=30)
    assert crashed.returncode == 83
    monkeypatch.setenv("COUNCIL_TOKEN", "local-test")
    app, store = build(str(data))
    try:
        with TestClient(app, base_url="http://127.0.0.1:8765",
                        headers={"Authorization": "Bearer local-test"}) as client:
            w = Workshop(store)
            assert w.load()["jobs"][job]["written"]["path"] == NOTE
            before = store._head()
            session = client.post("/api/session", json={"session_id": "stable"}).json()
            assert session["unfinished"][0]["last_write"]["current"]
            text = client.post("/api/context", json={"mode": "prompt", "session_id": "stable"}).json()["context"]
            assert job in text
            assert w.work("finish", "stable", job=job)["verified"]["sha"] == store.read(NOTE).sha
            assert store._head() == before and not w.load()["jobs"]
    finally:
        store.index.db.close()


@pytest.mark.parametrize("app", ["codex", "chatgpt", "gemini", "antigravity", "openbot"])
def test_client_context_automatically_restores_the_same_session_only(clients, app):
    from tests.conftest import approve_scope
    shop, call = clients
    member = "worker" if app == "openbot" else ""
    sid = "worker-" + app
    shop.identify(app, member=member, session_id=sid)
    approve_scope(shop, sid)
    job = start(shop, sid)
    shop.work("renew", sid, job=job, message="Checked the first line")
    written = asyncio.run(call(sid, "", tool="write", path=NOTE, content="First"))
    def context(session):
        text = asyncio.run(call(session, "", tool="context", app=app, member=member))
        return json.loads(text.split("[Workshop · data] ")[-1])
    assert "unfinished" not in context(sid + "-other")
    row, = context(sid)["unfinished"]
    assert row["job"] == job and row["checkpoint"] == "Checked the first line"
    assert row["last_write"] == dict(path=NOTE, sha=written["sha"], current=True)
    assert shop.work("finish", sid, job=job)["verified"]["sha"] == written["sha"]
    assert "unfinished" not in context(sid)


def test_uncommitted_change_never_auto_resumes(clients):
    shop, _ = clients
    holder = shop.work("start", "a", "atlas", ".", "Read")["job"]
    job = start(shop, "b")
    _, path = shop.store.resolve(NOTE)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("Edited outside COUNCIL", encoding="utf-8")
    shop.work("finish", "a", job=holder)
    row, = shop.reconnect("b")
    assert row["job"] == job and row["status"] == "review"
    with pytest.raises(StoreError):
        shop.check_write(NOTE, "b")
