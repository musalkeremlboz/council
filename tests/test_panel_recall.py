"""The panel section "Geri çekilenler": what it lists and the one-tap restore. Made-up notes only."""
import datetime as dt

import pytest
from starlette.testclient import TestClient

from council import recall as recall_mod
from council.panel import views
from council.recall import Recall
from council.store import Store

SAME = {"Origin": "http://127.0.0.1:8766"}
URL = "/panel/api/recall/restore"


def seed(data):
    """Two topics withdrawn (one a folder of two notes), one kept note; returns nothing."""
    store = Store(data)
    try:
        store.write("projects/eski-bahce/plan.md", "# Plan\nBahçe planı.\n", "", "t")
        store.write("projects/eski-bahce/liste.md", "# Liste\nFidan listesi.\n", "", "t")
        store.write("projects/tek-not.md", "# Tek\nBir not.\n", "", "t")
        store.write("projects/kalici.md", "# Kalıcı\nKalsın.\n", "", "t")
        rc = Recall(store)
        rc.apply("retract", "projects/eski-bahce/", "bahçe bitti")
        rc.apply("retract", "projects/tek-not.md", "iş kapandı")
        rc.apply("keep", "projects/kalici.md", "hep lazım")
    finally:
        store.index.db.close()


def lines(data):
    store = Store(data, readonly=True)
    try:
        return Recall(store).entries()
    finally:
        store.index.db.close()


@pytest.fixture
def seeded(panel_data):
    seed(panel_data)
    return panel_data


def test_recall_view_lists_entries(seeded):
    out = views.recall(seeded, dt.datetime.now().astimezone())
    assert set(out) == {"withdrawn", "kept", "history", "problems"}
    by_path = {e["path"]: e for e in out["withdrawn"]}
    assert set(by_path) == {"projects/eski-bahce/", "projects/tek-not.md"}
    assert by_path["projects/eski-bahce/"]["notes"] == 2 and by_path["projects/tek-not.md"]["notes"] == 1
    assert by_path["projects/tek-not.md"]["why"] == "iş kapandı" and len(by_path["projects/tek-not.md"]["day"]) == 10
    assert [k["path"] for k in out["kept"]] == ["projects/kalici.md"] and out["kept"][0]["why"] == "hep lazım"
    assert len(out["history"]) == 3 and out["problems"] == []


def test_recall_view_keeps_the_last_ten_history_lines_and_lists_odd_lines(seeded):
    store = Store(seeded)
    try:
        rc = Recall(store)
        for i in range(12):
            rc.apply("keep", f"projects/n{i}.md", "x")
        note = store.read(recall_mod.RECALL)
        store.write(recall_mod.RECALL, note.text + "\n- bozuk satır\n", note.sha, "odd")
        # an odd line in the history section is history; one in a listed section is a problem
        text = store.read(recall_mod.RECALL).text.replace("## Kalıcı\n", "## Kalıcı\n- bozuk satır\n", 1)
        store.write(recall_mod.RECALL, text, store.read(recall_mod.RECALL).sha, "odd")
    finally:
        store.index.db.close()
    out = views.recall(seeded, dt.datetime.now().astimezone())
    assert len(out["history"]) == 10 and out["problems"] == ["- bozuk satır"]


def test_recall_view_without_a_registry_is_empty(panel_data):
    out = views.recall(panel_data, dt.datetime.now().astimezone())
    assert out == {"withdrawn": [], "kept": [], "history": [], "problems": []}


def test_recall_section_is_served_and_reads_only(seeded, panel_signed_in):
    r = panel_signed_in.get("/panel/api/recall")
    assert r.status_code == 200 and len(r.json()["withdrawn"]) == 2
    assert lines(seeded)[0]  # still there: reading changed nothing


def test_restore_requires_sign_in(panel, seeded):
    r = panel.post(URL, json={"path": "projects/tek-not.md"}, headers=SAME)
    assert r.status_code == 401 and r.json() == {"error": "signed_out"}
    assert len(lines(seeded)[0]) == 2


@pytest.mark.parametrize("headers", [{}, {"Origin": ""}, {"Origin": "https://baska.example"}, {"Origin": "null"}])
def test_restore_requires_origin(panel_signed_in, seeded, headers):
    r = panel_signed_in.post(URL, json={"path": "projects/tek-not.md"}, headers=headers)
    assert r.status_code == 403
    assert len(lines(seeded)[0]) == 2


