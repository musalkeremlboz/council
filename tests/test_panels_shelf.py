"""What the shelves do beyond what is open now (council/panels_shelf.py). Every work is made up."""
import pytest

from council.store import Store
from test_panels import Board


def options(board, source, column, *names):
    prop = board.n.sources[source]["properties"][column]
    prop[prop["type"]]["options"] = [{"id": f"o{i}", "name": n} for i, n in enumerate(names)]


STARS = ("★", "★★", "★★★", "★★★★", "★★★★★")


@pytest.fixture
def board(tmp_path):
    b = Board(tmp_path / "data", Store(tmp_path / "data"))
    n, ids, c = b.n, b.ids, b.config
    ids["books"] = c["book"]["books"] = n.new_source(Name="title", Status="status", Page="number", Pages="number", Author="rich_text", Order="number",
                                                     Stars="select", Begun="date", Done="date", Cover="files")
    options(b, ids["books"], "Status", "Next", "Wish", "Reading", "Read"); options(b, ids["books"], "Stars", *STARS)
    c["book"] |= {"waiting": ["Next", "Wish"], "read": "Read"}
    c["book"]["fields"] |= {"author": "Author", "order": "Order", "rating": "Stars", "started": "Begun", "finished": "Done"}
    ids["games"] = c["game"]["games"] = n.new_source(Name="title", Status="status", Stars="select", Begun="date", Done="date", Cover="files")
    options(b, ids["games"], "Status", "Playing", "Paused", "Wish", "Done", "Dropped"); options(b, ids["games"], "Stars", *STARS)
    c["game"]["statuses"] = {"playing": "Playing", "paused": "Paused", "wish": "Wish", "done": "Done", "dropped": "Dropped"}
    c["game"]["fields"]["games"] |= {"rating": "Stars", "started": "Begun", "finished": "Done"}
    ids["shows"] = c["watch"]["shows"] = n.new_source(Name="title", Status="status", Kind="select", Season="number", Episode="number", Seasons="rich_text",
                                                      Minutes="number", Finished="date", Cover="files", Stars="select", Begun="date")
    options(b, ids["shows"], "Status", "Sırada", "İzleyeceğim", "İzliyorum", "İzledim"); options(b, ids["shows"], "Stars", *STARS); options(b, ids["shows"], "Kind", "Dizi", "Film")
    c["watch"]["waiting"] = ["Sırada", "İzleyeceğim"]
    c["watch"]["fields"] |= {"rating": "Stars", "started": "Begun"}
    ids["casts"] = c["podcast"]["podcasts"] = n.new_source(Name="title", Follow="checkbox", Stars="select", Cover="files")
    options(b, ids["casts"], "Stars", *STARS)
    c["podcast"]["show"] = {"follow": "Follow", "rating": "Stars", "cover": "Cover"}
    b.save()
    return b


def book(board, name, status="Reading", **cells):
    return board.n.add(board.ids["books"], Name=name, Status=status, **{"Pages": 300, "Page": 0, **cells})


def cell(board, row, name):
    return board.n.cell(row, name)


def of(items, name):
    return next(x["id"] for x in items if x["name"] == name)


# ---------------------------------------------------------------- books

def test_the_queue_is_in_the_owners_order_and_a_book_is_moved_to_the_front(board):
    late, first, none = book(board, "Late", "Wish", Order=2), book(board, "First", "Next", Order=1), book(board, "None", "Next")
    state = board.state("book")
    assert [b["name"] for b in state["queue"]] == ["First", "Late", "None"] and state["waiting"] == 3 and state["books"] == []
    state = board.ok("book", "first", book=of(state["queue"], "None"))
    assert [b["name"] for b in state["queue"]] == ["None", "First", "Late"]
    assert [cell(board, r, "Order") for r in (none, first, late)] == [1, 2, 3]
    state = board.ok("book", "undo")
    assert [b["name"] for b in state["queue"]] == ["First", "Late", "None"]


