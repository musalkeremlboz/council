import asyncio
import datetime as dt
import json
from concurrent.futures import ThreadPoolExecutor

import pytest

from council import learn
from council.learn import Learning
from council.usage import Usage
from council.workshop import Workshop
from tests.conftest import approve_scope, built

NOTE = dict(name="Dosya taşıma", when="Arşiv başka diske taşınırken",
            steps="Önce hedefteki dosyayı doğrula.", learned_from="Kopya yarım kaldı.")
VALUE = dict(reuse="likely", necessity="useful", next_use="Her ay arşiv harici diske aktarılıyor.",
             benefit="Eksik kopyayı kaynağı kaldırmadan önce yakalar.")
RECIPE = {**NOTE, **VALUE}
EXCEPTION = dict(basis="requested", evidence="Kullanıcı bu yöntemi saklamamı istedi.")


@pytest.fixture
def agent(tmp_path, monkeypatch):
    _, store, mcp = built(tmp_path / "data", monkeypatch)

    def call(tool="council_skill", **args):
        text = asyncio.run(mcp.call_tool(tool, args)).content[0].text
        return text if tool == "council_context" else json.loads(text)

    def approved(**args):
        sid = args.setdefault("session_id", "owner-test")
        shop = Workshop(store)
        from council.workshop import key
        if key(sid) not in shop.load().get("sessions", {}):
            shop.identify("codex", session_id=sid)
        pending = call(**args)
        assert pending["reason"] == "owner_required"
        shop.decide(pending["decision"], "approved")
        return call(**args)

    call.approved = approved
    call.store = store
    return call


def test_repetition_requires_independent_sessions_and_scopes(agent):
    first = start(agent, "alpha", "First", area="skills", project="x")
    for sid in ("alpha", "alpha", ""):
        out = agent(**RECIPE, project="x", session_id=sid)
        assert out.get("deferred") and "path" not in out and "display" not in out
    assert not Learning(agent.store).skills()
    start(agent, "beta", "Independent", area="skills", project="y")
    assert agent(**RECIPE, project="y", session_id="beta")["deferred"]
    assert "error" in agent(**RECIPE, project="x", session_id="beta")
    later = {**RECIPE, "learned_from": "Başka bir arşivde hedef disk doldu."}
    assert agent(**later, project="x", session_id="alpha")["deferred"]
    agent("council_work", session_id="alpha", action="finish", job=first["job"])
    start(agent, "beta", "Second", area="skills", project="x")
    made = agent(**later, project="x", session_id="beta")
    assert made["path"] == "projects/x/skills/dosya-tasima.md"
    assert "sha" in made
    other = {**RECIPE, "name": "Önce doğrula"}
    assert agent(**other, project="x", session_id="gamma", **EXCEPTION)["similar"] == made["path"]
    assert len(Learning(agent.store).skills()) == 1
    assert agent(**RECIPE, project="x", session_id="beta", expected_sha=made["sha"])["sha"]


def start(agent, sid, purpose, parent="", area=None, project="atlas"):
    agent("council_context", app="openbot", member=sid, session_id=sid)
    approve_scope(Workshop(agent.store), sid, project)
    return agent("council_work", session_id=sid, action="start", project=project,
                 area=area or sid, purpose=purpose, parent_job=parent, wait_seconds=0)


def test_shared_assignment_counts_once_through_handoffs_and_finish(agent):
    root = start(agent, "alpha", "Move archives")["job"]
    peer = start(agent, "beta", "  MOVE  archives ")["job"]
    assert agent(**RECIPE, session_id="alpha", job=root)["deferred"]
    assert agent("council_work", action="finish", session_id="alpha", job=root)["status"] == "finish"
    child = start(agent, "gamma", "Verify target", parent=root)["job"]
    grandchild = start(agent, "delta", "Check sizes", parent=child)["job"]
    for sid, job in (("beta", peer), ("gamma", child), ("delta", grandchild)):
        assert agent("council_work", action="finish", session_id=sid, job=job)["status"] == "finish"
        proposal = {**RECIPE, "name": f"Verify archive {sid}", "learned_from": f"My part was {sid}"}
        result = agent(**proposal, session_id=sid)
        assert result.get("deferred") and "display" not in result
        assert agent(**proposal, session_id=sid, job=job)["deferred"]
    learning = Learning(agent.store)
    state = learning._load()
    assert not learning.skills() and not state.get("ledger") and len(state["observations"]) == 1
    assert RECIPE["learned_from"] not in json.dumps(state, ensure_ascii=False)
    # Same procedure, project and purpose but a new assignment after the first one ended.
    later = start(agent, "epsilon", "Move archives")["job"]
    made = agent(**RECIPE, session_id="epsilon", job=later)
    assert made["status"] == "candidate"
    assert agent(**RECIPE, session_id="delta")["similar"] == made["path"]
    assert len(learning.skills()) == 1 and len(learning._load()["ledger"]) == 1
    assert not learning._load()["observations"]
    agent("council_unlearn", session_id="epsilon")
    assert agent(**RECIPE, session_id="epsilon", job=later)["deferred"]


