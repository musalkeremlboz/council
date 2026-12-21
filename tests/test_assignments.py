"""Check the actual MCP boundary with an independent workshop owner."""
import asyncio
import json
import re

import pytest
from conftest import built
from test_openbot_api import fake, folder  # noqa: F401

from council import openbot_api
from council.learn import Learning
from council.workshop import Workshop

PATH = "projects/atlas/docs/a.md"


@pytest.fixture
def client(tmp_path, monkeypatch):
    _, store, mcp = built(tmp_path / "memory", monkeypatch)

    def call(tool, sid="lead", **args):
        out = asyncio.run(mcp.call_tool("council_" + tool, dict(session_id=sid, **args)))
        text = out.content[0].text
        return text if tool == "context" else json.loads(text)

    call.shop = Workshop(store)
    def reply():
        res = asyncio.run(mcp.call_tool("council_agent_reply", dict(agent="Hephaistos", delivery="d1")))
        return json.loads(res.content[0].text)
    call.reply = reply
    call("context", app="codex")
    yield call
    store.index.db.close()


def start(call, sid="lead", project="atlas", area="docs", **args):
    return call("work", sid, action="start", project=project, area=area, purpose="Check", wait_seconds=0, **args)


def root(call):
    grant = start(call)["request"]
    call.shop.decide(grant, "approved")
    job = start(call)["job"]
    call("work", action="finish", job=job)
    return grant, job


def test_owner_must_approve_real_access_and_active_lease(client):
    call = client
    decision = call("work", action="ask", project="atlas", purpose="Approval", message="Plan")
    call.shop.decide(decision["id"], "approved")
    req = start(call)
    assert req["status"] == "approval_required" and req["request"] == start(call)["request"]
    assert "error" in call("work", action="approved", job=req["request"])
    assert "error" in call("write", path=PATH, content="A")
    call.shop.decide(req["request"], "approved")
    assert "error" in call("write", path=PATH, content="A")
    assert start(call, area=".")["status"] == "approval_required"
    assert start(call, project="other")["status"] == "approval_required"
    job = start(call)["job"]
    for sid in ("", "another"):
        assert "error" in call("write", sid, path=PATH, content="B")
    for bad in ("projects/other/docs/a.md", "projects/atlas/docs2/a.md", "projects/atlas/Docs/a.md",
                "Projects/atlas/docs/a.md", "projects/atlas/docs/../test.md", "projects/atlas.md"):
        assert "error" in call("write", path=bad, content="A")
    assert "sha" in call("write", path=PATH, content="A")
    assert "error" in call("edit", path=PATH, edits=[dict(old="A", new="B")])
    call("work", action="finish", job=job)
    assert "error" in call("write", path=PATH, expected_sha=call.shop.store.read(PATH).sha, content="B")


def test_metadata_and_observations_cannot_escape_scope(client):
    call = client
    store = call.shop.store
    store.write(PATH, "A")
    original = store._head()
    assert "error" in call("flag", path=PATH, why="Old")
    assert "error" in call("recall", action="retract", path="projects/atlas/", why="Ended")
    assert "error" in call("write", path="geri-cekilenler.md", content="new registry")
    assert "error" in call("rule", project="atlas", text="Use red")
    assert "error" in call("experience", project="atlas", stance="Plan", reason="Test", outcome="OK")
    assert "error" in call("skill", project="atlas", name="Archive", when="When archiving files",
                           steps="Check totals", learned_from="Copy failed", reuse="likely",
                           necessity="critical", next_use="During every monthly archive",
                           benefit="Detect lost backup files early")
    assert not Learning(store)._load().get("observations")
    assert original == store._head()
    assert call("read", path=PATH)["text"] == "A"
    try:
        (store.vault / "shortcut").symlink_to(store.vault / "projects/atlas/docs", target_is_directory=True)
    except OSError:
        pytest.skip("symlinks unavailable")
    assert "error" in call("write", path="shortcut/new.md", content="A")


def worker(call, job, area="docs/a.md", required=""):
    return call("work", action="assign", job=job, target_app="gemini", area=area,
                purpose="Check", required=required)["session_id"]


