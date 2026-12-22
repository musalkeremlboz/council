"""The librarian: how many skills a shelf holds, which one is handed over, what goes to the depot and comes back."""
import asyncio
import datetime as dt
import json

import pytest

from council import learn, librarian
from council.learn import Learning
from council.librarian import Librarian
from council.store import Store, StoreError
from tests.conftest import built

TODAY = learn.now_local().date()
ASSESSED = dict(reuse="likely", necessity="critical", next_use="the monthly archive is copied again in January",
                benefit="a missing file is noticed before the source is wiped")
COSTLY = dict(basis="costly", evidence="the only copy of the archive would be lost for good")

WORDS = ("kiremit papatya lokomotif zeytin pusula mandolin bakraç yelken fener sardunya tulumba keman ceviz"
         " marangoz pergel semaver").split()


@pytest.fixture
def store(tmp_path):
    return Store(tmp_path / "data")


@pytest.fixture
def L(store):
    return Learning(store)


@pytest.fixture
def lib(L):
    return Librarian(L)


def add(L, name, project="", **over):
    fields = dict(when=f"{name} işi yapılırken", steps=f"1. {name} hazırla\n2. {name} denetle",
                  learned_from=f"{name} işinde öğrenildi.") | over
    return L.write_skill(name, project=project, session="s1", **fields)["path"]


def fill(L, n, project=""):
    return [add(L, f"{WORDS[i % 16]} {WORDS[i // 16]}{i}", project) for i in range(n)]


# ---------- limits ----------

def test_the_approved_limits():
    assert (librarian.TOTAL_MAX, librarian.SHELF_MAX, librarian.UNUSED_DAYS) == (120, 40, 60)


def test_a_full_shelf_takes_no_new_skill_until_there_is_room(L, monkeypatch):
    monkeypatch.setattr(librarian, "SHELF_MAX", 2)
    first, _ = fill(L, 2)
    new = lambda: L.propose_skill("Arşiv kopyalama", "arşiv harici diske kopyalanırken", "1. Kopyala\n2. Say",
                                  "Eksik dosya çıktı.", **COSTLY, **ASSESSED)
    full = new()
    assert full["reason"] == "shelf_full" and "council_librarian" in full["notice"]
    assert not L.store.exists("skills/arsiv-kopyalama.md")
    Librarian(L).retire([first], "no longer needed")
    assert new()["path"] == "skills/arsiv-kopyalama.md"


def test_the_total_is_limited_too_and_another_shelf_is_not_full(L, monkeypatch):
    monkeypatch.setattr(librarian, "SHELF_MAX", 2)
    fill(L, 2)
    new = lambda name: L.propose_skill(name, f"{name} yapılırken", f"1. {name}\n2. Say", "Eksik çıktı.",
                                       project="atlas", **COSTLY, **ASSESSED)
    assert new("Arşiv kopyalama")["path"] == "projects/atlas/skills/arsiv-kopyalama.md"
    monkeypatch.setattr(librarian, "TOTAL_MAX", 3)
    assert new("Fatura kesme")["reason"] == "shelf_full"


def test_a_direct_request_is_saved_on_a_full_shelf_and_says_so(L, monkeypatch):
    monkeypatch.setattr(librarian, "SHELF_MAX", 1)
    fill(L, 1)
    out = L.propose_skill("Arşiv kopyalama", "arşiv kopyalanırken", "1. Kopyala", "İstendi.", basis="requested",
                          evidence="kullanıcı saklamamı istedi")
    assert out["path"] == "skills/arsiv-kopyalama.md" and "2/1" in out["notice"]


def test_revising_a_skill_on_a_full_shelf_works(L, monkeypatch):
    monkeypatch.setattr(librarian, "SHELF_MAX", 1)
    path, = fill(L, 1)
    f = learn.parse_skill(L.store.read(path).text)
    out = L.propose_skill(f["title"], f["when"], "1. Yeni adım", "Düzeltildi.", expected_sha=L.store.read(path).sha)
    assert out["path"] == path


# ---------- the right book ----------

def test_the_second_skill_comes_only_when_it_fits_almost_as_well(L, monkeypatch):
    rows = [{"path": "a", "score": 10.0}, {"path": "b", "score": 8.6}, {"path": "c", "score": 8.0}]
    monkeypatch.setattr(L, "match", lambda q, limit=2: rows[:limit])
    assert [m["path"] for m in L.offer("x")] == ["a", "b"]
    rows[1]["score"] = 8.4
    assert [m["path"] for m in L.offer("x")] == ["a"]
    rows.clear()
    assert L.offer("x") == []