def test_scoped_proposal_cannot_borrow_or_reassign_a_job(agent):
    root = start(agent, "a", "Prepare", area="skills")["job"]
    child = start(agent, "b", "Review", parent=root)["job"]
    other = start(agent, "b", "Other work", area="other")["job"]
    assert "error" in start(agent, "b", "Review", parent=other)
    assert "error" in start(agent, "c", "Review", parent=root, project="elsewhere")
    assert "error" in start(agent, "c", "Review", parent="unknown")
    assert "error" in agent(**RECIPE, session_id="b", project="atlas")
    for job, project in [(root, "atlas"), (child, "elsewhere"), ("unknown", "atlas")]:
        assert "error" in agent(**RECIPE, session_id="b", project=project, job=job)
    assert not Learning(agent.store)._load().get("observations")
    assert agent(**RECIPE, session_id="a", project="atlas")["deferred"]
    agent("council_work", session_id="a", action="finish", job=root)
    start(agent, "b", "Write", area="skills", parent=child)
    assert agent(**RECIPE, session_id="b", project="atlas", job=child)["deferred"]
    assert agent(**RECIPE, session_id="b", project="atlas", job=other)["path"].startswith("projects/atlas/")


def test_concurrent_shared_proposals_and_independent_retry(agent):
    w = Workshop(agent.store)
    sessions = [f"shared-long-session-{i}" for i in range(10)]
    for sid in sessions:
        w.identify("openbot", member=sid, session_id=sid)
        approve_scope(w, sid)
        w.work("start", sid, "atlas", sid, "Archive move")

    def propose(sid):
        args = {**RECIPE, "learned_from": f"Archive step {sid}"}
        return Learning(agent.store).propose_skill(**args, session=sid)

    with ThreadPoolExecutor(5) as pool:
        assert all(r.get("deferred") for r in pool.map(propose, sessions))
    learning = Learning(agent.store)
    assert not learning.skills() and len(learning._load()["observations"]) == 1
    later = "shared-long-session-later"
    w.identify("codex", session_id=later)
    approve_scope(w, later)
    w.work("start", later, "atlas", "later", "Independent archive")
    with ThreadPoolExecutor(5) as pool:
        results = list(pool.map(propose, [later] * 5))
    assert sum("path" in r for r in results) == 1
    assert sum("similar" in r for r in results) == 4
    assert len(learning._load()["ledger"]) == 1


def test_old_observation_without_origin_needs_fresh_evidence(agent):
    assert agent(**RECIPE, session_id="a")["deferred"]
    learning = Learning(agent.store)
    state = learning._load()
    token = next(iter(state["observations"]))
    state["observations"][token] = "old-session"
    learning._save(state)
    assert agent(**RECIPE, session_id="b")["deferred"]
    same = {**RECIPE, "learned_from": "  KOPYA   YARIM KALDI! "}
    assert agent(**same, session_id="c")["deferred"]
    assert agent.approved(**RECIPE, session_id="c", **EXCEPTION)["status"] == "candidate"


def test_waiting_cancelled_or_untracked_peer_cannot_confirm_a_known_task(agent):
    root = start(agent, "a", "Copy", area="archive")["job"]
    step = start(agent, "b", "Check", parent=root, area="archive")
    assert step["status"] == "waiting"
    assert agent(**RECIPE, session_id="a")["deferred"]
    for extra in ({}, {"job": step["job"]}):
        assert "error" in agent(**RECIPE, session_id="b", **extra)
    agent("council_work", session_id="b", action="cancel", job=step["job"])
    assert "error" in agent(**RECIPE, session_id="b", job=step["job"])
    copy = {**RECIPE, "learned_from": "Another description of the same case"}
    assert agent(**copy, session_id="c")["deferred"]
    assert not Learning(agent.store).skills()


