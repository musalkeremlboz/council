"""All shelves in one place, and what nobody has to type (council/panels_library.py). Every work is made up."""
import pytest

from council.panels import handle_of
from council.panels_library import FINDS, ref_in
from council.store import Store
from test_panels import Board
from test_panels_shelf import STARS, cell, options

WORDS = {"now": "Now", "next": "Next", "wish": "Wish", "paused": "Paused", "done": "Done", "dropped": "Dropped"}


def episode(season, number, date, name=""):
    return {"season": season, "number": number, "name": name or f"S{season}E{number}", "date": date, "minutes": 50}


@pytest.fixture
def board(tmp_path):
    b = Board(tmp_path / "data", Store(tmp_path / "data"))
    n, ids, c = b.n, b.ids, b.config
    known = {"By": "rich_text", "Year": "number", "Link": "url", "About": "rich_text", "Genres": "multi_select", "Original": "rich_text"}
    mine = {"Status": "status", "Stars": "select", "Begun": "date", "Done": "date", "Cover": "files"}
    ids["books"] = c["book"]["books"] = n.new_source(Name="title", Page="number", Pages="number", **known, **mine)
    ids["games"] = c["game"]["games"] = n.new_source(Name="title", Out="date", Platforms="multi_select", **known, **mine)
    ids["shows"] = c["watch"]["shows"] = n.new_source(Name="title", Kind="select", Season="number", Episode="number", Seasons="rich_text",
                                                      Minutes="number", Winters="number", Parts="number", **known, **mine)
    ids["casts"] = c["podcast"]["podcasts"] = n.new_source(Name="title", Follow="checkbox", Stars="select", Cover="files", By="rich_text", Link="url")
    ids["episodes"] = c["podcast"]["episodes"] = n.new_source(Name="title", Status="status", Minute="number", Minutes="number", Finished="date",
                                                              Podcast="relation", Out="date", Link="url")
    for name in ("books", "games", "shows"):
        options(b, ids[name], "Status", *WORDS.values()); options(b, ids[name], "Genres", "Fantasy", "Drama")
    for name in ("books", "games", "shows", "casts"):
        options(b, ids[name], "Stars", *STARS)
    options(b, ids["games"], "Platforms", "PC"); options(b, ids["shows"], "Kind", "Dizi", "Film")
    options(b, ids["episodes"], "Status", "Dinliyorum", "Dinlenecek", "Dinledim")
    more = {"by": "By", "year": "Year", "link": "Link", "about": "About", "genres": "Genres", "original": "Original", "rating": "Stars", "started": "Begun",
            "finished": "Done"}
    c["podcast"] |= {"show": {"follow": "Follow", "rating": "Stars", "cover": "Cover"}}
    c["library"] = {"book": {"fields": more, "words": WORDS}, "watch": {"fields": {**more, "season_count": "Winters", "episode_count": "Parts"}, "words": WORDS, "template": {}},
                    "game": {"fields": {**more, "released": "Out", "platforms": "Platforms"}, "words": WORDS},
                    "podcast": {"fields": {"by": "By", "link": "Link"}, "episode": {"released": "Out", "link": "Link"}}}
    b.save()
    b.works.put("series", "tvmaze:7", {"name": "Lanterns", "year": 2028, "seasons": "2,3", "minutes": 50, "wide": "https://pictures.example/wide.jpg",
                                       "cover": "https://pictures.example/lanterns.jpg", "genres": ["Drama", "Space"], "by": ["A. Maker"],
                                       "about": "Bir kasabada ışıklar söner. Bu, uzun ve soğuk bir kışın başıdır."},
                episodes=[episode(1, 1, "2028-01-01", "Dusk"), episode(1, 2, "2028-01-08", "Night"), episode(2, 1, "2030-03-01", "Dawn"),
                          episode(2, 2, "2030-03-12", "Noon"), episode(2, 3, "2030-03-19")])
    b.works.put("game", "steam:5", {"name": "Moth", "year": 2027, "released": "2027-05-05", "platforms": ["PC", "Toaster"], "about": "A moth looks for a lamp."},
                achievements=[{"name": "First light", "text": "Find a lamp", "icon": "https://pictures.example/a.jpg", "share": 80.5},
                              {"name": "Ashes", "text": "", "icon": "", "share": 2.0}])
    b.works.put("book", "ol:OL1W", {"name": "Glass", "year": 2001, "pages": 240, "by": ["B. Writer", "C. Writer"], "cover": "https://pictures.example/glass.jpg"})
    b.works.put("podcast", "itunes:3", {"name": "Deep Sea", "by": ["D. Voice"], "cover": "https://pictures.example/sea.jpg", "link": "https://podcasts.apple.com/podcast/id3"},
                feed=[{"name": "Squid", "date": "2030-03-09", "minutes": 42, "link": "https://sea.example/squid"},
                      {"name": "Whale", "date": "2030-03-02", "minutes": 35, "link": ""}, {"name": "Kelp", "date": "2029-01-01", "minutes": 30, "link": ""}])
    return b


