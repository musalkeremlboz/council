"""The button panels (council/panels.py): the door, then what each press writes."""
import datetime as dt
import json
import time

import pytest

from council import notion, panels
from council.notion_api import Unsure
from council.panels import Panels, Refused, handle_of
from council.items import Items
from council.store import Store
from fake_panels import Agents, Library, PanelNotion, questions, world

ZONE = dt.timezone(dt.timedelta(hours=3))
NO_LOOK = {"theme": ""}


class Board:
    def __init__(self, data, store):
        self.data, self.store, self.n = data, store, PanelNotion()
        self.files = notion.Files(data)
        self.config, self.ids = world(self.n)
        self.save()
        self.files.write(self.files.token_file, "ntn_x\n")
        self.key = panels.new_key(data)
        self.files.write(self.files.root / "panels.questions.json", json.dumps(questions()))
        self.asked = []   # what was asked of somebody outside, and what they say
        self.outside = {}
        self.door, self.works = Agents(), Library()
        self.at = dt.datetime(2030, 3, 10, 12, 0, tzinfo=ZONE)
        self.tick = 1000.0
        self.api = Panels(data, client=self.n.client, clock=lambda: self.at, monotonic=lambda: self.tick, store=store,
                          outside=self.fetch, door=self.door, works=self.works)
        self.api.errand = lambda name, job: job()   # at once, and its trouble is seen
        self.presses = 0

    def fetch(self, address):
        self.asked.append(address)
        return next((v for k, v in self.outside.items() if k in address), {})

    def save(self):
        self.files.write(panels.config_file(self.data), json.dumps(self.config))

    def time(self, day, hour, minute=0):
        self.at = dt.datetime(2030, 3, day, hour, minute, tzinfo=ZONE)

    def press(self, panel, action, rid=None, **args):
        self.presses += 1
        body = {"action": action, "id": rid or f"press-{self.presses:04d}", **args}
        return self.api.act(panel, Panels.parse("application/json", json.dumps(body).encode()))

    def ok(self, panel, action, **args):
        status, answer = self.press(panel, action, **args)
        assert status == 200, answer
        return answer["state"]

    def state(self, panel):
        status, answer = self.api.act(panel)
        assert status == 200, answer
        return answer["state"]

    def rows(self, name):
        return self.n.live(self.ids[name])

    def headers(self, key=None, **more):
        return {"authorization": f"Panel {key or self.key}", "host": "memory.example.com", **more}

    def refused(self, headers=None, address="1.2.3.4"):
        with pytest.raises(Refused) as caught:
            self.api.check(self.headers() if headers is None else headers, address)
        return caught.value


@pytest.fixture
def board(tmp_path):
    store = Store(tmp_path / "data")
    board = Board(tmp_path / "data", store)
    return board


# ---------------------------------------------------------------- habits

def habit(board, name="Walk"):
    return next(h for h in board.state("habit")["habits"] if h["name"] == name)


def tick(board, done=True, name="Walk", **more):
    return board.ok("habit", "tick", habit=habit(board, name)["id"], done=done, **more)


def test_a_habit_is_added_ticked_and_kept_in_the_note(board):
    assert board.state("habit")["habits"] == []
    board.ok("habit", "add", name="  Walk   far ")
    assert board.press("habit", "add", name="walk FAR")[0] == 409
    [h] = tick(board, name="Walk far")["habits"]
    assert (h["name"], h["done"], h["total"], h["streak"], h["best"]) == ("Walk far", True, 1, 1, 1)
    [record] = Items(board.store).all("habit")
    assert record["days"] == "2030-03-10" and record["id"] not in str(board.state("habit"))
    assert board.n.wrote() == []  # the list in Notion is the connection's own work
    [h] = tick(board, done=False, name="Walk far")["habits"]
    assert not h["done"] and h["total"] == 0


def test_the_streak_breaks_but_the_total_stays(board):
    board.ok("habit", "add", name="Walk")
    for day in (10, 11, 12):
        board.time(day, 9)
        tick(board)
    board.time(14, 9)
    h = habit(board)
    assert (h["total"], h["streak"], h["best"], h["done"]) == (3, 0, 3, False)
    tick(board)
    assert habit(board)["streak"] == 1
    tick(board, ago=1)  # the forgotten day joins the two runs
    h = habit(board)
    assert (h["total"], h["streak"], h["best"]) == (5, 5, 5)
    assert h["week"] == [True, True, True, True, False, False, False]  # 11 March 2030 is a Monday


@pytest.mark.parametrize("action,args", [
    ("add", {"name": ""}), ("add", {"name": "x" * 41}), ("add", {"name": 5}), ("add", {}),
    ("tick", {"done": True}), ("tick", {"habit": "nope", "done": True}), ("tick", {"habit": "HERE"}),
    ("tick", {"habit": "HERE", "done": 1}), ("tick", {"habit": "HERE", "done": True, "ago": 7}),
    ("tick", {"habit": "HERE", "done": True, "ago": -1}), ("remove", {"habit": "HERE"})])