def test_explicit_or_costly_and_no_unverified_shortcut(agent):
    assert "error" in agent(**RECIPE, basis="requested")
    assert "error" in agent(**RECIPE, basis="costly", evidence="password=abc123456789")
    assert "error" in agent(**RECIPE, basis="automatic")
    assert agent(**RECIPE, kind="lesson", new_lesson=True)["deferred"]
    saved = agent(**{**RECIPE, "necessity": "critical"}, basis="costly",
                  evidence="Tek kopyanın kaybı geri alınamaz.", session_id="one")
    assert agent.store.exists(saved["path"])
    start(agent, "writer", "Save", area="skills", project="a")
    assert agent.approved(**RECIPE, kind="lesson", **EXCEPTION, project="a", session_id="writer")["path"]


@pytest.mark.parametrize("changes,reason", [
    ({"next_use": ""}, "assessment_required"),
    ({"benefit": "  "}, "assessment_required"),
    ({"reuse": "unlikely", "necessity": "critical"}, "low_value"),
    ({"necessity": "low"}, "low_value"),
    ({"reuse": "possible"}, "uncertain_reuse"),
    ({"next_use": NOTE["when"]}, "weak_rationale"),
    ({"benefit": VALUE["next_use"]}, "weak_rationale"),
    ({"benefit": NOTE["steps"]}, "weak_rationale"),
    ({"benefit": "Çok gerekli olabilir"}, "weak_rationale"),
    ({"next_use": "Later later later."}, "weak_rationale"),
    ({"kind": "lesson", "new_lesson": True, "necessity": "low"}, "low_value"),
])
def test_weak_proposals_never_count_toward_reuse(agent, changes, reason):
    head = agent.store._head()
    for sid in ("first", "second"):
        result = agent(**{**RECIPE, **changes, "learned_from": sid}, session_id=sid)
        assert result.get("deferred") and result["reason"] == reason
        assert "path" not in result and "display" not in result
    assert agent.store._head() == head and not Learning(agent.store)._load()
    assert agent(**RECIPE, session_id="third")["reason"] == "first_use"


def test_each_use_is_reviewed_and_only_an_accepted_rationale_is_recorded(agent):
    l = Learning(agent.store)
    assert agent(**NOTE, session_id="legacy")["reason"] == "assessment_required"
    assert not l._load()
    assert agent(**RECIPE, session_id="one")["reason"] == "first_use"
    state = l._load()
    assert VALUE["next_use"] not in json.dumps(state, ensure_ascii=False)
    later = {**RECIPE, "learned_from": "İkinci disk aktarımında dosya eksildi."}
    assert agent(**{**later, "necessity": "low"}, session_id="two")["reason"] == "low_value"
    assert l._load() == state
    assert agent(**later, session_id="two")["deferred"]
    start(agent, "one", "Copy")
    assert agent(**RECIPE, session_id="one")["deferred"]
    start(agent, "two", "A separate copy")
    made = agent(**later, session_id="two")
    assert made["status"] == "candidate" and l._load()["ledger"][-1]["assessment"] == VALUE
    assert VALUE["benefit"] not in agent.store.read(made["path"]).text
    assert agent(**NOTE, session_id="other")["similar"] == made["path"]
    assert "sha" in agent(**NOTE, expected_sha=made["sha"], session_id="two")


def test_costly_requires_foreseeable_recurrence_and_specific_critical_harm(agent):
    case = {**RECIPE, "basis": "costly", "necessity": "critical", "reuse": "possible",
            "evidence": "Son yedek silinirse arşiv geri getirilemez."}
    for bad in ("risk", "çok büyük risk", "Very high risk", NOTE["steps"], VALUE["next_use"]):
        assert agent(**{**case, "evidence": bad})["reason"] == "insufficient_cost"
    assert agent(**{**case, "necessity": "useful"})["reason"] == "insufficient_cost"
    assert agent(**{**case, "reuse": "unlikely"})["reason"] == "low_value"
    assert not Learning(agent.store)._load()
    assert agent(**case, session_id="one")["status"] == "candidate"
    assert agent(**case, session_id="two")["similar"]
    assert len(Learning(agent.store)._load()["ledger"]) == 1


