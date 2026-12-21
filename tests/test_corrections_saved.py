"""What the user corrects is saved without a job. Project notes and the main notes stay protected."""
import asyncio
import json

import pytest
from conftest import built

from council.learn import Learning
from council.workshop import Workshop

PLAN = "projects/atlas/plan.md"
RULES = "projects/atlas/rules.md"


@pytest.fixture
def client(tmp_path, monkeypatch):
    _, store, mcp = built(tmp_path / "memory", monkeypatch)
    store.write(PLAN, "# Plan\nold\n")

    def call(tool, sid="talk", **args):
        out = asyncio.run(mcp.call_tool("council_" + tool, dict(session_id=sid, **args)))
        text = out.content[0].text
        return text if tool == "context" else json.loads(text)

    call.store, call.shop = store, Workshop(store)
    call("context", app="openbot", member="Plutus")
    yield call
    store.index.db.close()


def lead_and_worker(call):
    call.shop.decide("all", "open")
    call("context", "lead", app="codex")
    job = call("work", "lead", action="start", project="atlas", purpose="Lead")["job"]
    return call("work", "lead", action="assign", job=job, target_app="gemini", area="plan.md",
                purpose="Write")["session_id"]


def test_a_correction_needs_no_job(client):
    assert client("rule", project="atlas", text="Use short titles")["path"] == RULES
    assert "Use short titles" in client.store.read(RULES).text
    assert "undone" in client("unlearn")


def test_feedback_a_flag_and_an_experience_need_no_job(client):
    skill = Learning(client.store).write_skill("Check the plan", "When a plan changes", "1. Read it", "It was wrong",
                                               project="atlas")["path"]
    assert client("skill_feedback", name=skill, outcome="helped")["path"] == skill
    assert "error" not in client("flag", path=PLAN, why="Prices are old")
    assert "error" not in client("experience", project="atlas", stance="Measured", reason="It moved", outcome="Fixed")
    assert "error" not in client("recall", path="projects/atlas/", action="retract", why="The user closed it")


def test_feedback_is_not_lost_while_the_helper_waits_for_its_turn(client):
    skill = Learning(client.store).write_skill("Check the plan", "When a plan changes", "1. Read it", "It was wrong",
                                               project="atlas")["path"]
    client.shop.decide("all", "open")
    client("context", "other", app="codex")
    client("work", "other", action="start", project="atlas", purpose="Whole project")
    assert client("work", action="start", project="atlas", purpose="Mine", wait_seconds=0)["status"] == "waiting"
    assert client("skill_feedback", name=skill, outcome="not_helped")["path"] == skill


def test_a_skill_needs_permission_in_the_project_but_no_running_job(client):
    recipe = dict(name="Check the plan", when="When a plan changes", steps="1. Read it", learned_from="It was wrong",
                  project="atlas", basis="requested", evidence="Save this")
    assert "no permission" in client("skill", **recipe)["error"]
    client.shop.decide(client("work", action="start", project="atlas", purpose="Mine")["request"], "approved")
    job = client("work", action="start", project="atlas", purpose="Mine")["job"]
    client("work", action="finish", job=job)
    client.shop.decide(client("skill", **recipe)["decision"], "approved")
    assert client("skill", **recipe)["path"] == "projects/atlas/skills/check-the-plan.md"


def test_a_project_note_still_needs_an_active_job(client):
    assert "error" in client("write", path="projects/atlas/new.md", content="x")
    sha = client.store.read(PLAN).sha
    assert "error" in client("edit", path=PLAN, edits=[dict(old="old", new="new")], expected_sha=sha)


def test_a_project_the_owner_closed_takes_nothing_from_that_helper(client):
    req = client("work", action="start", project="atlas", purpose="Mine")["request"]
    client.shop.decide(req, "declined")
    assert "error" in client("rule", project="atlas", text="Use short titles")
    assert "error" in client("flag", path=PLAN, why="Old")
    assert not client.store.exists(RULES)


def test_a_delegated_worker_cannot_touch_the_main_notes_or_other_projects(client):
    sid = lead_and_worker(client)
    client("context", sid, app="gemini")
    for path in ("core.md", "rules.md", "threads.md", "Core.md"):
        note = client.store.read(path.lower())
        assert "error" in client("write", sid, path=path, content=note.text + "x", expected_sha=note.sha)
    assert "error" in client("rule", sid, text="Use short titles")
    assert "error" in client("rule", sid, project="atlas", text="Use short titles")
    assert "error" in client("write", sid, path="notes.md", content="x")
    assert "error" not in client("session", sid, label="Worker", body="Done")


def test_a_main_note_is_read_before_it_is_changed(client):
    for path in ("core.md", "rules.md", "threads.md"):
        note = client.store.read(path)
        edits = [dict(old=note.text, new=note.text + "\nMore\n")]
        assert "council_read" in client("edit", path=path, edits=edits)["error"]
        assert "sha" in client("edit", path=path, edits=edits, expected_sha=note.sha)


def test_a_main_note_cannot_lose_most_of_its_lines_at_once(client):
    lines = [f"- fact {i}" for i in range(20)]
    seed = client.store.read("core.md")
    full = client("write", path="core.md", content="\n".join(lines), expected_sha=seed.sha)["sha"]
    assert "error" in client("write", path="core.md", content="- fact 1\n- new", expected_sha=full)
    assert "error" in client("edit", path="core.md", edits=[dict(old="\n".join(lines), new="- new")], expected_sha=full)
    assert client.store.read("core.md").sha == full
    assert "sha" in client("write", path="core.md", content="\n".join(lines[:15] + ["- new"]), expected_sha=full)
