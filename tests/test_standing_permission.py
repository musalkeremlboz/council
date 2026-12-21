"""The owner is asked once per helper and project, never once per conversation."""
import time

import pytest

from council.store import Store, StoreError
from council.workshop import LEASE, Workshop


@pytest.fixture
def shop(tmp_path):
    w = Workshop(Store(tmp_path))
    w.store.write("projects/atlas/plan.md", "# Plan\n")
    yield w
    w.store.index.db.close()


def talk(shop, sid, member="Plutus", app="openbot", **kwargs):
    """A new conversation of the same helper."""
    shop.identify(app, member=member if app == "openbot" else "", session_id=sid, **kwargs)
    return sid


def start(shop, sid, project="atlas", area="."):
    return shop.work("start", sid, project, area, "Update the plan")


def pending(shop):
    return [d for d in shop.load()["decisions"].values() if d["status"] == "pending"]


def test_one_approval_covers_every_later_conversation(shop, monkeypatch):
    talk(shop, "monday")
    shop.decide(start(shop, "monday", area="plan.md")["request"], "approved")
    shop.work("finish", "monday", job=start(shop, "monday")["job"])
    real = time.time
    monkeypatch.setattr(time, "time", lambda: real() + 90 * 86400)
    talk(shop, "spring")
    assert start(shop, "spring", area="other.md")["status"] == "active"
    shop.check_write("projects/atlas/other.md", "spring")
    assert not pending(shop)


def test_spelling_and_role_do_not_make_the_owner_decide_again(shop):
    talk(shop, "a")
    shop.decide(start(shop, "a")["request"], "approved")
    talk(shop, "b", member="plutus", role="finance")
    assert start(shop, "b")["status"] == "active"


def test_approval_stays_with_that_helper_and_project(shop):
    talk(shop, "a")
    shop.decide(start(shop, "a")["request"], "approved")
    assert start(shop, talk(shop, "b", member="Iris"))["status"] == "approval_required"
    assert start(shop, talk(shop, "c"), project="other")["status"] == "approval_required"


def test_an_open_question_is_shared_and_mentioned_only_once(shop):
    first = start(shop, talk(shop, "a"))
    assert first["tell_owner"] is True
    for sid in ("b", "c"):
        again = start(shop, talk(shop, sid), area="plan.md")
        assert again["request"] == first["request"] and again["tell_owner"] is False
    shop.decide(first["request"], "later")
    assert start(shop, "c")["request"] == first["request"]
    assert len(shop.load()["decisions"]) == 1
    shop.decide(first["request"], "approved")
    assert start(shop, "b")["status"] == "active"


def test_a_no_is_remembered_until_the_owner_changes_it(shop):
    req = start(shop, talk(shop, "a"))["request"]
    shop.decide(req, "declined")
    assert start(shop, talk(shop, "b"))["status"] == "declined"
    assert not pending(shop)
    shop.decide(req, "approved")
    job = start(shop, "b")["job"]
    shop.decide(req, "revoke")
    with pytest.raises(StoreError):
        shop.check_write("projects/atlas/plan.md", "b")
    with pytest.raises(StoreError):
        shop.work("recover", "b", job=job)
    assert start(shop, talk(shop, "c"))["status"] == "declined"


def test_owner_can_turn_the_questions_off(shop):
    asked = start(shop, talk(shop, "a"))["request"]
    refused = start(shop, "a", project="private")["request"]
    shop.decide(refused, "declined")
    shop.decide("all", "open")
    assert shop.overview()["open"] is True
    assert shop.load()["decisions"][asked]["status"] == "approved"
    shop.work("finish", "a", job=start(shop, "a")["job"])
    assert start(shop, talk(shop, "b", member="Iris"), project="new")["status"] == "active"
    assert start(shop, "a", project="private")["status"] == "declined"
    auto = next(d for d in shop.load()["decisions"].values() if d["project"] == "new")
    shop.decide(auto["id"], "revoke")
    assert start(shop, talk(shop, "c", member="Iris"), project="new")["status"] == "declined"
    shop.decide("all", "ask")
    assert shop.overview()["open"] is False
    assert start(shop, talk(shop, "d", member="Iris"), project="third")["status"] == "approval_required"
    assert start(shop, talk(shop, "e"))["status"] == "active"