def test_a_book_is_begun_read_and_finished(board):
    row = book(board, "Harbour", "Next", Order=1, Pages=200)
    state = board.ok("book", "start", book=of(board.state("book")["queue"], "Harbour"))
    assert (cell(board, row, "Status"), cell(board, row, "Begun"), cell(board, row, "Order")) == ("Reading", "2030-03-10", None)
    one = of(state["books"], "Harbour")
    state = board.ok("book", "page", book=one, page=40)
    assert (state["today"], state["streak"], state["week"][-1]) == (40, 1, {"date": "2030-03-10", "pages": 40})
    state = board.ok("book", "finish", book=one)
    assert (cell(board, row, "Status"), cell(board, row, "Page"), cell(board, row, "Done")) == ("Read", 200, "2030-03-10")
    assert state["books"] == [] and state["today"] == 200 and state["finished"] == 1 and state["rate"]["name"] == "Harbour"
    state = board.ok("book", "rate", item=state["rate"]["id"], stars=4)
    assert cell(board, row, "Stars") == "★★★★" and "rate" not in state


def test_finishing_is_taken_back_whole(board):
    row = book(board, "Harbour", Page=180, Pages=200)
    board.ok("book", "finish", book=of(board.state("book")["books"], "Harbour"))
    state = board.ok("book", "undo")
    assert (cell(board, row, "Status"), cell(board, row, "Page"), cell(board, row, "Done")) == ("Reading", 180, None)
    assert state["today"] == 0 and "rate" not in state


def test_the_question_for_stars_can_be_put_away_and_goes_by_itself(board):
    book(board, "Harbour"), book(board, "Lamp")
    state = board.state("book")
    state = board.ok("book", "finish", book=of(state["books"], "Harbour"))
    assert "rate" not in board.ok("book", "rate", item=state["rate"]["id"], stars=0)
    assert "rate" in board.ok("book", "finish", book=of(state["books"], "Lamp"))
    board.time(14, 9)
    assert "rate" not in board.state("book")


def test_a_clock_beside_a_book_tells_how_long_it_still_takes(board):
    book(board, "Harbour", Page=10, Pages=130)
    one = of(board.state("book")["books"], "Harbour")
    assert "left" not in board.state("book")["books"][0]   # nothing is known yet
    assert board.press("book", "rise", page=20)[0] == 409
    assert board.ok("book", "sit", book=one)["sitting"] == {"id": one, "seconds": 0}
    assert board.press("book", "sit", book=one)[0] == 409
    board.time(10, 12, 40)
    assert board.state("book")["sitting"]["seconds"] == 2400
    state = board.ok("book", "rise", page=30)
    assert "sitting" not in state and state["books"][0]["page"] == 30 and state["books"][0]["left"] == 200 and state["today"] == 20


def test_a_forgotten_clock_says_nothing_about_the_speed(board):
    book(board, "Harbour", Pages=130)
    board.ok("book", "sit", book=of(board.state("book")["books"], "Harbour"))
    board.time(10, 23)
    state = board.ok("book", "rise", page=30)
    assert state["books"][0]["page"] == 30 and "left" not in state["books"][0]


def test_days_in_a_row_and_a_goal(board):
    book(board, "Harbour")
    one = of(board.state("book")["books"], "Harbour")
    for day, page in ((10, 10), (11, 20), (12, 30)):
        board.time(day, 21)
        state = board.ok("book", "page", book=one, page=page)
    assert state["streak"] == 3 and [d["pages"] for d in state["week"]] == [0, 0, 0, 0, 10, 10, 10]
    board.time(13, 9)
    assert board.state("book")["streak"] == 3   # today is not over
    assert board.ok("book", "goal", books=12)["goal"] == 12 and board.ok("book", "goal", books=0)["goal"] is None
    assert board.press("book", "goal", books=900)[0] == 400


def test_an_older_settings_file_shows_the_open_books_only(board):
    book(board, "Harbour"), book(board, "Late", "Next")
    del board.config["book"]["waiting"]
    board.save()
    state = board.state("book")
    assert [b["name"] for b in state["books"]] == ["Harbour"] and not {"queue", "week", "goal"} & set(state)
    assert board.press("book", "finish", book=state["books"][0]["id"])[0] == 400


# ---------------------------------------------------------------- games