def test_habit_presses_that_are_refused(board, action, args):
    board.ok("habit", "add", name="Walk")
    ref = habit(board)["id"]
    status, _ = board.press("habit", action, **{k: ref if v == "HERE" else v for k, v in args.items()})
    assert status == 400 and habit(board)["total"] == 0 and len(board.state("habit")["habits"]) == 1


def test_no_more_habits_than_fit(board):
    for i in range(panels.HABITS_MAX):
        board.ok("habit", "add", name=f"Habit {i}")
    assert board.state("habit")["full"]
    assert board.press("habit", "add", name="One more")[0] == 409


def test_a_habit_taken_off_in_notion_is_not_shown(board):
    board.ok("habit", "add", name="Walk")
    with Items(board.store).change("habit", "test") as records:
        records[0]["removed"] = "2030-03-10"
    assert board.state("habit")["habits"] == []
    board.ok("habit", "add", name="Walk")  # and its name is free again


def test_a_name_that_looks_like_a_secret_is_not_kept(board):
    assert board.press("habit", "add", name="gh" + "p_" + "a1B2" * 7)[0] == 400
    assert board.state("habit")["habits"] == []


# ---------------------------------------------------------------- the door

def test_only_a_hash_of_the_key_is_kept_and_only_for_the_owner(board):
    kept = panels.key_file(board.data).read_text()
    assert board.key not in kept and len(kept.strip()) == 64 and len(board.key) >= 43
    assert panels.key_file(board.data).stat().st_mode & 0o077 == 0 or __import__("os").name == "nt"


def test_no_key_set_means_off_for_everything(board):
    panels.forget_key(board.data)
    assert board.refused().status == 404 and board.refused({}).status == 404


def test_wrong_key_and_owner_token_and_revoked_key(board):
    board.api.check(board.headers(), "a")
    assert board.refused(board.headers("nope")).status == 401
    assert board.refused({"authorization": f"Bearer {board.key}"}).status == 401  # not the owner's scheme
    old = board.key
    board.key = panels.new_key(board.data)
    assert board.refused(board.headers(old)).status == 401
    board.api.check(board.headers(), "a")


def test_the_key_of_the_note_window_opens_the_notes_only(board):
    window = panels.new_key(board.data, panels.window_file)
    assert window not in panels.window_file(board.data).read_text() and window != board.key
    board.api.check(board.headers(window), "a", "note")
    for name in ("", "money", "library", "notes", "theme"):
        with pytest.raises(Refused) as caught:
            board.api.check(board.headers(window), "b", name)
        assert caught.value.status == 401
    board.api.check(board.headers(), "a", "note")   # the embeds' key opens everything, as before
    panels.new_key(board.data)
    board.api.check(board.headers(window), "a", "note")
    panels.forget_key(board.data)
    board.api.check(board.headers(window), "a", "note")
    assert board.refused(board.headers(window)).status == 404


def test_lockout_after_wrong_keys_is_per_address(board):
    for _ in range(panels.WRONG_MAX):
        assert board.refused(board.headers("nope"), "bad").status == 401
    assert board.refused(address="bad").status == 429          # even the right key
    board.api.check(board.headers(), "owner")                   # the owner is elsewhere
    board.tick += panels.WRONG_WINDOW
    board.api.check(board.headers(), "bad")


def test_rate_limit(board):
    for _ in range(panels.PER_MINUTE):
        board.api.check(board.headers(), "a")
    assert board.refused().status == 429
    board.tick += 60
    board.api.check(board.headers(), "a")


@pytest.mark.parametrize("more", [{"sec-fetch-site": "cross-site"}, {"sec-fetch-site": "same-site"},
                                  {"origin": "https://evil.example"}, {"origin": "null"}])
def test_cross_site_requests(board, more):
    assert board.refused(board.headers(**more)).status == 403


def test_own_origin_is_fine(board):
    board.api.check(board.headers(origin="https://memory.example.com", **{"sec-fetch-site": "same-origin"}), "a")


@pytest.mark.parametrize("kind,raw,status", [
    ("application/json", b"{" + b" " * panels.BODY_MAX + b"}", 413), ("text/plain", b"{}", 415),
    ("application/json", b"{not json", 400), ("application/json", b"[1]", 400),
    ("application/json", b"\xff", 400), ("application/json", b'{"action":"add"}', 400),
    ("application/json", b'{"id":"short"}', 400), ("application/json", b"[" * 1500, 400)])
def test_oversized_and_malformed_bodies(kind, raw, status):
    with pytest.raises(Refused) as caught:
        Panels.parse(kind, raw)
    assert caught.value.status == status


@pytest.mark.parametrize("panel", panels.PANELS)
def test_unknown_action(board, panel):
    status, answer = board.press(panel, "delete")
    assert status == 400 and answer["error"] and board.n.wrote() == []


def test_unknown_panel_and_panel_not_set_up(board):
    assert board.api.act("money")[0] == 404
    del board.config["book"]
    board.save()
    assert board.api.act("book")[0] == 404