def test_delegation_scope_parent_and_revoke(client):
    call = client
    grant, job = root(call)
    call("context", "peer", app="gemini")
    assert "error" in start(call, "peer", parent_job=job)
    for area in ("other/a.md", "docs", ".", "docs/../outside.md"):
        assert "error" in call("work", action="assign", target_app="gemini", area=area, job=job, purpose="Check")
    sid = worker(call, job)
    assert "error" in call("context", sid, app="chatgpt")
    assert "error" in start(call, sid, project="previous", area="docs/a.md")
    assert "error" in start(call, sid, area="docs/b.md")
    assert "error" in start(call, sid, area="docs/a.md", parent_job="other")
    sub = start(call, sid, area="docs/a.md")["job"]
    assert call.shop.learning_task(sid, "atlas", "") == job
    assert "error" in call("work", sid, action="assign", target_app="gemini", area="docs/a.md",
                           job=sub, purpose="Pass")
    assert "error" in call("write", sid, path=PATH.replace("a.md", "b.md"), content="B")
    assert "error" in call("write", sid, path=PATH.replace("atlas", "previous"), content="B")
    call.shop.decide(grant, "revoke")
    assert "error" in call("write", sid, path=PATH, content="B")
    assert "error" in call("work", sid, action="recover", job=sub)
    assert "error" in start(call, sid, area="docs/a.md")
    assert call("work", sid, action="cancel", job=sub)["status"] == "cancel"


def test_verified_requires_current_changed_note_and_new_marker(client):
    call = client
    _, job = root(call)
    store = call.shop.store
    sha = store.write(PATH, "A").sha
    sid = worker(call, job, required="Blue")
    sub = start(call, sid, area="docs/a.md")["job"]

    def finish():
        return call("work", sid, action="finish", job=sub)

    assert "error" in finish()
    for content in ("A", "  ", "Missing", "Blue Blue"):
        sha = call("write", sid, path=PATH, content=content, expected_sha=sha)["sha"]
        assert "error" in finish()
    sha = call("write", sid, path=PATH, content="Blue", expected_sha=sha)["sha"]
    changed = store.write(PATH, "Blue changed", sha)
    assert "error" in finish()
    sha = call("write", sid, path=PATH, content="Blue checked", expected_sha=changed.sha)["sha"]
    receipt = finish()
    assert receipt["verified"] == dict(path=PATH, sha=sha)
    assert receipt == finish() == call("work", sid, action="recover", job=sub)
    assert start(call, sid, area="docs/a.md") == receipt
    assert call.shop.learning_task(sid, "", "") == job
    assert "error" in call("write", sid, path=PATH, content="Changed", expected_sha=sha)


def test_openbot_answer_alone_is_not_a_delivery(client, fake, folder, monkeypatch):  # noqa: F811
    monkeypatch.setenv(openbot_api.ENV, str(folder))
    monkeypatch.setattr(openbot_api, "POLL", 0.01)
    call = client
    _, job = root(call)
    fake.statuses["d1"] = ["completed"]
    args = dict(job=job, agent="Hephaistos", area="docs/a.md", required="Blue", text="Finish")
    result = call("agent_send", **args)
    assert result["status"] == "unverified" and "answer" not in result
    sid = re.search(r"session_id=([a-f0-9]{32})", fake.bodies[0]["text"])[1]
    assert sid not in str(result)
    sub = start(call, sid, area="docs/a.md")["job"]
    sha = call("write", sid, path=PATH, content="Blue")["sha"]
    call("work", sid, action="finish", job=sub)
    reply = call.reply()
    assert reply["verified"] == dict(path=PATH, sha=sha)


def test_expired_owner_grant_needs_approval_and_review(client):
    call = client
    req = start(call)["request"]
    call.shop.decide(req, "approved")
    job = start(call)["job"]
    with call.shop.change() as state:
        state["decisions"][req]["until"] = 1
    assert "error" in call("write", path=PATH, content="Denied")
    assert "error" in call("work", action="renew", job=job)
    retry = start(call)
    assert retry["status"] == "approval_required"
    call.shop.decide(retry["request"], "approved")
    review = start(call)
    assert review["status"] == "review" and review["job"] == job
    assert "error" in call("write", path=PATH, content="Denied")
    assert call("work", action="resume", job=job, review=review["revision"], message="Checked")["status"] == "active"
    assert "sha" in call("write", path=PATH, content="Done")


def test_two_workers_without_parent_field_share_learning_origin(client):
    from test_selective_learning import RECIPE
    call = client
    _, job = root(call)
    for area, source in (("docs/a.md", "Copy files"), ("docs/b.md", "Verify storage")):
        sid = worker(call, job, area)
        sub = start(call, sid, area=area)["job"]
        call("write", sid, path="projects/atlas/" + area, content=source)
        assert "verified" in call("work", sid, action="finish", job=sub)
        assert call("skill", sid, **{**RECIPE, "learned_from": source})["deferred"]
    learning = Learning(call.shop.store)
    assert [r["task"] for r in learning._load()["observations"].values()] == [job]
    assert not learning.skills()
