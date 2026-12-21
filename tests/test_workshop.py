import pytest

from council.store import Store, StoreError
from council.workshop import Workshop

URL = "/panel/api/workshop/action"
SAME = {"Origin": "http://127.0.0.1:8766"}


@pytest.fixture
def studio(panel_data):
    store = Store(panel_data)
    store.write("projects/atlas/project.md", "# Atlas\n\nBir deneme notu. [Plan](plan.md)")
    store.write("projects/atlas/plan.md", "# Plan\n\nİlk adım")
    yield Workshop(store)
    store.index.db.close()


def test_workshop_real_data_and_deliberate_note_access(studio, panel_signed_in):
    c = panel_signed_in
    r = c.get("/panel/api/workshop")
    assert r.status_code == 200 and "Bir deneme notu" not in r.text
    assert any(p["id"] == "atlas" for p in r.json()["projects"])
    note = {"id": "projects/atlas/project.md", "action": "read"}
    assert c.post(URL, json=note).status_code == 403
    detail = c.post(URL, json=note, headers=SAME)
    assert "Bir deneme notu" in detail.json()["text"]
    assert "projects/atlas/plan.md" in detail.json()["related"]
    assert c.post(URL, json={"id": "../owner.json", "action": "read"}, headers=SAME).status_code == 409


def test_workshop_requires_the_owner(studio, panel):
    assert panel.get("/panel/api/workshop").status_code == 401
    assert panel.post(URL, json={"action": "read", "id": "core.md"}, headers=SAME).status_code == 401


def test_owner_decisions_are_idempotent_and_durable(studio, panel_signed_in):
    agent = studio.identify("codex")["agent"]
    req = studio.ask(agent, "atlas", "Adını değiştirelim mi?", "Yeni bir başlangıç")
    assert studio.ask(agent, "atlas", req["purpose"], req["why"])["id"] == req["id"]
    def decide(action):
        return panel_signed_in.post(URL, json={"id":req["id"], "action":action}, headers=SAME)
    assert decide("later").json()["status"] == "later"
    assert decide("approved").json()["status"] == "approved"
    assert decide("declined").status_code == 409
    assert Workshop(studio.store).overview()["decisions"][0]["status"] == "approved"
    with pytest.raises(StoreError):
        studio.ask(agent, "atlas", "Değiştir", "password=Example12345678")


def test_panel_grant_and_revoke(studio, panel_signed_in):
    studio.identify("codex", session_id="owner-check")
    args = ("start", "owner-check", "atlas", "plan.md", "Update plan")
    req = studio.work(*args)
    data = dict(id=req["request"], action="approved")
    assert panel_signed_in.post(URL, json=data).status_code == 403
    assert panel_signed_in.post(URL, json=data, headers=SAME).json()["status"] == "approved"
    assert studio.work(*args)["status"] == "active"
    studio.check_write("projects/atlas/plan.md", "owner-check")
    data["action"] = "revoke"
    assert panel_signed_in.post(URL, json=data, headers=SAME).json()["status"] == "revoked"
    with pytest.raises(StoreError):
        studio.check_write("projects/atlas/plan.md", "owner-check")