def test_invalid_or_sensitive_assessments_are_rejected_even_for_requested_skills(agent):
    for bad in (dict(reuse="always"), dict(necessity="maybe"), dict(benefit="x" * 301),
                dict(next_use="token=abc123456789"), dict(benefit="password=abc123456789")):
        result = agent(**{**RECIPE, **bad}, **EXCEPTION)
        assert "error" in result and "abc123456789" not in str(result)
    assert not Learning(agent.store)._load()
    assert agent.approved(**NOTE, **EXCEPTION)["path"]


def test_failed_section_never_counts_as_an_open(agent):
    path = agent.approved(**RECIPE, **EXCEPTION)["path"]
    assert "error" in agent("council_read", path=path, section="Missing")
    u = Usage(agent.store.data / "usage.sqlite3")
    assert not u.summary()["skills"]["opened"]
    assert not Learning(agent.store)._load().get("skills", {}).get(path, {}).get("opened")
    agent("council_read", path=path, section="Steps")
    assert u.summary()["skills"]["opened"] == 1


def test_wrong_retry_counts_once_even_across_restarts(agent):
    path = agent.approved(**RECIPE, **EXCEPTION)["path"]
    for _ in range(2):
        assert Learning(agent.store).feedback(path, "wrong", "same")["status"] == "candidate"
    assert len(Learning(agent.store)._load()["feedback"]) == 1
    assert Learning(agent.store).feedback(path, "wrong", "other")["status"] == "retired"


def test_reuse_window_separates_creation_and_repeat_reports(agent, monkeypatch):
    now = dt.datetime(2026, 6, 1, tzinfo=dt.timezone.utc)
    monkeypatch.setattr(learn, "now_local", lambda: now)
    l = Learning(agent.store)
    path = agent.approved(**RECIPE, **EXCEPTION, session_id="created")["path"]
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
    fields = {**NOTE, "title": NOTE["name"]}
    fields.pop("name")
    text = learn.render_skill(**fields)
    assert "error" in agent("council_write", path=normal, content=text)
    sha = agent("council_write", path=normal, content=draft)["sha"]
    out = agent("council_edit", path=normal, expected_sha=sha, edits=[{"old": draft, "new": text}])
    assert "error" in out and agent.store.read(normal).text == draft
    out = agent(**{**NOTE, "name": "Ordinary"}, expected_sha=sha)
    assert "error" in out and agent.store.read(normal).text == draft


def test_retries_do_not_mute_a_skill_and_missing_sessions_do_not_retire_it(agent):
    path = agent.approved(**RECIPE, **EXCEPTION)["path"]
    l = Learning(agent.store)
    for _ in range(6):
        l.note_pointed([path], session="same")
        l.feedback(path, "wrong")
    assert path not in l._muted() and l.is_live_skill(path)
    assert l._load()["skills"][path]["unopened"] == 1


def test_archive_routes_keep_old_names_from_recreating_skills(agent):
    learning = Learning(agent.store)
    source = learn.skill_path(NOTE["name"], "atlas")
    target = agent.approved(**{**RECIPE, "name": "Safe transfer"}, **EXCEPTION)["path"]
    state = learning._load()
    state["skill_redirects"] = {source: target}
    learning._save(state)
    before = learning.state_path.read_bytes()
    for sid in ("first", "second"):
        assert agent(**RECIPE, project="atlas", session_id=sid)["similar"] == target
    assert not agent.store.exists(source)
    assert learning.state_path.read_bytes() == before
    assert agent(**RECIPE, project="other")["deferred"]
    assert not agent.store.exists(source)


def test_archive_does_not_expose_other_projects_or_restore_retirements(agent):
    learning = Learning(agent.store)
    source = learn.skill_path(NOTE["name"], "atlas")
    start(agent, "writer", "Save", area="skills", project="other")
    target = agent.approved(**{**RECIPE, "name": "Private procedure"}, project="other", session_id="writer", **EXCEPTION)["path"]
    state = learning._load()
    for route in (target, "skills/missing.md", None, ["malformed"]):
        state["skill_redirects"] = {source: route}
        learning._save(state)
        result = agent(**RECIPE, project="atlas")
        assert result["reason"] == "archived" and target not in str(result)
        assert not agent.store.exists(source)
    state["skill_redirects"] = {source: None}
    learning._save(state)
    start(agent, "writer", "Save", area="skills")
    assert agent.approved(**RECIPE, project="atlas", session_id="writer", **EXCEPTION)["path"] == source