@pytest.mark.parametrize("panel,action,args", [
    ("water", "add", {"ml": 9, "kind": "water"}), ("water", "add", {"ml": 3001, "kind": "water"}),
    ("water", "add", {"ml": "200", "kind": "water"}), ("water", "add", {"ml": True, "kind": "water"}),
    ("water", "add", {"ml": 200, "kind": "cola"}), ("water", "add", {"ml": 200, "kind": ["water"]}),
    ("sleep", "wake", {"minutes_ago": 721}), ("sleep", "bed", {"minutes_ago": -1}),
    ("sleep", "quality", {"value": "Superb"}), ("sleep", "factor", {"value": "Other"}),
    ("sleep", "clear", {"what": "quality"}), ("game", "start", {"game": "nope"}),
    ("game", "add", {"game": "nope", "minutes": 30}), ("book", "page", {"book": "nope", "page": 1})])
def test_out_of_range(board, panel, action, args):
    board.n.add(board.ids["games"], Name="G", Status="Playing")
    assert board.press(panel, action, **args)[0] == 400 and board.n.wrote() == []


def test_errors_say_nothing_of_notion(board):
    board.n.faults.append(lambda m, p, b: (401, {}, {"code": "unauthorized", "message": "secret-echo"}))
    status, answer = board.api.act("water")
    assert status == 502 and "secret" not in str(answer) and "Notion" in answer["error"]


def test_a_renamed_column_is_a_plain_sentence(board):
    board.config["book"]["fields"]["page"] = "Gone"
    board.save()
    board.n.add(board.ids["books"], Name="B", Status="Reading", Pages=10)
    assert board.api.act("book") == (500, {"error": panels.MISCONFIGURED})


# ---------------------------------------------------------------- water

def test_water_adds_to_todays_row_and_undoes(board):
    day = board.n.add(board.ids["days"], Date="2030-03-10", Goal=2000)
    board.ok("water", "add", ml=200, kind="water")
    board.time(10, 12, 30)
    state = board.ok("water", "add", ml=330, kind="tea")
    assert state["total"] == 530 and state["goal"] == 2000 and state["undo"]
    assert state["drinks"][0] == {"time": "12:30", "ml": 330, "kind": "tea"}
    assert [board.n.cell(r, "Day") for r in board.rows("drinks")] == [[day["id"]]] * 2
    assert board.n.cell(board.rows("drinks")[0], "Time") == "2030-03-10T12:00:00+03:00"
    assert day["id"] not in str(state)
    assert board.ok("water", "undo")["total"] == 200
    assert board.ok("water", "undo")["total"] == 0
    assert board.press("water", "undo")[0] == 409 and len(board.rows("days")) == 1


def test_missing_day_row_is_made_at_the_press_not_at_a_look(board):
    assert board.state("water") == {"total": 0, "goal": 2500, "drinks": [], "kinds": ["water", "tea", "coffee"], "amounts": [200, 330, 500],
                                    "week": [{"date": f"2030-03-{d:02}", "ml": 0} for d in range(4, 11)], "undo": False}
    assert board.rows("days") == []
    board.ok("water", "add", ml=200, kind="water")
    [day] = board.rows("days")
    assert board.n.cell(day, "Date") == "2030-03-10" and board.n.cell(day, "Goal") == 2500
    board.ok("water", "undo")
    assert board.rows("days") == [day]  # undo takes back the drink only


def test_day_row_from_the_template(board):
    board.config["water"]["template"] = "tmpl-1"
    board.config["timezone"] = "Europe/Istanbul"
    board.save()
    board.ok("water", "add", ml=200, kind="water")
    made = next(b for m, p, b in board.n.log if p == "/v1/pages" and "template" in b)
    assert made["template"] == {"type": "template_id", "template_id": "tmpl-1", "timezone": "Europe/Istanbul"}


def test_a_drink_is_called_by_its_kind_and_gets_the_icon(board):
    board.ok("water", "add", ml=200, kind="tea")
    assert board.rows("drinks")[0]["icon"] is None
    board.config["water"]["icon"] = {"name": "water", "color": "purple"}
    board.save()
    board.ok("water", "add", ml=200, kind="water")
    rows = board.rows("drinks")
    assert [board.n.cell(r, "Name") for r in rows] == ["Tea", "Water"]
    assert rows[1]["icon"] == {"type": "icon", "icon": {"name": "water", "color": "purple"}}


@pytest.mark.parametrize("panel,name,press", [
    ("sleep", "nights", ("bed", {})), ("game", "sessions", ("start", {})), ("game", "sessions", ("add", {"minutes": 30}))])
def test_new_nights_and_sessions_from_a_template(board, panel, name, press):
    game = handle_of(board.n.add(board.ids["games"], Name="Lantern Road", Status="Playing")["id"])
    board.config[panel]["template"] = "tmpl-2"
    board.save()
    board.time(10, 23)
    board.ok(panel, press[0], **press[1], **({"game": game} if panel == "game" else {}))
    [row] = board.rows(name)
    assert board.n.cell(row, "Name") == "From the template" and board.n.cell(row, "Date") == "2030-03-10"
    if press[0] == "start":  # its title is the template's; the game is known by the relation
        assert board.state("game")["running"]["name"] == "Lantern Road"