# ---------- the critical mark ----------

def test_the_mark_is_a_line_in_the_note_and_a_revision_keeps_it(L, lib):
    path = add(L, "Yedek alma")
    plain = L.store.read(path).text
    assert "Critical" not in plain
    lib.mark([path], True)
    note = L.store.read(path)
    assert "- **Critical:** yes\n" in note.text and learn.parse_skill(note.text)["critical"] is True
    L.write_skill("Yedek alma", "yedek alınırken", "1. Yeni", "Düzeltildi.", expected_sha=note.sha)
    assert learn.parse_skill(L.store.read(path).text)["critical"] is True
    lib.mark([path], False)
    assert "Critical" not in L.store.read(path).text


def test_a_critical_skill_is_not_retired_by_hand_or_by_wrong_reports(L, lib):
    path = add(L, "Yedek alma")
    lib.mark([path], True)
    with pytest.raises(StoreError, match="critical"):
        lib.retire([path], "old")
    L.feedback(path, "wrong", session="a")
    out = L.feedback(path, "wrong", session="b")
    assert L.is_live_skill(path) and out["path"] == path and "critical" in out["notice"]


# ---------- depot ----------

def test_retiring_moves_the_note_keeps_its_text_and_needs_a_reason(L, lib):
    path = add(L, "Eski yöntem")
    with pytest.raises(StoreError, match="why"):
        lib.retire([path], " ")
    out = lib.retire([path], "tool was removed")
    depot = "skills/retired/eski-yontem.md"
    assert out["moved"] == {path: depot} and not L.store.exists(path)
    assert "Eski yöntem hazırla" in L.store.read(depot).text
    assert "Eski yöntem" in out["display"] and "depo" in out["display"]
    assert lib.gone(path) == depot


def test_nothing_moves_when_one_path_is_wrong(L, lib):
    path = add(L, "Eski yöntem")
    with pytest.raises(StoreError, match="skills/yok.md"):
        lib.retire([path, "skills/yok.md"], "old")
    assert L.is_live_skill(path)


def test_a_note_of_the_same_name_in_the_depot_is_never_overwritten(L, lib):
    path = add(L, "Eski yöntem")
    lib.retire([path], "old")
    depot = "skills/retired/eski-yontem.md"
    L.store.write(path, L.store.read(depot).text.replace("retired", "candidate"))
    with pytest.raises(StoreError, match="already"):
        lib.retire([path], "old")
    assert L.is_live_skill(path)


def test_restoring_brings_it_back_with_its_old_status_and_a_fresh_count(L, lib):
    path = add(L, "Eski yöntem")
    lib.sweep(TODAY - dt.timedelta(days=100))
    note = L.store.read(path)
    L.store.write(path, note.text.replace(TODAY.isoformat(), "2025-01-01"), note.sha)
    for sid in "abc":
        L.feedback(path, "helped", session=sid)
    before = L.store.read(path).text
    assert "established" in before
    depot = lib.retire([path], "old")["moved"][path]
    out = lib.restore([depot])
    assert out["restored"] == [path] and L.store.read(path).text == before
    assert lib.gone(path) is None
    state = L._load()
    state["feedback"] = []  # only the return itself counts from here
    L._save(state)
    assert lib.sweep(TODAY + dt.timedelta(days=59)) == []
    assert lib.sweep(TODAY + dt.timedelta(days=60)) == [path]


def test_restore_takes_the_old_live_path_too_and_refuses_what_is_not_in_the_depot(L, lib):
    path = add(L, "Eski yöntem")
    lib.retire([path], "old")
    assert lib.restore([path])["restored"] == [path]
    with pytest.raises(StoreError, match="depot"):
        lib.restore([path])


def test_an_undo_takes_back_a_retirement(L, lib):
    path = add(L, "Eski yöntem")
    lib.retire([path], "old", session="s9")
    assert L.unlearn("s9")["undone"] == "skill_retired"
    assert L.is_live_skill(path)
    with pytest.raises(StoreError, match="nothing"):
        L.unlearn("s9")


def test_a_restore_by_hand_leaves_nothing_to_undo(L, lib):
    path = add(L, "Eski yöntem")
    lib.retire([path], "old", session="s9")
    lib.restore([path])
    with pytest.raises(StoreError, match="nothing"):
        L.unlearn("s9")