def show(board, **cells):
    return board.n.add(board.ids["shows"], **{"Name": "Lanterns", "Kind": "Dizi", "Status": "Now", "Season": 1, "Episode": 1, "Seasons": "2,3", **cells})


def fill(board):
    board.api._set_up("library")
    return board.api.fill(pause=0)


def test_all_lists_are_one_and_no_id_of_notion_leaves(board):
    show(board)
    board.n.add(board.ids["shows"], Name="Rain", Kind="Film", Status="Done", Stars="★★★★", Done="2030-01-02")
    board.n.add(board.ids["books"], Name="Glass", Status="Wish")
    board.n.add(board.ids["games"], Name="Moth", Status="Paused", Year=2027)
    board.n.add(board.ids["casts"], Name="Deep Sea", Follow=True)
    state = board.state("library")
    assert [(w["kind"], w["name"], w["is"]) for w in state["works"]] == [
        ("series", "Lanterns", "now"), ("film", "Rain", "done"), ("game", "Moth", "paused"), ("book", "Glass", "wish"), ("podcast", "Deep Sea", "now")]
    assert state["works"][0] | {"season": 1, "episode": 1, "counts": [2, 3]} == state["works"][0]
    assert state["works"][1] | {"stars": 4, "finished": "2030-01-02"} == state["works"][1]
    assert not any(page in str(state) for page in board.n.pages) and not board.works.asked
    assert state["stands"]["watch"] == list(WORDS) and state["stands"]["podcast"] == ["now", "done"]


def test_what_is_known_is_filled_in_and_what_the_owner_wrote_stays(board):
    row = show(board, By="Me", Seasons="2,1", Season=1)
    book = board.n.add(board.ids["books"], Name="Glass", Status="Wish", Pages=300)
    game = board.n.add(board.ids["games"], Name="moth", Status="Now")
    cast = board.n.add(board.ids["casts"], Name="Deep Sea", Follow=True)
    odd = board.n.add(board.ids["books"], Name="Nobody knows it", Status="Wish")
    assert fill(board) == 4
    assert (cell(board, row, "By"), cell(board, row, "Year"), cell(board, row, "Genres")) == ("Me", 2028, ["Drama"])   # no new choice is made
    assert [cell(board, row, c) for c in ("Seasons", "Winters", "Parts")] == ["2,3", 2, 5]   # a season went on
    assert cell(board, row, "About").startswith("Bir kasabada")
    assert (cell(board, book, "Pages"), cell(board, book, "By")) == (300, "B. Writer, C. Writer")
    assert cell(board, book, "Cover")[0]["external"]["url"] == "https://pictures.example/glass.jpg"
    assert (cell(board, game, "Platforms"), cell(board, game, "Out"), cell(board, game, "About")) == (["PC"], "2027-05-05", "")   # not in Turkish
    assert cell(board, cast, "By") == "D. Voice" and cell(board, odd, "By") == ""
    state = board.state("library")
    [series, moth, *_] = state["works"]
    assert series["called"] == "Night" and moth["prizes"] == 2
    assert state["soon"] == [{"id": series["id"], "date": "2030-03-12", "season": 2, "episode": 2, "called": "Noon"}]
    assert [(e["name"], e["minutes"], e["date"]) for e in state["fresh"]] == [("Squid", 42, "2030-03-09"), ("Whale", 35, "2030-03-02")]


def test_a_round_asks_again_only_about_what_is_alive(board):
    show(board); show(board, Name="Rain", Kind="Film", Status="Done")
    board.n.add(board.ids["books"], Name="Glass", Status="Done")
    fill(board)
    board.works.asked.clear()
    fill(board)
    assert board.works.asked == []
    board.time(11, 12)
    fill(board)
    assert {a[1] for a in board.works.asked} == {"series", "tvmaze:7"}   # the film nobody knew waits a month


def test_nobody_answers(board):
    row = show(board)
    board.works.down = True
    assert fill(board) == 0 and cell(board, row, "Year") is None
    assert board.press("library", "find", text="lan")[0] == 502
    assert board.press("library", "bring", kind="book", ref="ol:OL1W")[0] == 502
    [w] = board.state("library")["works"]
    assert board.ok("library", "show", item=w["id"])["open"]["episodes"] == []
    board.works.down = False
    assert fill(board) == 1