def test_a_column_that_is_gone_is_a_setting_error(board):
    del board.n.sources[board.ids["books"]]["properties"]["Pages"]
    assert board.api.act("book") == (500, {"error": panels.MISCONFIGURED})


def test_midnight_starts_a_new_day(board):
    board.time(10, 23, 59)
    board.ok("water", "add", ml=200, kind="water")
    board.time(11, 0, 1)
    assert board.state("water")["total"] == 0
    board.ok("water", "add", ml=300, kind="water")
    assert [board.n.cell(r, "Date") for r in board.rows("days")] == ["2030-03-10", "2030-03-11"]


def test_time_zone_of_the_config_decides_the_day(board):
    board.config["timezone"] = "Pacific/Auckland"   # ten hours ahead
    board.save()
    board.ok("water", "add", ml=200, kind="water")
    assert board.n.cell(board.rows("days")[0], "Date") == "2030-03-10"   # 22:00 there

    assert board.n.cell(board.rows("drinks")[0], "Time").endswith("+13:00")


def test_double_tap_writes_once(board):
    first = board.press("water", "add", rid="same-press-1", ml=200, kind="water")
    again = board.press("water", "add", rid="same-press-1", ml=200, kind="water")
    assert first == again and len(board.rows("drinks")) == 1
    board.press("water", "add", rid="same-press-2", ml=200, kind="water")
    assert len(board.rows("drinks")) == 2


def lose(method, path):
    return lambda m, p, b: "lost" if (m, p) == (method, path) else None


def test_a_lost_answer_is_said_and_never_written_twice(board):
    board.n.add(board.ids["days"], Date="2030-03-10")
    board.n.faults.append(lose("POST", "/v1/pages"))
    status, answer = board.press("water", "add", rid="lost-press-1", ml=200, kind="water")
    assert status == 502 and answer["error"] == panels.LOST and answer["state"]["total"] == 200
    board.n.faults.clear()
    assert board.press("water", "add", rid="lost-press-1", ml=200, kind="water")[0] == 502
    assert len(board.rows("drinks")) == 1


def test_a_write_whose_state_cannot_be_read_back_still_says_so(board):
    broken = {"on": False}

    def fault(method, path, body):
        if broken["on"]:
            return 400, {}, {"code": "validation_error"}
        if (method, path) == ("POST", "/v1/pages"):
            broken["on"] = True

    board.n.add(board.ids["days"], Date="2030-03-10")
    board.n.faults.append(fault)
    status, answer = board.press("water", "add", ml=200, kind="water")
    assert status == 200 and answer["state"] is None and answer["note"]


def test_undo_only_of_own_recent_rows(board):
    day = board.n.add(board.ids["days"], Date="2030-03-10")
    board.n.add(board.ids["drinks"], Amount=100, Day=[day["id"]], Kind="Water")
    assert board.press("water", "undo")[0] == 409
    board.ok("water", "add", ml=200, kind="water")
    board.tick += panels.UNDO_FOR
    assert board.press("water", "undo")[0] == 409 and len(board.rows("drinks")) == 2


# ---------------------------------------------------------------- sleep

def test_the_night_changes_at_six_in_the_evening():
    night = lambda d, h, m=0: panels.night_of(dt.datetime(2030, 3, d, h, m, tzinfo=ZONE)).day
    assert [night(10, 17, 59), night(10, 18), night(10, 23, 59), night(11, 0), night(11, 17, 59), night(11, 18)] == \
        [9, 10, 10, 10, 10, 11]


def test_bed_then_wake_over_midnight(board):
    board.time(10, 23, 30)
    state = board.ok("sleep", "bed")
    assert (state["bed"], state["wake"], state["next"]) == ("23:30", None, "wake")
    board.time(11, 7, 45)
    state = board.ok("sleep", "wake")
    assert (state["bed"], state["wake"], state["minutes"], state["night"]) == ("23:30", "07:45", 495, "2030-03-10")
    [row] = board.rows("nights")
    assert board.n.cell(row, "Date") == "2030-03-10" and board.n.cell(row, "Wake") == "2030-03-11T07:45:00+03:00"
    board.time(11, 18)
    assert board.state("sleep")["bed"] is None and board.state("sleep")["next"] == "bed"


def test_a_second_press_never_overwrites(board):
    board.time(10, 23)
    board.ok("sleep", "bed")
    board.time(11, 7)
    assert board.press("sleep", "bed")[0] == 409
    board.ok("sleep", "wake")
    board.time(11, 9)
    assert board.press("sleep", "wake")[0] == 409
    assert board.state("sleep")["bed"] == "23:00" and board.state("sleep")["wake"] == "07:00"


def test_forgotten_wake_and_small_corrections(board):
    board.time(10, 23)
    board.ok("sleep", "bed")
    board.time(11, 18, 30)   # already the next night
    state = board.ok("sleep", "wake", minutes_ago=600)
    assert [board.n.cell(r, "Wake") for r in board.rows("nights")] == ["2030-03-11T08:30:00+03:00"]
    board.time(11, 9)
    assert board.ok("sleep", "wake", minutes_ago=45)["wake"] == "08:15"
    assert board.ok("sleep", "bed", minutes_ago=615)["bed"] == "22:45"
    assert len(board.rows("nights")) == 1


