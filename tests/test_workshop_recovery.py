"""Exercise the real MCP tool and on-disk workshop, without any external clients."""
import asyncio
import json
import time

import pytest
from conftest import approve_scope, built

from council.store import Store, StoreError
from council.workshop import Workshop

NOTE = "projects/atlas/list.md"


@pytest.fixture
def clients(tmp_path, monkeypatch):
    _, store, mcp = built(tmp_path / "memory", monkeypatch)
    shop = Workshop(store)
    for sid in ("a", "b", "c"):
        shop.identify("openbot", member=sid, session_id=sid)
        approve_scope(shop, sid)

    async def call(sid, action, *, tool="work", **kwargs):
        if tool == "work":
            kwargs["action"] = action
        response = await mcp.call_tool("council_" + tool, dict(session_id=sid, **kwargs))
        text = response.content[0].text
        return text if tool == "context" else json.loads(text)

    yield shop, call
    store.index.db.close()


async def queued(shop, task):
    async with asyncio.timeout(5):
        while not task.done():
            for j in shop.load()["jobs"].values():
                if j["status"] == "waiting":
                    return j["id"]
            await asyncio.sleep(0.01)
        pytest.fail(f"caller did not wait: {await task}")


def test_waiter_wakes_reviews_and_updates_same_list(clients):
    shop, call = clients

    async def scenario():
        args = dict(project="atlas", area="list.md", purpose="Add one line")
        first = await call("a", "start", **args)
        waiter = asyncio.create_task(call("b", "start", **args))
        job = await queued(shop, waiter)
        written = await call("a", "", tool="write", path=NOTE, content="Blue")
        assert "sha" in written
        assert (await call("a", "finish", job=first["job"]))["status"] == "finish"
        review = await asyncio.wait_for(waiter, timeout=4)
        assert review["job"] == job and review["status"] == "review"
        assert review["changed"] == [NOTE] and review["turn_until"] > time.time()
        assert "error" in await call("b", "", tool="write", path=NOTE, content="Yellow",
                                     expected_sha=written["sha"])
        assert "error" in await call("c", "", tool="write", path=NOTE, content="Red",
                                     expected_sha=written["sha"])
        other = await call("c", "start", wait_seconds=0, **args)
        assert other["status"] == "waiting" and other["peer"] == job
        note = await call("b", "", tool="read", path=NOTE)
        assert note["sha"] == written["sha"]
        resumed = await call("b", "resume", job=job, review=review["revision"], message="Keep blue")
        assert resumed["status"] == "active"
        assert "sha" in await call("b", "", tool="edit", path=NOTE, expected_sha=note["sha"],
                                   edits=[dict(old="Blue", new="Blue\nYellow")])
        await call("b", "finish", job=job)
        await call("c", "cancel", job=other["job"])
        assert shop.store.read(NOTE).text == "Blue\nYellow"
        assert not shop.load()["jobs"]

    asyncio.run(scenario())


@pytest.mark.parametrize("release", ["cancel", "expire"])
def test_release_without_a_write_also_wakes_waiter(clients, release):
    shop, call = clients

    async def scenario():
        first = shop.work("start", "a", "atlas", ".", "A")
        task = asyncio.create_task(call("b", "start", project="atlas", purpose="B"))
        job = await queued(shop, task)
        other = Workshop(shop.store)
        if release == "cancel":
            other.work("cancel", "a", job=first["job"])
        else:
            with other.change() as state:
                state["jobs"][first["job"]]["expires"] = 1
        result = await asyncio.wait_for(task, timeout=4)
        assert result["job"] == job and result["changed"] == []
        assert result["status"] == "review"

    asyncio.run(scenario())