def test_restore_unknown_path_400(panel_signed_in, seeded):
    for body in ({"path": "projects/yok.md"}, {"path": "../disari.md"}, {"path": "core.md"}, {"path": ""},
                 {"path": 5}, {}, []):
        r = panel_signed_in.post(URL, json=body, headers=SAME)
        assert r.status_code == 400 and "error" in r.json(), body
    r = panel_signed_in.post(URL, content="not json", headers={**SAME, "Content-Type": "application/json"})
    assert r.status_code == 400
    assert len(lines(seeded)[0]) == 2


def test_restore_ok_removes_line(panel_signed_in, seeded):
    r = panel_signed_in.post(URL, json={"path": "projects/eski-bahce/"}, headers=SAME)
    assert r.status_code == 200 and r.json() == {"ok": True}
    withdrawn, kept = lines(seeded)
    assert [e.path for e in withdrawn] == ["projects/tek-not.md"] and [e.path for e in kept] == ["projects/kalici.md"]
    assert [e["path"] for e in panel_signed_in.get("/panel/api/recall").json()["withdrawn"]] == ["projects/tek-not.md"]
    # the note was never touched, and the history says what happened
    assert (seeded / "vault" / "projects/eski-bahce/plan.md").exists()
    assert any("geri getirildi" in h and "projects/eski-bahce/" in h
               for h in panel_signed_in.get("/panel/api/recall").json()["history"])
    # a second tap on the same row is an unknown path now
    assert panel_signed_in.post(URL, json={"path": "projects/eski-bahce/"}, headers=SAME).status_code == 400


def test_restore_failure_says_nothing_of_the_cause(panel_signed_in, seeded, monkeypatch):
    def boom(self, *a, **k):
        raise RuntimeError("SIR-AYRINTI /var/lib/council")

    monkeypatch.setattr(Recall, "apply", boom)
    r = panel_signed_in.post(URL, json={"path": "projects/tek-not.md"}, headers=SAME)
    assert r.status_code == 500 and r.json() == {"error": "unavailable"} and "SIR" not in r.text


def test_restore_conflict_is_409(panel_signed_in, seeded, monkeypatch):
    from council.store import Conflict

    def clash(self, *a, **k):
        raise Conflict("x")

    monkeypatch.setattr(Recall, "apply", clash)
    r = panel_signed_in.post(URL, json={"path": "projects/tek-not.md"}, headers=SAME)
    assert r.status_code == 409 and r.json() == {"error": "conflict"}


def test_restore_then_reopen_is_noop(panel_signed_in, seeded):
    assert panel_signed_in.post(URL, json={"path": "projects/eski-bahce/"}, headers=SAME).status_code == 200
    store = Store(seeded)
    try:
        before = store.read(recall_mod.RECALL).sha
        assert Recall(store).reopen_if_inside("projects/eski-bahce/plan.md", "write") is None
        assert store.read(recall_mod.RECALL).sha == before
    finally:
        store.index.db.close()


def test_the_shell_names_the_section_and_its_script(panel_signed_in):
    page = panel_signed_in.get("/panel/").text
    assert 'href="#geri-cekilenler"' in page and "Geri çekilenler" in page
    assert 'src="/panel/static/recall.js"' in page
    assert panel_signed_in.get("/panel/static/recall.js").status_code == 200


def test_restore_reports_blocking_parent(panel_signed_in, seeded):
    child = "projects/eski-bahce/plan.md"
    store = Store(seeded)
    try:
        Recall(store).apply("retract", child, "kapandı")
    finally:
        store.index.db.close()
    response = panel_signed_in.post(URL, json={"path": child}, headers=SAME)
    assert response.status_code == 409
    assert response.json() == {"error": "covered", "parent": "projects/eski-bahce/"}
    assert len(lines(seeded)[0]) == 3


def test_restore_unreadable_registry_is_not_a_missing_row(panel_signed_in, seeded):
    store = Store(seeded)
    try:
        (store.vault / recall_mod.RECALL).write_bytes(b"\xff")
    finally:
        store.index.db.close()
    response = panel_signed_in.post(URL, json={"path": "projects/tek-not.md"}, headers=SAME)
    assert response.status_code == 503 and response.json() == {"error": "unavailable"}
    assert panel_signed_in.get("/panel/api/recall").json()["problems"]