def test_wake_before_bed_is_refused(board):
    board.time(10, 23)
    board.ok("sleep", "bed")
    assert board.press("sleep", "wake", minutes_ago=30)[0] == 409


def test_quality_factors_and_clear(board):
    board.time(11, 9)
    board.ok("sleep", "quality", value="Good")
    board.ok("sleep", "factor", value="Screen")
    board.ok("sleep", "factor", value="Walk")
    state = board.ok("sleep", "factor", value="Screen")
    assert state["quality"] == "Good" and state["factors"] == ["Walk"] and len(board.rows("nights")) == 1
    board.ok("sleep", "wake")
    assert board.ok("sleep", "clear", what="wake")["wake"] is None


def test_times_kept_as_text(board):
    columns = board.n.sources[board.ids["nights"]]["properties"]
    for name in ("Bed", "Wake"):
        columns[name] = {"id": columns[name]["id"], "name": name, "type": "rich_text", "rich_text": {}}
    board.time(10, 23, 10)
    board.ok("sleep", "bed")
    board.time(11, 6, 40)
    state = board.ok("sleep", "wake")
    assert (state["bed"], state["wake"], state["minutes"]) == ("23:10", "06:40", 450)
    assert board.n.cell(board.rows("nights")[0], "Bed") == "23:10"


# ---------------------------------------------------------------- games

def games(board):
    one = board.n.add(board.ids["games"], Name="Lantern Road", Status="Playing")
    board.n.add(board.ids["games"], Name="Old One", Status="Shelved")
    return one, handle_of(one["id"])


def test_start_stop_and_today(board):
    page, game = games(board)
    assert board.state("game")["games"] == [{"id": game, "name": "Lantern Road"}]
    board.ok("game", "start", game=game)
    board.time(10, 12, 10)
    assert board.state("game")["running"] == {"name": "Lantern Road", "id": game, "since": "12:00", "seconds": 600}
    assert board.press("game", "start", game=game)[0] == 409
    board.time(10, 13, 2)
    state = board.ok("game", "stop")
    assert state["running"] is None and state["today"] == 1.05
    [row] = board.rows("sessions")
    assert board.n.cell(row, "Game") == [page["id"]] and board.n.cell(row, "End") == "2030-03-10T13:02:00+03:00"
    assert board.press("game", "stop")[0] == 409


def test_today_counts_a_session_with_only_a_start_and_an_end(board):
    page, _ = games(board)
    for start, end in (("10:00", "11:30"), ("09:00", None), ("08:00", "07:00")):
        board.n.add(board.ids["sessions"], Name="Lantern Road", Game=[page["id"]], Date="2030-03-10",
                    Start=f"2030-03-10T{start}:00+03:00", End=end and f"2030-03-10T{end}:00+03:00")
    assert board.state("game")["today"] == 1.5


def test_a_game_not_being_played_is_not_offered_to_write(board):
    games(board)
    shelved = next(p for p in board.rows("games") if board.n.cell(p, "Status") == "Shelved")
    assert board.press("game", "start", game=handle_of(shelved["id"]))[0] == 400


def test_a_forgotten_session(board):
    _, game = games(board)
    board.ok("game", "start", game=game)
    board.time(11, 9)
    status, answer = board.press("game", "stop")
    assert status == 409 and answer["code"] == "forgotten"
    assert board.n.cell(board.rows("sessions")[0], "End") is None
    board.ok("game", "stop", minutes=90)
    [row] = board.rows("sessions")
    assert board.n.cell(row, "Hours") == 1.5 and board.n.cell(row, "End") == "2030-03-10T13:30:00+03:00"


def test_quick_add_and_midnight(board):
    _, game = games(board)
    assert board.ok("game", "add", game=game, minutes=30)["today"] == 0.5
    board.time(11, 0, 30)
    status, answer = board.press("game", "add", game=game, minutes=120)
    assert status == 200 and answer["state"]["today"] == 0 and "Dün" in answer["note"]
    assert board.ok("game", "undo")["undo"] is True
    assert len(board.rows("sessions")) == 1


PICTURE = "https://files.example.com/a.jpg?signed=1"


def test_the_cover_of_a_game_and_a_book_comes_along(board):
    page, ref = games(board)
    page["properties"]["Cover"]["files"] = [{"type": "file", "file": {"url": PICTURE}}, {"type": "external", "external": {"url": "https://b.example.com"}}]
    assert next(g for g in board.state("game")["games"] if g["id"] == ref)["cover"] == PICTURE
    board.n.add(board.ids["books"], Name="Bare", Status="Reading", Page=1, Pages=9)
    board.n.add(board.ids["books"], Name="Odd", Status="Reading", Page=1, Pages=9, Cover=["javascript:alert(1)", "http://a.example.com/x.png"])
    board.n.add(board.ids["books"], Name="Dressed", Status="Reading", Page=1, Pages=9, Cover=[PICTURE])
    assert [b.get("cover") for b in board.state("book")["books"]] == [None, None, PICTURE]