def test_direction_questions_still_reach_the_owner_when_open(shop):
    shop.decide("all", "open")
    agent = shop.identify("codex", session_id="x")["agent"]
    assert shop.ask(agent, "atlas", "Change the goal", "A new plan")["status"] == "pending"


def test_a_delegated_worker_stays_inside_its_file_even_when_open(shop):
    shop.decide("all", "open")
    job = start(shop, talk(shop, "lead", app="codex"))["job"]
    sid = shop.assign("lead", job, "openbot", "Iris", "a.md", "Write")["session_id"]
    with pytest.raises(StoreError):
        start(shop, sid, project="other")
    with pytest.raises(StoreError):
        start(shop, sid, area="b.md")
    with pytest.raises(StoreError):
        shop.check_write("core.md", sid)


def test_a_waiting_question_never_becomes_a_delegated_grant(shop):
    asked = start(shop, talk(shop, "iris", member="Iris"), area="a.md")["request"]
    lead = talk(shop, "lead", app="codex")
    shop.decide(start(shop, lead)["request"], "approved")
    shop.assign(lead, start(shop, lead)["job"], "openbot", "Iris", "a.md", "Write")
    assert shop.load()["decisions"][asked]["status"] == "pending"


def test_an_old_day_long_grant_is_not_made_permanent(shop):
    talk(shop, "a")
    req = start(shop, "a")["request"]
    with shop.change() as state:  # as 0.5.3 stored it
        state["decisions"][req].update(status="approved", until=time.time() + 60, decided=time.time())
    assert start(shop, "a")["status"] == "active"
    assert start(shop, talk(shop, "b"))["status"] == "approval_required"


def test_chatting_does_not_hold_the_project_but_writing_does(shop, monkeypatch):
    shop.decide("all", "open")
    job = start(shop, talk(shop, "a"))["job"]
    before = shop.load()["jobs"][job]["expires"]
    real = time.time
    monkeypatch.setattr(time, "time", lambda: real() + 600)
    assert shop.reconnect("a")[0]["status"] == "active"
    assert shop.load()["jobs"][job]["expires"] == before
    store = shop.store
    store.write_guard = lambda p: shop.check_write(p, "a")
    store.before_write = shop.prepare_write
    store.after_write = lambda p, sha: shop.record_write(p, "a", sha)
    store.write("projects/atlas/new.md", "x")
    assert shop.load()["jobs"][job]["expires"] > before + 500
    store.write_guard = store.before_write = store.after_write = None
    monkeypatch.setattr(time, "time", lambda: real() + 600 + LEASE + 5)
    assert start(shop, talk(shop, "b", member="Iris"))["status"] == "active"


def recipe(shop, sid, name="Check archive", when="Copying files", steps="Read the target."):
    from council.learn import Learning
    return Learning(shop.store).propose_skill(name=name, when=when, steps=steps,
                                              learned_from="Incomplete copy", session=sid, basis="requested",
                                              evidence="The user asked to keep this")


def test_never_ask_also_covers_a_skill_the_user_asked_for(shop):
    talk(shop, "a")
    waiting = recipe(shop, "a")
    assert waiting["status"] == "pending"
    unwanted = ("Greet the guests", "Somebody visits", "Offer tea.")
    refused = recipe(shop, "a", *unwanted)["decision"]
    shop.decide(refused, "declined")
    shop.decide("all", "open")
    assert recipe(shop, "a")["path"] == "skills/check-archive.md"
    assert recipe(shop, "a", "Name the folders", "A new customer arrives", "Use the year first.")["path"]
    assert recipe(shop, "a", *unwanted)["reason"] == "owner_declined"
    assert not pending(shop)


def test_the_helper_is_told_not_to_repeat_the_question():
    from council import hook, server
    text = " ".join(server.INSTRUCTIONS.split())
    assert "mention it to the user at most once" in text and "Wait for owner approval if required" not in text
    assert "Corrections, flags and feedback need no job" in text
    assert "Project writes need an active" not in hook.review_question("s", [])
