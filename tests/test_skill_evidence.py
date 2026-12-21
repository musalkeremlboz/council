"""Requested skills, duplicate proposals and observed reuse through real MCP calls."""
from concurrent.futures import ThreadPoolExecutor

from council.learn import Learning
from council.workshop import Workshop
from tests.test_selective_learning import agent, start, RECIPE, EXCEPTION, NOTE


def test_a_skill_the_user_asked_for_is_saved_at_once(agent):
    proposal = dict(**NOTE, **EXCEPTION, session_id="alpha")
    Workshop(agent.store).identify("codex", session_id="alpha")
    assert "error" in agent(**{**proposal, "evidence": ""})  # the user's words are the reason
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda _: agent(**proposal), range(2)))
    assert sum("sha" in r for r in results) == 1 and sum("similar" in r for r in results) == 1
    assert len(Learning(agent.store).skills()) == 1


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
    path = agent(**NOTE, **EXCEPTION, session_id="a", job=a)["path"]
    l = Learning(agent.store)
    for sid, job in (("a", a), ("b", b)):
        l.feedback(path, "helped", sid, job=job)
    assert not l._load()["skills"][path]["helped"]
    assert len(l._load()["feedback"]) == 1
