"""Delegated work through the real MCP boundary, and work without any approval."""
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
    job = start(call)["job"]
    call("work", action="finish", job=job)
    return job


def test_work_starts_without_asking_anybody_and_stays_in_its_area(client):
    call = client
    assert "error" in call("write", path=PATH, content="A")  # not without a job: two helpers could collide
    job = start(call)["job"]
    for sid in ("", "another"):
        assert "error" in call("write", sid, path=PATH, content="B")
    for bad in ("projects/other/docs/a.md", "projects/atlas/docs2/a.md", "projects/atlas/Docs/a.md",
                "Projects/atlas/docs/a.md", "projects/atlas/docs/../test.md", "projects/atlas.md"):
        assert "error" in call("write", path=bad, content="A")
    assert "sha" in call("write", path=PATH, content="A")
    assert "error" in call("edit", path=PATH, edits=[dict(old="A", new="B")])
    assert start(call, project="other")["status"] == "active"
    call("work", action="finish", job=job)
    assert "error" in call("write", path=PATH, expected_sha=call.shop.store.read(PATH).sha, content="B")


def test_the_same_place_waits_and_nobody_is_told_to_ask_the_user(client):
    start(client)
    client("context", "peer", app="gemini")
    second = start(client, "peer")
    assert second["status"] == "waiting" and second["next_action"] == "resume"
    assert "tell_owner" not in second and "request" not in second
    assert "error" in client("work", "peer", action="ask", project="atlas", purpose="New goal", message="Why")


def test_the_helper_is_told_to_ask_in_the_conversation_and_never_for_a_job():
    from council import hook, server
    text = " ".join(server.INSTRUCTIONS.split())
    assert "never ask the user to approve it" in text
    assert "before deleting, publishing or changing a project's direction" in text
    for said in (text, hook.review_question("s", [])):
        assert "Workshop" not in said and "owner's approval" not in said and "owner approval" not in said


def test_state_of_an_older_version_is_read_without_its_permissions(client):
    call = client
    job = start(call)["job"]
    own = Workshop(call.shop.store).load()["jobs"][job]["owner"]
    state = call.shop.load()
    del state["assignments"]
    state["open"] = False
    state["jobs"][job]["grant"] = "g1"
    old = dict(owner=own, agent="x", project="atlas", area=".", purpose="Plan", at=1, kind="access")
    state["decisions"] = {
        "g1": dict(old, id="g1", status="revoked", until=0),
        "q1": dict(old, id="q1", status="pending"),
        "d1": dict(old, id="d1", owner="w", area="docs/b.md", status="approved", issuer=own, until=9e9,
                   parent_job=job, task=job, required="")}
    call.shop.path.write_text(json.dumps(state), encoding="utf-8")
    assert "sha" in call("write", path=PATH, content="A")  # a withdrawn permission no longer stops the work
    after = json.loads(call.shop.path.read_text(encoding="utf-8"))
    assert list(after["assignments"]) == ["d1"] and after["decisions"] == {} and "open" not in after
    assert "grant" not in after["jobs"][job] and "assignment" not in after["jobs"][job]


def test_a_skill_or_a_disguised_path_cannot_escape_scope(client):
    call = client
    store = call.shop.store
    store.write(PATH, "A")
    original = store._head()
    assert "error" in call("write", path="geri-cekilenler.md", content="new registry")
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


def test_delegation_scope_parent_and_expiry(client):
    call = client
    job = root(call)
    for area in ("docs", ".", "docs/../outside.md"):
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
    with call.shop.change() as state:
        for row in state["assignments"].values():
            row["until"] = 1
    assert "error" in call("write", sid, path=PATH, content="B")
    assert "error" in call("work", sid, action="recover", job=sub)
    assert "error" in start(call, sid, area="docs/a.md")
    assert call("work", sid, action="cancel", job=sub)["status"] == "cancel"


def test_verified_requires_current_changed_note_and_new_marker(client):
    call = client
    job = root(call)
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
    job = root(call)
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


def test_two_workers_without_parent_field_share_learning_origin(client):
    from test_selective_learning import RECIPE
    call = client
    job = root(call)
    for area, source in (("docs/a.md", "Copy files"), ("docs/b.md", "Verify storage")):
        sid = worker(call, job, area)
        sub = start(call, sid, area=area)["job"]
        call("write", sid, path="projects/atlas/" + area, content=source)
        assert "verified" in call("work", sid, action="finish", job=sub)
        assert call("skill", sid, **{**RECIPE, "learned_from": source})["deferred"]
    learning = Learning(call.shop.store)
    assert [r["task"] for r in learning._load()["observations"].values()] == [job]
    assert not learning.skills()