def test_wait_timeout_disconnect_and_no_resurrection(clients):
    shop, call = clients

    async def scenario():
        args = dict(project="atlas", purpose="B")
        first = shop.work("start", "a", "atlas", ".", "A")
        for invalid in (-1, 31):
            assert "error" in await call("b", "start", wait_seconds=invalid, **args)
        assert len(shop.load()["jobs"]) == 1
        blocked = await call("b", "start", wait_seconds=1, **args)
        assert blocked["status"] == "waiting" and blocked["next_action"] == "resume"
        job = blocked["job"]
        task = asyncio.create_task(call("b", "resume", job=job))
        async with asyncio.timeout(3):
            while shop.load()["jobs"][job]["turn_until"] < time.time() + 5:
                await asyncio.sleep(0.01)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert shop.identify("openbot", member="b", session_id="b")["unfinished"][0]["job"] == job
        shop.work("cancel", "a", job=first["job"])
        review = await call("b", "recover", job=job)
        assert review["status"] == "review"
        await call("b", "cancel", job=job)
        assert "error" in await call("b", "resume", job=job)
        assert not shop.load()["jobs"]

    asyncio.run(scenario())


def test_lost_write_then_finish_reply_and_reconnect(clients):
    shop, call = clients

    async def scenario():
        args = dict(project="atlas", purpose="Add blue")
        await call("a", "start", **args)  # lose the reply, including the job ID
        ctx = await call("a", "", tool="context", app="openbot", member="a")
        job = json.loads(ctx.split("[Workshop · data] ")[-1])["unfinished"][0]["job"]
        assert (await call("a", "start", **args))["job"] == job
        await call("a", "renew", job=job, message="Ready to add blue")
        await call("a", "", tool="write", path=NOTE, content="Blue")  # lose the reply
        assert "error" in await call("b", "recover", job=job)
        assert "Ready to add blue" not in str(await call("b", "status"))
        assert "unfinished" not in shop.identify("openbot", member="a", session_id="other")
        saved = await call("a", "recover", job=job)
        assert saved["checkpoint"] == "Ready to add blue" and saved["changed"] == [NOTE]
        assert saved["next_action"] == "verify_before_retry"
        latest = await call("a", "", tool="read", path=NOTE)
        assert latest["sha"] == shop.store.read(NOTE).sha
        head = shop.store._head()
        await call("a", "finish", job=job, message="Blue saved")  # lose the reply
        assert (await call("a", "finish", job=job)) == {"status": "finish", "job": job}
        assert "error" in await call("b", "recover", job=job)
        assert "error" in await call("a", "cancel", job=job)
        assert shop.store._head() == head
        assert len([x for x in shop.load()["journal"] if "Tamamlandı" in x["text"]]) == 1
        assert not shop.load()["jobs"]
        return job

    job = asyncio.run(scenario())
    reopened = Workshop(Store(shop.store.data))
    assert reopened.work("recover", "a", job=job)["status"] == "finish"
    reopened.store.index.db.close()


def test_recover_before_commit_then_lose_edit_response(clients):
    shop, call = clients
    initial = shop.store.write(NOTE, "Blue")

    async def scenario():
        job = (await call("a", "start", project="atlas", purpose="Append once"))["job"]
        # The connection broke before the edit arrived. The original version is still current.
        before = await call("a", "recover", job=job)
        assert before["changed"] == [] and before["status"] == "active"
        args = dict(tool="edit", path=NOTE, expected_sha=initial.sha, edits=[dict(old="Blue", new="Blue\nYellow")])
        await call("a", "", **args)
        # The next reply was lost after commit. The replacement still contains its old text.
        after = await call("a", "recover", job=job)
        assert after["changed"] == [NOTE] and after["revision"] != before["revision"]
        assert "error" in await call("a", "", **args)
        assert shop.store.read(NOTE).text == "Blue\nYellow"
        assert (await call("a", "finish", job=job))["status"] == "finish"

    asyncio.run(scenario())


def test_recovery_after_expiry_never_bypasses_review(clients):
    shop, _ = clients
    job = shop.work("start", "a", "atlas", ".", "A")["job"]
    shop.work("renew", "a", job=job, message="One step complete")
    with shop.change() as state:
        state["jobs"][job]["expires"] = 1
    assert shop.work("status", "a")["jobs"][0]["status"] == "expired"
    other = shop.work("start", "b", "atlas", "list", "B")
    assert shop.work("recover", "a", job=job)["status"] == "waiting"
    shop.work("finish", "b", job=other["job"])
    review = shop.work("recover", "a", job=job)
    assert review["status"] == "review" and review["checkpoint"] == "One step complete"
    with pytest.raises(StoreError):
        shop.check_write(NOTE, "a")
    with pytest.raises(StoreError):
        shop.work("finish", "a", job=job)
    assert shop.work("resume", "a", job=job, review=review["revision"], message="Checked")["status"] == "active"
    shop.check_write(NOTE, "a")