# ---------- merging ----------

def test_merging_moves_the_members_and_their_old_paths_lead_to_the_target(L, lib):
    target, a, b = add(L, "Yedek alma"), add(L, "Yedek kopyalama"), add(L, "Yedek sayma")
    out = lib.merge([a, b], target)
    assert out["into"] == target and set(out["moved"]) == {a, b} and L.is_live_skill(target)
    assert lib.gone(a) == target
    again = L.propose_skill("Yedek kopyalama", "yedek kopyalanırken", "1. Kopyala", "Öğrenildi.", **COSTLY, **ASSESSED)
    assert again["similar"] == target


def test_the_target_inherits_the_critical_mark(L, lib):
    target, a = add(L, "Yedek alma"), add(L, "Yedek kopyalama")
    lib.mark([a], True)
    lib.merge([a], target)
    assert learn.parse_skill(L.store.read(target).text)["critical"] is True


def test_a_project_skill_merges_into_its_own_shelf_or_the_general_one(L, lib):
    general, atlas, other = add(L, "Yedek alma"), add(L, "Yedek kopyalama", "atlas"), add(L, "Yedek sayma", "deniz")
    with pytest.raises(StoreError, match="shelf"):
        lib.merge([atlas], other)
    lib.merge([atlas], general)
    lib.merge([general], other)
    again = L.propose_skill("Yedek alma", "yedek alınırken", "1. Al", "Öğrenildi.", **COSTLY, **ASSESSED)
    assert again["similar"] == other
    assert lib.gone(atlas) == other  # a chain is followed to where the text is now


def test_a_skill_is_not_merged_into_itself_or_into_the_depot(L, lib):
    a, b = add(L, "Yedek alma"), add(L, "Yedek kopyalama")
    with pytest.raises(StoreError, match="itself"):
        lib.merge([a], a)
    lib.retire([b], "old")
    with pytest.raises(StoreError, match="live skill"):
        lib.merge([a], b)
    assert L.is_live_skill(a)


# ---------- sixty days ----------

def test_the_count_starts_on_the_librarians_first_day(L, lib):
    path = add(L, "Eski yöntem")
    text = L.store.read(path)
    L.store.write(path, text.text.replace(TODAY.isoformat(), "2025-01-01"), text.sha)
    assert lib.sweep(TODAY) == []
    assert lib.sweep(TODAY + dt.timedelta(days=59)) == []
    assert lib.sweep(TODAY + dt.timedelta(days=60)) == [path]
    assert not L.store.exists(path) and lib.gone(path) == "skills/retired/eski-yontem.md"


def test_opened_critical_and_lesson_notes_stay(L, lib):
    unused, opened, critical = add(L, "Eski yöntem"), add(L, "Yedek alma"), add(L, "Fatura kesme")
    lesson = add(L, "Önce ölç", kind="lesson")
    lib.mark([critical], True)
    lib.sweep(TODAY)
    state = L._load()
    L._skill_state(state, opened)["opened"] = (TODAY + dt.timedelta(days=30)).isoformat() + "T10:00:00"
    L._save(state)
    assert lib.sweep(TODAY + dt.timedelta(days=61)) == [unused]
    assert L.is_live_skill(opened) and L.is_live_skill(critical) and L.is_live_skill(lesson)


def test_a_note_the_user_made_permanent_stays(L, lib):
    from council.recall import Recall
    path = add(L, "Eski yöntem", "atlas")
    Recall(L.store).apply("keep", "projects/atlas/", "kullanıcı istedi")
    lib.sweep(TODAY)
    assert lib.sweep(TODAY + dt.timedelta(days=90)) == [] and L.is_live_skill(path)


def test_a_day_moves_at_most_ten_and_is_done_once(L, lib):
    fill(L, 12)
    lib.sweep(TODAY)
    later = TODAY + dt.timedelta(days=60)
    assert len(lib.sweep(later)) == 10
    assert lib.sweep(later) == []
    assert len(lib.sweep(later + dt.timedelta(days=1))) == 2