def test_a_picture_column_that_is_gone_does_not_stop_the_panel(board):
    _, ref = games(board)
    board.config["game"]["fields"]["games"]["cover"] = "Renamed"
    board.config["book"]["fields"].pop("cover")
    board.save()
    assert ref in [g["id"] for g in board.state("game")["games"]] and board.state("book")["books"] == []
    assert board.ok("game", "add", game=ref, minutes=30)["today"] == 0.5


def test_games_stand_in_the_order_of_their_states_and_the_running_one_is_named(board):
    prop = board.n.sources[board.ids["games"]]["properties"]["Status"]
    prop["status"]["options"].append({"id": "end", "name": "Endless"})
    board.config["game"]["playing"] = ["Playing", "Endless"]
    board.save()
    endless = board.n.add(board.ids["games"], Name="Arena", Status="Endless")
    board.n.add(board.ids["games"], Name="Lantern", Status="Playing")
    assert [g["name"] for g in board.state("game")["games"]] == ["Lantern", "Arena"]
    running = board.ok("game", "start", game=handle_of(endless["id"]))["running"]
    assert (running["id"], running["name"]) == (handle_of(endless["id"]), "Arena")


# ---------------------------------------------------------------- books

def test_book_page(board):
    book = board.n.add(board.ids["books"], Name="The Glass Orchard", Status="Reading", Page=10, Pages=300)
    board.n.add(board.ids["books"], Name="Done", Status="Read", Page=5, Pages=5)
    ref = handle_of(book["id"])
    assert board.state("book")["books"] == [{"id": ref, "name": "The Glass Orchard", "page": 10, "pages": 300, "end": None}]
    assert board.ok("book", "page", book=ref, page=300)["books"][0]["page"] == 300
    assert board.press("book", "page", book=ref, page=301)[0] == 400
    assert board.press("book", "page", book=ref, page=-1)[0] == 400


def test_the_documented_example_names_every_column_the_code_reads(board):
    from pathlib import Path
    text = (Path(__file__).resolve().parent.parent / "docs" / "notion-tuslar.md").read_text(encoding="utf-8")
    example = json.loads(text.split("```json\n")[1].split("```")[0])

    def shape(value):
        return {k: shape(v) if k in ("water", "sleep", "game", "book", "people", "market", "watch", "podcast", "fields", "days",
                                     "drinks", "sessions", "games")
                and isinstance(v, dict) else None for k, v in value.items() if k not in ("template", "timezone")}

    assert shape(example) == shape(board.config)


# ---------------------------------------------------------------- over HTTP

@pytest.fixture
def web(tmp_path, monkeypatch):
    from starlette.testclient import TestClient
    from council.server import build

    monkeypatch.setenv("COUNCIL_TOKEN", "t0k")
    data = tmp_path / "data"
    app, _ = build(str(data))
    b = Board(data, Store(data))
    b.at = dt.datetime.now().astimezone()
    monkeypatch.setattr(panels, "Client", b.n.client)
    with TestClient(app, base_url="http://127.0.0.1:8765") as c:
        yield c, b


def test_over_http(web):
    c, b = web
    auth = {"Authorization": f"Panel {b.key}"}
    r = c.get("/api/panel/water", headers=auth)
    assert r.status_code == 200 and r.headers["cache-control"] == "no-store"
    assert not any(h.startswith("access-control") for h in r.headers)
    r = c.post("/api/panel/water", headers=auth, json={"action": "add", "ml": 200, "kind": "water", "id": "http-press"})
    assert r.status_code == 200 and r.json()["state"]["total"] == 200
    assert c.post("/api/panel/water", headers=auth, content=b"{" * (panels.BODY_MAX + 9000)).status_code == 413
    assert c.get("/api/panel/water", headers={"Authorization": "Bearer t0k"}).status_code == 401
    assert c.get("/api/panel/water", headers={**auth, "Sec-Fetch-Site": "cross-site"}).status_code == 403
    assert c.options("/api/panel/water").status_code == 405
    assert c.get("/api/health", headers=auth).status_code == 401  # the panel key opens nothing else
    panels.forget_key(b.data)
    r = c.get("/api/panel/water", headers=auth)
    assert r.status_code == 404 and r.headers["cache-control"] == "no-store"


# ---------------------------------------------------------------- the look of the embedded pages

def wait(is_so, seconds=5):
    until = time.monotonic() + seconds
    while not is_so():
        assert time.monotonic() < until, "it did not happen"
        time.sleep(0.01)


def test_the_look_is_one_word_kept_beside_the_key(board):
    assert board.api.act("theme") == (200, {"state": NO_LOOK})   # none was chosen yet: no answer speaks of it
    assert "theme" not in board.api.act("water")[1]
    status, answer = board.press("theme", "set", value="kuzu")
    assert (status, answer) == (200, {"state": {"theme": "kuzu"}, "theme": "kuzu"})
    assert panels.theme_file(board.data).read_text(encoding="utf-8") == "kuzu\n"
    assert board.api.act("water")[1]["theme"] == board.api.act("wait")[1]["theme"] == "kuzu"   # an open page hears of it there
    assert Panels(board.data, client=board.n.client, store=board.store).look() == "kuzu"   # a restart does not lose it