def test_the_whole_collection_with_what_became_of_each(board):
    add = lambda name, status, **more: board.n.add(board.ids["games"], Name=name, Status=status, **more)
    add("Kite", "Playing"), add("Moss", "Done", Stars="★★★"), add("Dune Walk", "Wish")
    state = board.state("game")
    assert [(g["name"], g["is"], g["stars"]) for g in state["shelf"]] == [("Dune Walk", "wish", 0), ("Moss", "done", 3)]
    assert state["counts"] == {"playing": 1, "paused": 0, "wish": 1, "done": 1, "dropped": 0}


def test_a_game_changes_its_place_and_asks_for_stars(board):
    row = board.n.add(board.ids["games"], Name="Kite", Status="Wish")
    state = board.ok("game", "status", game=of(board.state("game")["shelf"], "Kite"), to="playing")
    assert (cell(board, row, "Status"), cell(board, row, "Begun")) == ("Playing", "2030-03-10") and state["games"][0]["name"] == "Kite"
    state = board.ok("game", "status", game=of(state["games"], "Kite"), to="done")
    assert (cell(board, row, "Status"), cell(board, row, "Done")) == ("Done", "2030-03-10") and state["rate"]["name"] == "Kite"
    assert board.ok("game", "rate", item=state["rate"]["id"], stars=5)["shelf"][0]["stars"] == 5
    assert board.press("game", "status", game=state["shelf"][0]["id"], to="sold")[0] == 400
    assert board.press("game", "rate", item=state["shelf"][0]["id"], stars=6)[0] == 400


# ---------------------------------------------------------------- series and films

def test_what_waits_to_be_watched_is_begun(board):
    add = lambda name, status, **more: board.n.add(board.ids["shows"], Name=name, Status=status, Kind="Dizi", **more)
    add("Later", "İzleyeceğim"), add("Next one", "Sırada"), add("Old", "İzledim", Finished="2030-01-20"), add("Older", "İzledim", Finished="2029-12-20")
    state = board.state("watch")
    assert [s["name"] for s in state["soon"]] == ["Next one", "Later"] and (state["waiting"], state["finished"], state["year"]) == (2, 1, 2030)
    state = board.ok("watch", "start", show=of(state["soon"], "Later"))
    assert [s["name"] for s in state["shows"]] == ["Later"] and state["waiting"] == 1


def test_a_finished_film_counts_and_asks_for_its_stars(board):
    row = board.n.add(board.ids["shows"], Name="Pier", Status="İzliyorum", Kind="Film", Minutes=90)
    state = board.state("watch")
    assert state["finished"] == 0
    state = board.ok("watch", "next", show=of(state["shows"], "Pier"))
    assert state["finished"] == 1 and state["rate"]["name"] == "Pier"
    board.ok("watch", "rate", item=state["rate"]["id"], stars=2)
    assert cell(board, row, "Stars") == "★★"


# ---------------------------------------------------------------- podcasts

def test_podcasts_are_followed_and_given_stars(board):
    row = board.n.add(board.ids["casts"], Name="Tide", Follow=False)
    board.n.add(board.ids["casts"], Name="Wind", Follow=True, Stars="★★")
    state = board.state("podcast")
    assert [(c["name"], c["follow"], c["stars"]) for c in state["casts"]] == [("Wind", True, 2), ("Tide", False, 0)]
    board.ok("podcast", "follow", cast=of(state["casts"], "Tide"))
    assert cell(board, row, "Follow") is True
    board.ok("podcast", "rate", item=of(state["casts"], "Tide"), stars=5)
    assert cell(board, row, "Stars") == "★★★★★"
    board.ok("podcast", "undo"), board.ok("podcast", "undo")
    assert cell(board, row, "Follow") is False and cell(board, row, "Stars") is None


def test_nothing_of_the_shelves_shows_an_id_of_notion(board):
    rows = [book(board, "Harbour"), book(board, "Late", "Next"), board.n.add(board.ids["games"], Name="Kite", Status="Wish"),
            board.n.add(board.ids["shows"], Name="Pier", Status="Sırada", Kind="Film"), board.n.add(board.ids["casts"], Name="Tide")]
    text = "".join(str(board.state(p)) for p in ("book", "game", "watch", "podcast"))
    assert not [r["id"] for r in rows if r["id"] in text]
