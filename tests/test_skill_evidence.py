"""Owner decisions, duplicate proposals and observed reuse through real MCP calls."""
from concurrent.futures import ThreadPoolExecutor
import datetime as dt

from council import learn
from council.learn import Learning
from council.workshop import Workshop
from tests.test_selective_learning import agent, start, RECIPE, EXCEPTION, NOTE


def test_request_is_one_time_and_bound_to_a_preview(agent):
    shop = Workshop(agent.store)
    proposal = dict(**NOTE, **EXCEPTION, session_id="alpha")
    assert "error" in agent(**proposal)
    for sid in ("alpha", "beta"):
        shop.identify("codex", session_id=sid)
    out = agent(**proposal)
    assert out["reason"] == "owner_required" and not Learning(agent.store).skills()
    uid = out["decision"]
    assert agent(**proposal)["decision"] == uid
    assert shop.load()["decisions"][uid]["preview"]["steps"] == NOTE["steps"]
    shop.decide(uid, "later")
    assert agent(**proposal)["decision"] == uid
    shop.decide(uid, "approved")
    for change in (dict(steps="Different action"), dict(session_id="beta"), dict(kind="lesson"),
                   dict(pitfalls="Do not omit"), dict(learned_from="Different source")):
        other = agent(**{**proposal, **change})
        assert other["deferred"] and other["decision"] != uid
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda _: agent(**proposal), range(2)))
    assert sum("sha" in r for r in results) == 1
    assert shop.load()["decisions"][uid]["status"] == "used"
    assert Learning(agent.store)._load()["ledger"][-1]["approval"] == uid
    agent("council_unlearn", session_id="alpha")
    assert agent(**proposal)["deferred"]


def test_request_rejection_expiry_and_scope(agent):
    shop = Workshop(agent.store)
    shop.identify("codex", session_id="s")
    req = dict(**NOTE, **EXCEPTION, session_id="s")
    assert "error" in agent(**req, project="private")
    assert not shop.load()["decisions"]
    uid = agent(**req)["decision"]
    shop.decide(uid, "declined")
    assert agent(**req)["reason"] == "owner_declined"
    assert len(shop.load()["decisions"]) == 1
    uid = agent(**{**req, "name":"Other"})["decision"]
    shop.decide(uid, "approved")
    with shop.change() as state:
        state["decisions"][uid]["until"] = 0
    assert agent(**{**req, "name":"Other"})["deferred"]
    assert not Learning(agent.store).skills()


def test_renamed_shared_work_and_independent_repeat(agent):
    a = start(agent, "a", "Move")["job"]
    b = start(agent, "b", "Read", parent=a)["job"]
    assert agent(**RECIPE, session_id="a", job=a)["deferred"]
    other = dict(RECIPE, name="Başka ad", steps="1. Önce hedefteki dosyayı doğrula!",
                 when="Arşiv başka diske taşınırken.")
    assert agent(**other, session_id="b", job=b)["deferred"]
    l = Learning(agent.store)
    assert len(l._load()["observations"]) == 1
    c = start(agent, "c", "Separate archive")["job"]
    made = agent(**other, session_id="c", job=c)
    assert made["path"] and not l._load()["observations"]
    for changes in (dict(steps="Önce hedefteki dosyayı doğrula ve doğrulamayı kaydet."),
                    dict(when="Başka diske arşiv taşınırken", steps="Hedefteki dosyayı önce doğrula")):
        assert agent(**{**RECIPE, **changes})["similar"] == made["path"]
    assert agent(**{**RECIPE, "steps": "Hedefte yedek klasörü oluştur."})["deferred"]


def test_review_separates_open_application_and_result(agent, monkeypatch):
    now = learn.now_local()
    monkeypatch.setattr(learn, "now_local", lambda: now)
    l = Learning(agent.store)
    path = l.write_skill(**NOTE, session="creator")["path"]
    assert not l.review()
    now += dt.timedelta(days=31)
    assert l.review()[0]["reason"] == "unopened"
    agent("council_read", path=path, session_id="reader")
    row = l.review()[0]
    assert row["reason"] == "unused" and row["opened"] and not row["applied"]
    for outcome, reason in [("applied", "unconfirmed"), ("helped", None)]:
        agent("council_skill_feedback", name=path, outcome=outcome, session_id="reader")
        assert (l.review()[0]["reason"] if l.review() else None) == reason
    assert agent.store.exists(path)


def test_feedback_for_shared_job_counts_once(agent):
    a = start(agent, "a", "Transfer")["job"]
    b = start(agent, "b", "Read", parent=a)["job"]
    l = Learning(agent.store)
    path = l.write_skill(**NOTE, session="creator")["path"]
    for sid, job in (("a", a), ("b", b)):
        agent("council_read", path=path, session_id=sid)
        for outcome in ("applied", "helped"):
            result = agent("council_skill_feedback", name=path, outcome=outcome, session_id=sid, job=job)
            assert result["status"] == "candidate"
    assert len(l._load()["feedback"]) == 2
    assert "error" in agent("council_skill_feedback", name=path, outcome="wrong", session_id="a", job=b)


def test_edit_cannot_duplicate_another_recipe(agent):
    l = Learning(agent.store)
    first = l.write_skill(**NOTE)
    other = l.write_skill("Download", "Missing local file", "Download from the server", "Offline")
    result = agent(**{**NOTE, "name": "Download"}, expected_sha=other["sha"])
    assert result["similar"] == first["path"]
    assert agent.store.read(other["path"]).sha == other["sha"]


def test_creator_and_teammate_cannot_establish_their_own_skill(agent):
    a = start(agent, "a", "Move")["job"]
    b = start(agent, "b", "Check", parent=a)["job"]
    path = agent.approved(**NOTE, **EXCEPTION, session_id="a", job=a)["path"]
    l = Learning(agent.store)
    for sid, job in (("a", a), ("b", b)):
        l.feedback(path, "helped", sid, job=job)
    assert not l._load()["skills"][path]["helped"]
    assert len(l._load()["feedback"]) == 1