def test_a_series_opened_and_seen(board):
    row = show(board)
    [w] = board.state("library")["works"]
    opened = board.ok("library", "show", item=w["id"])["open"]
    assert [e["name"] for e in opened["episodes"]][:3] == ["Dusk", "Night", "Dawn"] and opened["wide"].endswith("wide.jpg")
    assert cell(board, row, "Year") is None   # a look writes nothing
    state = board.ok("library", "seen", item=w["id"], season=2, number=1)
    assert (cell(board, row, "Season"), cell(board, row, "Episode"), state["works"][0]["called"]) == (2, 1, "Noon")
    board.ok("library", "seen", item=w["id"], season=2, number=1)   # not seen after all
    assert (cell(board, row, "Season"), cell(board, row, "Episode")) == (1, 2)
    board.ok("library", "seen", item=w["id"], season=2, number=3)
    assert (cell(board, row, "Status"), cell(board, row, "Done")) == ("Done", "2030-03-10")
    board.ok("library", "undo")
    assert (cell(board, row, "Status"), cell(board, row, "Season"), cell(board, row, "Episode")) == ("Now", 1, 2)
    for bad in ({"season": 1, "number": 3}, {"season": 3, "number": 1}, {"season": "1", "number": 1}, {}):
        assert board.press("library", "seen", item=w["id"], **bad)[0] == 400


def test_a_series_that_waited_begins_with_its_first_episode(board):
    row = show(board, Status="Wish", Episode=None, Season=None)
    [w] = board.state("library")["works"]
    board.ok("library", "seen", item=w["id"], season=1, number=1)
    assert (cell(board, row, "Status"), cell(board, row, "Begun"), cell(board, row, "Episode")) == ("Now", "2030-03-10", 1)


def test_a_series_said_to_be_over_is_seen_to_its_last_episode(board):
    row = show(board)
    [w] = board.state("library")["works"]
    board.ok("library", "status", item=w["id"], to="done")
    assert (cell(board, row, "Status"), cell(board, row, "Season"), cell(board, row, "Episode")) == ("Done", 2, 3)
    board.ok("library", "undo")
    assert (cell(board, row, "Status"), cell(board, row, "Season"), cell(board, row, "Episode")) == ("Now", 1, 1)


def test_the_stand_the_stars_and_the_page(board):
    row = board.n.add(board.ids["books"], Name="Glass", Status="Wish", Pages=240)
    [w] = board.state("library")["works"]
    assert board.ok("library", "status", item=w["id"], to="now")["works"][0]["is"] == "now"
    assert cell(board, row, "Begun") == "2030-03-10"
    assert board.ok("library", "page", item=w["id"], page=60)["works"][0]["page"] == 60
    assert board.press("library", "page", item=w["id"], page=241)[0] == 400
    board.ok("library", "status", item=w["id"], to="done")
    assert (cell(board, row, "Page"), cell(board, row, "Done")) == (240, "2030-03-10")
    assert board.ok("library", "rate", item=w["id"], stars=5)["works"][0]["stars"] == 5
    assert "stars" not in board.ok("library", "undo")["works"][0]
    for action, bad in (("status", {"to": "Done"}), ("rate", {"stars": 6}), ("won", {"prize": "x"}), ("seen", {"season": 1, "number": 1})):
        assert board.press("library", action, item=w["id"], **bad)[0] == 400
    assert board.press("library", "show", item="nobody")[0] == 400 and board.press("library", "drop", item=w["id"])[0] == 400


def test_the_achievements_of_a_game(board):
    board.n.add(board.ids["games"], Name="Moth", Status="Now")
    [w] = board.state("library")["works"]
    prizes = board.ok("library", "show", item=w["id"])["open"]["achievements"]
    assert [(p["name"], p["won"], p["share"]) for p in prizes] == [("First light", False, 80.5), ("Ashes", False, 2.0)]
    state = board.ok("library", "won", item=w["id"], prize=prizes[0]["id"])
    assert (state["works"][0]["won"], state["works"][0]["prizes"]) == (1, 2)
    assert [p["won"] for p in board.ok("library", "show", item=w["id"])["open"]["achievements"]] == [True, False]
    assert "won" not in board.ok("library", "undo")["works"][0]