@pytest.mark.parametrize("value", ("", "K", "../key", "a b", "kuzu\n", "x" * 21, None, 3, ["kuzu"]))
def test_a_look_that_is_no_plain_word_is_refused(board, value):
    board.press("theme", "set", value="ascii")
    assert board.press("theme", "set", value=value)[0] == 400
    assert board.press("theme", "add", value="kuzu")[0] == 400
    assert board.api.look() == "ascii"
    panels.theme_file(board.data).write_text("<script>\n", encoding="utf-8")   # a damaged file is as none
    assert board.api.look() == ""


def test_the_look_is_read_without_the_key_and_changed_only_with_it(web):
    c, b = web
    auth = {"Authorization": f"Panel {b.key}"}
    assert c.get("/api/panel/theme").json() == {"theme": ""}
    body = {"action": "set", "value": "renkli", "id": "look-press"}
    assert c.post("/api/panel/theme", json=body).status_code == 401
    assert c.post("/api/panel/theme", json=body, headers={"Authorization": "Panel wrong"}).status_code == 401
    assert c.get("/api/panel/theme").json() == {"theme": ""}
    assert c.post("/api/panel/theme", json=body, headers=auth).json()["theme"] == "renkli"
    r = c.get("/api/panel/theme")
    assert r.json() == {"theme": "renkli"} and r.headers["cache-control"] == "no-store"
    assert c.get("/api/panel/theme", headers=auth).json() == {
        "state": {"theme": "renkli"}, "theme": "renkli"}
    panels.forget_key(b.data)
    assert c.get("/api/panel/theme").json() == {"theme": ""}   # panels off: it says nothing


@pytest.fixture
def pictures(board):
    """A page with two dividers, another block, and a list with a picture on each card."""
    n = board.n
    a, b = n.block("page", "image", type="file", file={"url": "https://files.example.com/old.svg"}), n.block("page", "image", type="external", external={"url": "https://x.example.com/y.svg"})
    other = n.block("page", "paragraph", rich_text=[])
    sleeves = n.new_source(Name="title", Cover="files")
    rows = [n.add(sleeves, Name=f"Day {i}", Cover=[]) for i in range(3)]
    template = n.add(board.ids["games"], Name="Template", Cover=[])
    board.config["pictures"] = {"address": "https://memory.example.com/pictures/", "blocks": {a["id"]: "yolda", b["id"]: "i-gece"},
                                "cells": [{"page": template["id"], "column": "Cover", "name": "kart-su"}], "lists": [{"source": sleeves, "column": "Cover", "name": "kart-su"}]}
    board.save()
    board.parts = a, b, other, rows, template
    return board


def shown(board, page):
    return [f["external"]["url"].rpartition("/pictures/")[2] for f in board.n.cell(page, "Cover")]


def test_the_pictures_of_the_pages_follow_the_look(pictures):
    a, b, other, rows, template = pictures.parts
    pictures.press("theme", "set", value="kuzu")
    wait(lambda: pictures.api.painter.painted() == "kuzu")
    assert a["image"] == {"type": "external", "external": {"url": "https://memory.example.com/pictures/kuzu/yolda.svg"}}
    assert b["image"]["external"]["url"].endswith("/kuzu/i-gece.svg") and other["paragraph"] == {"rich_text": []}
    assert [shown(pictures, p) for p in (*rows, template)] == [["kuzu/kart-su.svg"]] * 4
    assert pictures.api.painter.paint() is None   # they have it: nothing is sent again


def test_a_look_chosen_meanwhile_wins(pictures):
    painter = pictures.api.painter
    looks = iter(["ascii", "ascii", "piksel"])
    painter.look = lambda: next(looks, "piksel")   # it changes after the first picture
    done, failed = painter.run()
    assert (done, failed) == (6, []) and painter.painted() == "piksel"
    assert pictures.parts[0]["image"]["external"]["url"].endswith("/piksel/yolda.svg")


def test_a_picture_that_cannot_be_changed_is_named_and_tried_again(pictures):
    pictures.config["pictures"]["blocks"][pictures.parts[2]["id"]] = "guc"   # a paragraph
    pictures.config["pictures"]["blocks"] |= {"no id": "guc", pictures.parts[0]["id"]: "../key"}   # never sent
    pictures.save()
    pictures.api.painter.look = lambda: "ascii"
    assert pictures.api.painter.run() == (5, ["guc"]) and pictures.api.painter.painted() == ""
    assert "/ascii/" not in json.dumps(pictures.parts[0])


def test_blocks_out_of_reach_do_not_stop_the_rest_but_a_silent_notion_does(pictures, monkeypatch):
    gone = {f"{i:08d}-0000-0000-0000-000000000000": f"t-{i}" for i in range(7)}
    pictures.config["pictures"]["blocks"] = {**gone, **pictures.config["pictures"]["blocks"]}
    pictures.save()
    pictures.api.painter.look = lambda: "ascii"
    assert pictures.api.painter.run() == (6, list(gone.values()))
    sent = []

    class Silent:
        def call(self, *request, **more):
            sent.append(request)
            raise panels.NotionError("no", "", 503)

    monkeypatch.setattr(pictures.api.painter, "_make", lambda token, stop: Silent())
    assert pictures.api.painter.run() == (0, list(gone.values())[:5]) and len(sent) == 5


