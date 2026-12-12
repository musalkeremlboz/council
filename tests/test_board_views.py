import pytest
from council.board import views
from council.board.store import Board


@pytest.fixture
def clock():
    return {"t": 1000.0}


@pytest.fixture
def board(tmp_path, clock):
    b = Board(tmp_path / "data", clock=lambda: clock["t"])
    yield b
    b.close()


def seat(table, slug):
    return next(p for p in table["projects"] if p["slug"] == slug)


def test_the_table_shows_who_works_where(board):
    board.put_project("halka", name="Halka", stages=["Fikir", "Tasarım", "Yapım"], current=2)
    board.start("aaaaaaaa", "halka", "Giriş ekranına imza koyuyor", kind="write", agent="Claude", family="claude")
    board.signal("aaaaaaaa", helper={"id": "h1", "family": "gemini", "state": "start"})
    t = views.table(board, 1010.0)
    live = seat(t, "halka")["live"][0]
    assert t["changed"] is True and seat(t, "halka")["current"] == 2
    assert (live["family"], live["kind"], live["state"], live["helpers"]) == ("claude", "write", "working", ["gemini"])
    assert "session" not in live and "host" not in live


def test_nothing_new_is_one_short_answer(board):
    board.start("aaaaaaaa", "halka", "konu", kind="write")
    first = views.table(board, 1010.0)
    assert views.table(board, 1020.0, since=first["mark"]) == {"mark": first["mark"], "changed": False}


def test_going_quiet_is_news_without_a_write(board):
    board.start("aaaaaaaa", "halka", "konu", kind="write")
    first = views.table(board, 1010.0)
    later = views.table(board, 1000.0 + 121, since=first["mark"])
    assert later["changed"] is True and seat(later, "halka")["live"][0]["state"] == "stopped"


def test_the_one_who_waits_sits_first(board, clock):
    board.start("aaaaaaaa", "council", "arıyor", kind="search")
    clock["t"] = 1100.0
    board.start("bbbbbbbb", "ambalaj", "logo", kind="write")
    board.ask("bbbbbbbb", "Logoyu hangi dosyadan alayım?")
    clock["t"] = 1200.0
    board.signal("aaaaaaaa", kind="search")  # still at it, so it shows as working at 1210
    board.put_project("havuz", name="Havuz işi")
    t = views.table(board, 1210.0)
    assert [p["slug"] for p in t["projects"]] == ["ambalaj", "council", "havuz"]
    assert seat(t, "ambalaj")["live"][0]["question"] == "Logoyu hangi dosyadan alayım?"


def test_thirty_quiet_days_send_a_project_to_the_archive(board):
    board.put_project("eski", name="Eski proje")
    t = views.table(board, 1000.0 + 30 * 86400 + 1)
    assert t["projects"] == [] and t["archive"] == [{"slug": "eski", "name": "Eski proje"}]


def test_a_dropped_paper_shows_nowhere(board):
    board.start("aaaaaaaa", "halka", "konu")
    assert seat(views.table(board, 1000.0 + 7 * 86400 + 1), "halka")["live"] == []


def test_the_page_of_a_project(board, clock):
    board.put_project("halka", name="Halka", tasks=[{"text": "Giriş ekranı imzası", "state": "doing"}])
    for n in range(3):
        board.start("aaaaaaaa", "halka", f"iş {n}", family="claude")
        clock["t"] += 10
        board.finish("aaaaaaaa", title=f"Kâğıt {n}", sentence="bitti")
    page = views.page(board, "halka", clock["t"])
    assert [p["title"] for p in page["papers"]] == ["Kâğıt 2", "Kâğıt 1", "Kâğıt 0"]
    assert page["project"]["workers"] == {"claude": {"papers": 3, "helps": 0}}
    assert page["project"]["tasks"] == [{"text": "Giriş ekranı imzası", "state": "doing"}]
    assert views.page(board, "yok", clock["t"]) == {"error": "no such project"}


def test_a_question_keeps_the_time_it_was_asked(board, clock):
    board.start("aaaaaaaa", "halka", "konu", kind="write")
    board.ask("aaaaaaaa", "Logoyu hangi dosyadan alayım?")
    clock["t"] = 1500.0
    board.signal("aaaaaaaa", kind="stopped")  # the agent pauses after asking
    live = seat(views.table(board, 1510.0), "halka")["live"][0]
    assert (live["state"], live["asked"], live["touched"]) == ("waiting", 1000.0, 1500.0)
    board.signal("aaaaaaaa", kind="read")  # the wait is over
    assert seat(views.table(board, 1510.0), "halka")["live"][0]["asked"] is None


def test_the_first_question_sits_first_even_when_touched_last(board, clock):
    board.start("aaaaaaaa", "eski", "konu", kind="write")
    board.ask("aaaaaaaa", "ilk soru")
    clock["t"] = 1100.0
    board.start("bbbbbbbb", "yeni", "konu", kind="write")
    board.ask("bbbbbbbb", "ikinci soru")
    clock["t"] = 1200.0
    board.signal("aaaaaaaa", kind="stopped")
    assert [p["slug"] for p in views.table(board, 1210.0)["projects"]] == ["eski", "yeni"]


def test_an_agent_whose_helper_works_on_is_shown_working_with_it(board, clock):
    # Seen on the board: the agent launched a background helper, opened its paper, then ended its turn.
    board.signal("aaaaaaaa", host="claude-code", family="claude", kind="delegate",
                 helper={"id": "h1", "family": "claude", "state": "start"})
    clock["t"] = 1009.0
    board.start("aaaaaaaa", "halka", "Halka işi", kind="delegate")
    clock["t"] = 1030.0
    board.signal("aaaaaaaa", kind="stopped")
    first = views.table(board, 1062.0)
    live = seat(first, "halka")["live"][0]
    assert (live["kind"], live["state"], live["helpers"]) == ("delegate", "working", ["claude"])
    clock["t"] = 1100.0
    board.signal("aaaaaaaa", helper={"id": "h1", "state": "end"})
    later = views.table(board, 1101.0, since=first["mark"])
    live = seat(later, "halka")["live"][0]
    assert (live["kind"], live["state"], live["helpers"]) == ("stopped", "stopped", [])