def test_live_queue_order_and_abandoned_turn(clients):
    shop, _ = clients
    a, b, c = [shop.work("start", sid, "atlas", ".", sid, wait_seconds=5)["job"] for sid in "abc"]
    shop.work("finish", "a", job=a)
    assert shop.work("resume", "c", job=c)["peer"] == b
    assert shop.work("resume", "b", job=b)["status"] == "review"
    assert shop.work("recover", "c", job=c)["peer"] == b
    with shop.change() as state:
        state["jobs"][b]["turn_until"] = 1
    assert shop.work("resume", "c", job=c)["status"] == "review"
    assert shop.work("resume", "b", job=b)["peer"] == c
    assert shop.work("cancel", "b", job=b) == shop.work("cancel", "b", job=b)
    assert shop.work("recover", "b", job=b)["status"] == "cancel"


def test_only_recent_receipts_are_kept_and_session_bound(clients, monkeypatch):
    shop, _ = clients
    monkeypatch.setattr("council.workshop.RECEIPTS", 2)
    ids = []
    for i in range(3):
        job = shop.work("start", "a", "atlas", ".", str(i))["job"]
        ids.append(job)
        shop.work("finish", "a", job=job)
    assert list(shop.load()["closed"]) == ids[1:]
    for sid, job in (("a", ids[0]), ("b", ids[1])):
        with pytest.raises(StoreError):
            shop.work("recover", sid, job=job)
    assert shop.work("finish", "a", job=ids[-1])["status"] == "finish"


def test_reconnect_over_new_mcp_transport_after_restart(tmp_path, monkeypatch):
    from starlette.testclient import TestClient
    from council.server import build

    data = tmp_path / "memory"
    monkeypatch.setenv("COUNCIL_TOKEN", "local-test")
    headers = {"Authorization": "Bearer local-test", "Accept": "application/json, text/event-stream"}

    def connect(client):
        init = client.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
            "protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}}})
        client.headers["mcp-session-id"] = init.headers["mcp-session-id"]
        client.post("/mcp", json={"jsonrpc": "2.0", "method": "notifications/initialized"})

        def call(tool, **kwargs):
            response = client.post("/mcp", json={"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                "params": {"name": "council_" + tool, "arguments": dict(session_id="stable", **kwargs)}})
            assert response.status_code == 200
            raw = next((line[5:] for line in response.text.splitlines() if line.startswith("data:")), response.text)
            text = json.loads(raw)["result"]["content"][0]["text"]
            return text if tool == "context" else json.loads(text)
        return call

    app, store = build(str(data))
    with TestClient(app, base_url="http://127.0.0.1:8765", headers=headers) as client:
        call = connect(client)
        call("context", app="codex")
        approve_scope(Workshop(store), "stable")
        job = call("work", action="start", project="atlas", purpose="List")["job"]
        call("work", action="renew", job=job, message="Prepared")
        call("write", path=NOTE, content="Blue")
        old_transport = client.headers["mcp-session-id"]
    store.index.db.close()

    app, store = build(str(data))
    with TestClient(app, base_url="http://127.0.0.1:8765", headers=headers) as client:
        call = connect(client)
        assert client.headers["mcp-session-id"] != old_transport
        assert job in call("context", app="codex")
        state = call("work", action="recover", job=job)
        assert state["changed"] == [NOTE] and state["checkpoint"] == "Prepared"
        assert call("read", path=NOTE)["sha"] == store.read(NOTE).sha
        assert call("work", action="finish", job=job)["status"] == "finish"
        assert call("work", action="recover", job=job)["status"] == "finish"
        assert not call("work", action="status")["jobs"]
    store.index.db.close()