def test_without_named_pictures_a_look_asks_nothing_of_notion(board):
    before = len(board.n.log)
    board.press("theme", "set", value="ascii")
    assert board.api.painter.paint() is None and board.api.painter.run() == (0, [])
    assert len(board.n.log) == before


# ---------------------------------------------------------------- connecting the embeds

@pytest.fixture
def cli(tmp_path):
    import argparse
    from council import notion_cli

    Store(tmp_path / "data")
    b, said = Board(tmp_path / "data", Store(tmp_path / "data")), []
    panels.forget_key(b.data)
    b.files.save_config({"page": b.n.root, "lists": ["notes"], "lang": "tr"})

    def go(*argv):
        ap = argparse.ArgumentParser()
        notion_cli.add_parser(ap.add_subparsers(dest="cmd"))
        said.clear()
        code = notion_cli.run(ap.parse_args(["notion", *argv]), b.data, b.n.client, said.append, lambda _: "")
        return code, "\n".join(said)

    return go, b


def key_in(block):
    return block["embed"]["url"].split("#k=")[1]


def test_cli_connects_every_embed_and_never_prints_the_key(cli):
    from fake_panels import ADDRESS
    go, b = cli
    n = b.n
    column = n.block(n.root, "column_list", True)
    callout = n.block(column["id"], "callout", True)
    synced = n.block(n.root, "synced_block", True, synced_from=None)
    n.block(n.root, "synced_block", True, synced_from={"block_id": synced["id"]})
    child = n.block(n.root, "child_page", True, title="Sub")
    mine = [n.embed(callout["id"], ADDRESS + "?w=su"), n.embed(synced["id"], ADDRESS + "?w=uyku&boy=kucuk#k=old"),
            n.embed(child["id"], ADDRESS + "?w=oyun")]
    other = n.embed(n.root, "https://elsewhere.example/hafiza/tus/?w=su")
    code, text = go("panels", "on")
    assert code == 0 and "3 panels" in text
    key = key_in(mine[0])
    assert key not in text and {key_in(x) for x in mine} == {key} and "#" not in other["embed"]["url"]
    assert mine[1]["embed"]["url"] == f"{ADDRESS}?w=uyku&boy=kucuk#k={key}"
    b.api.check(b.headers(key), "a")
    code, text = go("panels", "status")
    assert "on" in text and "water" in text and key not in text
    go("panels", "on")
    assert key_in(mine[0]) != key and b.refused(b.headers(key)).status == 401
    assert go("panels", "off")[0] == 0 and b.refused(b.headers(key_in(mine[0]))).status == 404


def test_cli_hands_the_window_a_key_but_never_shows_it(cli, monkeypatch):
    go, b = cli
    code, key = go("panels", "window")
    assert code == 0 and len(key) >= 43 and "\n" not in key
    b.api.check(b.headers(key), "a", "note")
    monkeypatch.setattr("sys.stdout.isatty", lambda: True, raising=False)
    code, text = go("panels", "window")
    assert code == 2 and "HizliNot" in text
    b.api.check(b.headers(key), "a", "note")   # and the old one is still good


def test_the_clock_gets_the_key_only_when_it_can_tell_the_weather(cli):
    from fake_panels import ADDRESS
    go, b = cli
    clocks = "https://memory.example.com/hafiza/widget"
    clock, phone, moon = (b.n.embed(b.n.root, f"{clocks}/?w={w}") for w in ("saat", "telefon&tarih=2030-01-31", "ay"))
    panel = b.n.embed(b.n.root, ADDRESS + "?w=su")
    assert "1 panels" in go("panels", "on")[1] and "#" not in clock["embed"]["url"]
    config = panels.load_config(b.data) | {"clock": clocks + "/", "weather": {"lat": 40.0, "lon": 29.0}}
    b.files.write(panels.config_file(b.data), json.dumps(config))
    assert "3 panels" in go("panels", "on")[1]
    assert key_in(clock) == key_in(phone) == key_in(panel) and "#" not in moon["embed"]["url"]


def test_cli_without_embeds_or_config_changes_nothing(cli):
    go, b = cli
    assert go("panels", "on")[0] == 2 and not panels.stored_hash(b.data)
    panels.config_file(b.data).unlink()
    assert go("panels", "on")[0] == 2
    assert go("panels")[1].startswith("panels       off")
    assert go("status", "on")[0] == 2


def test_cli_says_what_failed_without_the_key(cli):
    from fake_panels import ADDRESS
    go, b = cli
    block = b.n.embed(b.n.root, ADDRESS)
    b.n.faults.append(lambda m, p, body: (400, {}, {"code": "validation_error", "message": str(body)})
                      if m == "PATCH" else None)
    code, text = go("panels", "on")
    assert code == 1 and "0 panels connected" in text and "#k=" not in text and block["embed"]["url"] == ADDRESS