def test_the_start_of_a_session_tells_what_was_moved_and_which_shelf_is_full(L, lib, monkeypatch):
    path = add(L, "Eski yöntem")
    assert lib.notice(TODAY) == ""
    line = lib.notice(TODAY + dt.timedelta(days=60))
    assert path in line and "tell the user" in line
    monkeypatch.setattr(librarian, "SHELF_MAX", 1)
    lib.mark([add(L, "Yedek alma")], True)
    line = lib.notice(TODAY + dt.timedelta(days=61))
    assert "general 1/1" in line
    assert lib.notice(TODAY + dt.timedelta(days=62)) == ""  # said once until it has had room again


def test_a_broken_state_or_a_read_only_store_never_stops_the_start(L, lib, tmp_path):
    add(L, "Eski yöntem")
    state = L._load() | {"librarian": ["odd"], "skill_redirects": "odd"}
    L._save(state)
    assert lib.notice(TODAY) == ""
    reader = Librarian(Learning(Store(tmp_path / "data", readonly=True)))
    before = L.state_path.read_bytes()
    assert reader.notice(TODAY + dt.timedelta(days=90)) == ""
    assert L.state_path.read_bytes() == before


# ---------- the report ----------

def test_the_report_names_repeats_long_and_unused_skills(L, lib):
    a = add(L, "Harici diske aylık arşiv kopyalama")
    b = add(L, "Aylık arşiv harici diske kopyalama işi")
    long = add(L, "Fatura kesme", "atlas", steps="1. " + "uzun adım " * 330)
    lib.mark([long], True)
    lib.sweep(TODAY - dt.timedelta(days=50))
    r = lib.report(TODAY)
    assert r["total"] == 3 and r["total_max"] == 120
    assert r["shelves"] == {"general": 2, "atlas": 1} and r["shelf_max"] == 40
    assert r["repeats"] == [[b, a]] or r["repeats"] == [[a, b]]
    assert [x["path"] for x in r["long"]] == [long] and r["critical"] == [long]
    assert {x["path"] for x in r["unused"]} == set()
    text = librarian.render(r)
    assert "3/120" in text and a in text


def test_the_report_lists_what_leaves_within_two_weeks(L, lib):
    path = add(L, "Eski yöntem")
    lib.sweep(TODAY)
    r = lib.report(TODAY + dt.timedelta(days=50))
    assert r["unused"] == [{"path": path, "days_left": 10}]


# ---------- the server and the command line ----------

@pytest.fixture
def agent(tmp_path, monkeypatch):
    _, store, mcp = built(tmp_path / "data", monkeypatch)

    def call(tool, **args):
        text = asyncio.run(mcp.call_tool(tool, args)).content[0].text
        return text if tool == "council_context" else json.loads(text)

    call.store = store
    return call


def test_an_agent_merges_and_the_old_path_leads_to_the_new_skill(agent):
    L = Learning(agent.store)
    target, a = add(L, "Yedek alma"), add(L, "Yedek kopyalama")
    out = agent("council_librarian", action="merge", paths=[a], into=target, session_id="s2")
    assert out["moved"] == {a: "skills/retired/yedek-kopyalama.md"} and "display" in out
    assert agent("council_read", path=a)["moved_to"] == target
    assert agent("council_librarian")["total"] == 1
    assert "error" in agent("council_librarian", action="burn", paths=[target])
    assert agent("council_unlearn", session_id="s2")["restored"] == [a]
    assert "moved_to" not in agent("council_read", path="skills/yok.md")


def test_the_first_start_of_a_day_carries_the_notice(agent):
    L = Learning(agent.store)
    path = add(L, "Eski yöntem")
    note = L.store.read(path)
    L.store.write(path, note.text.replace(TODAY.isoformat(), "2025-01-01"), note.sha)
    state = L._load()
    state["librarian"] = {"since": "2025-01-01", "checked": "2025-01-01"}
    L._save(state)
    assert path in agent("council_context", session_id="a1").split("[COUNCIL maintenance]")[1].splitlines()[0]
    assert "The librarian" not in agent("council_context", session_id="a2")


def test_the_check_command_prints_the_shelves_and_changes_nothing(L, lib, tmp_path, capsys, monkeypatch):
    from council.cli import main
    add(L, "Eski yöntem")
    before = L.state_path.read_bytes()
    assert main(["--data", str(tmp_path / "data"), "check", "skills"]) == 0
    assert "skills: 1/120 live" in capsys.readouterr().out
    monkeypatch.setattr(librarian, "SHELF_MAX", 1)
    assert main(["--data", str(tmp_path / "data"), "check", "skills"]) == 1
    assert L.state_path.read_bytes() == before