def test_an_episode_goes_into_the_queue_with_all_that_is_known(board):
    cast = board.n.add(board.ids["casts"], Name="Deep Sea", Follow=True, Link="https://podcasts.apple.com/podcast/id3")
    fill(board)
    [squid, whale] = board.state("library")["fresh"]
    state = board.ok("library", "queue", item=squid["id"], episode=squid["episode"])
    [row] = board.rows("episodes")
    assert [cell(board, row, c) for c in ("Name", "Status", "Minutes", "Out", "Link", "Podcast")] == [
        "Squid", "Dinlenecek", 42, "2030-03-09", "https://sea.example/squid", [cast["id"]]]
    assert [e["name"] for e in state["fresh"]] == ["Whale"]
    assert board.press("library", "queue", item=squid["id"], episode=squid["episode"])[0] == 409
    feed = board.ok("library", "show", item=squid["id"])["open"]["feed"]
    assert [(e["name"], e["have"]) for e in feed] == [("Squid", True), ("Whale", False), ("Kelp", False)]
    shelf = board.state("podcast")
    assert [(e["name"], e["cast"]) for e in shelf["fresh"]] == [("Whale", "Deep Sea")] and [q["name"] for q in shelf["queue"]] == ["Squid"]
    shelf = board.ok("podcast", "queue", item=whale["id"], episode=whale["episode"])
    assert shelf["fresh"] == [] and len(shelf["queue"]) == 2 and len(board.ok("podcast", "undo")["queue"]) == 1
    assert board.press("podcast", "add", name="Typed", minutes=5)[0] == 400
    follows = board.ok("library", "status", item=squid["id"], to="done")
    assert cell(board, cast, "Follow") is False and follows["fresh"] == []


def test_a_work_is_found_outside_and_brought_in(board):
    board.n.add(board.ids["books"], Name="Glass", Status="Wish")
    state = board.ok("library", "find", text=" lan ")
    assert [(x["kind"], x["name"], x["have"]) for x in state["found"]["works"]] == [("series", "Lanterns", False)] and state["works"]
    assert [x["have"] for x in board.ok("library", "find", text="Glass", kind="book")["found"]["works"]] == [True]
    state = board.ok("library", "bring", kind="series", ref="tvmaze:7", to="next")
    [row] = board.rows("shows")
    assert [cell(board, row, c) for c in ("Name", "Kind", "Status", "Seasons", "Winters", "Parts", "Minutes", "Year")] == ["Lanterns", "Dizi", "Next", "2,3", 2, 5, 50, 2028]
    assert row["cover"]["external"]["url"].endswith("wide.jpg") if row.get("cover") else True
    assert "Lanterns" in [w["name"] for w in state["works"]] and "found" not in state
    assert board.press("library", "bring", kind="series", ref="tvmaze:7")[0] == 409
    assert board.press("library", "bring", kind="book", ref="ol:OL1W")[0] == 409   # it is there without a year
    board.ok("library", "undo")
    assert board.rows("shows") == []
    for bad in ({"kind": "song", "ref": "x:1"}, {"kind": "book"}, {"kind": "book", "ref": "ol:nothing"}):
        assert board.press("library", "bring", **bad)[0] in (400, 502)


def test_only_so_many_searches_a_minute(board):
    for _ in range(FINDS):
        board.ok("library", "find", text="lan")
    before = len(board.works.asked)
    assert board.press("library", "find", text="lan")[0] == 502 and len(board.works.asked) == before
    board.tick += 61
    board.ok("library", "find", text="lan")
    for bad in ("", "l", "x" * 81, None):
        assert board.press("library", "find", text=bad)[0] == 502


def test_a_press_here_is_seen_on_the_shelf_at_once(board):
    show(board, Kind="Film", Name="Rain")
    board.config["watch"] |= {"watching": ["Now"], "watched": "Done"}
    board.config["watch"]["fields"]["finished"] = "Done"
    board.save()
    assert len(board.state("watch")["shows"]) == 1
    [w] = board.state("library")["works"]
    board.ok("library", "status", item=w["id"], to="done")
    assert board.state("watch")["shows"] == []


@pytest.mark.parametrize("link, ref", (("https://store.steampowered.com/app/292030/x", "steam:292030"), ("https://www.tvmaze.com/shows/7/x", "tvmaze:7"),
                                       ("https://openlibrary.org/works/OL1W", "ol:OL1W"), ("https://podcasts.apple.com/tr/podcast/x/id3?a=1", "itunes:3"),
                                       ("https://www.wikidata.org/wiki/Q42", "wd:Q42"), ("https://example.com/7", ""), (None, "")))
def test_a_link_names_its_work(link, ref):
    assert ref_in(link) == ref
