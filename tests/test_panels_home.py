"""The home page's panels (council/panels_home.py): what each shows, writes and takes back. All data is made up."""
import datetime as dt
import json
import threading

import pytest

from council import notion, panels
from council.items import Items
from council.panels import handle_of
from council.store import Store
from test_panels import Board

TODAY = "2030-03-10"  # a Sunday


@pytest.fixture
def board(tmp_path):
    return Board(tmp_path / "data", Store(tmp_path / "data"))


def on(days):
    return (dt.date.fromisoformat(TODAY) + dt.timedelta(days)).isoformat()


def add(board, kind, title, **fields):
    return Items(board.store).add(kind, title, fields)


def records(board, kind):
    return {r["title"]: r for r in Items(board.store).all(kind)}


def refused(board, panel, action, status=400, **args):
    got, answer = board.press(panel, action, **args)
    assert got == status and answer["error"], answer
    return answer["error"]


def no_ids(board, state, *kinds):
    text = json.dumps(state)
    assert not any(r["id"] in text for kind in kinds for r in Items(board.store).all(kind))
    assert not any(page in text for page in board.n.pages)


# ---------------------------------------------------------------- tasks

@pytest.mark.parametrize("panel", ["wait", "doing"])
def test_tasks_are_listed_added_done_and_taken_back(board, panel):
    mine = {"waiting": True} if panel == "wait" else {"status": "doing"}
    add(board, "task", "No date", **mine)
    add(board, "task", "Soon " + "x" * 100, due=on(2), next="y" * 300, area="Home", **mine)
    add(board, "task", "Someone else's turn", **({"status": "doing"} if panel == "wait" else {"waiting": True}))
    add(board, "task", "Plain")
    state = board.state(panel)
    soon, undated = state["tasks"]
    assert (len(soon["name"]), len(soon["next"]), soon["area"], soon["days"]) == (80, 160, "Home", 2)
    assert (undated["name"], undated["next"], undated["area"], undated["days"]) == ("No date", "", "", None)
    assert state["undo"] is False
    no_ids(board, state, "task")

    status, answer = board.press(panel, "done", task=undated["id"])
    assert status == 200 and answer["note"] == "No date bitti."
    assert records(board, "task")["No date"]["status"] == "done" and "waiting" not in records(board, "task")["No date"]
    assert len(answer["state"]["tasks"]) == 1 and answer["state"]["undo"]

    assert len(board.ok(panel, "add", name="  New   one ")["tasks"]) == 2
    assert refused(board, panel, "add", 409, name="new ONE")
    board.ok(panel, "undo")  # the added one goes
    assert records(board, "task")["New one"]["removed"] == TODAY
    state = board.ok(panel, "undo")  # then the finished one comes back as it was
    back = records(board, "task")["No date"]
    assert back.get("status") == mine.get("status", "todo") and back.get("waiting") == mine.get("waiting")
    assert len(state["tasks"]) == 2 and not state["undo"]
    refused(board, panel, "undo", 409)
    assert board.n.wrote() == []


@pytest.mark.parametrize("action,args", [
    ("add", {"name": ""}), ("add", {"name": "x" * 81}), ("add", {"name": 3}), ("done", {"task": "nope"}),
    ("done", {}), ("add", {"name": "gh" + "p_" + "a1B2" * 7}), ("delete", {})])
def test_task_presses_that_are_refused(board, action, args):
    refused(board, "wait", action, **args)
    assert Items(board.store).all("task") == []


def test_undo_lasts_ten_minutes(board):
    board.ok("wait", "add", name="One")
    board.tick += panels.UNDO_FOR
    assert not board.state("wait")["undo"]
    refused(board, "wait", "undo", 409)


def test_a_press_sent_twice_writes_once(board):
    for _ in range(2):
        assert board.press("wait", "add", rid="same-press-1", name="One")[0] == 200
    assert len(Items(board.store).all("task")) == 1


def test_dates_near_first_and_the_overdue_of_a_month(board):
    add(board, "task", "Long gone", due=on(-31))
    add(board, "task", "Late", due=on(-30), note="n" * 200)
    for i in range(12):
        add(board, "task", f"T{i:02}", due=on(12 - i))
    add(board, "task", "No date")
    state = board.state("dates")
    assert state["today"] == TODAY and len(state["dates"]) == 8
    assert [(d["name"], d["days"]) for d in state["dates"][:2]] == [("Late", -30), ("T11", 1)]
    assert len(state["dates"][0]["note"]) == 160
    no_ids(board, state, "task")
    refused(board, "dates", "done")


# ---------------------------------------------------------------- the calendar and birthdays

def person(board, name, born, group="Aile"):
    return board.n.add(board.ids["people"], Name=name, Birthday=born, Group=group)


def test_the_month_and_the_three_after_it(board):
    add(board, "task", "First day", due="2030-03-01")
    add(board, "task", "Last day", due="2030-06-30")
    add(board, "task", "Too late", due="2030-07-01")
    add(board, "task", "Too early", due="2030-02-28")
    add(board, "money", "Rent", flow="payment", amount=10, date=on(3))
    add(board, "money", "Paid", flow="payment", amount=10, date=on(3), paid=True)
    add(board, "workout", "Run", date=on(-1), done=True)
    add(board, "workout", "Skipped", date=on(-2))
    person(board, "May Born", "1990-05-02")
    person(board, "January Born", "1990-01-02")
    state = board.state("month")
    assert [(e["name"], e["kind"]) for e in state["events"]] == [
        ("First day", "task"), ("Run", "workout"), ("Rent", "pay"), ("May Born", "birthday"), ("Last day", "task")]
    no_ids(board, state, "task", "money", "workout")
    refused(board, "month", "add")


def test_the_month_without_people_still_answers(board):
    add(board, "task", "A", due=on(1))
    person(board, "Somebody", "1990-03-12")
    board.n.faults.append(lambda m, p, b: (400, {}, {"code": "validation_error"}) if "query" in p else None)
    assert [e["name"] for e in board.state("month")["events"]] == ["A"]
    board.n.faults.clear()
    del board.config["people"]
    board.save()
    assert [e["name"] for e in board.state("month")["events"]] == ["A"]


def test_the_month_is_cut_off(board):
    for i in range(170):
        add(board, "money", f"P{i}", flow="payment", amount=1, date=on(1))
    assert len(board.state("month")["events"]) == 160


def test_birthdays_in_the_order_they_come(board):
    person(board, "Yesterday", "1990-03-09")
    person(board, "Today", "2000-03-10", "İş")
    person(board, "Old year", "1900-03-11")
    person(board, "Leap", "2000-02-29")
    board.n.add(board.ids["people"], Name="Unknown")
    for i in range(10):
        person(board, f"Later {i}", "1990-12-01")
    state = board.state("people")
    first, second = state["people"][:2]
    assert len(state["people"]) == 8
    assert (first["name"], first["days"], first["age"], first["group"]) == ("Today", 0, 30, "İş")
    assert (second["name"], second["age"]) == ("Old year", None)
    no_ids(board, state)
    assert panels.Panels.now(board.api).year == 2030  # 2031 has no 29 February
    board.at = board.at.replace(year=2031, month=2, day=20)
    leap = next(p for p in board.state("people")["people"] if p["name"] == "Leap")
    assert (leap["date"], leap["age"]) == ("2031-03-01", 31)
    refused(board, "people", "add")


# ---------------------------------------------------------------- money

def budgets(board):
    add(board, "budget", "Kitchen", limit=1000, covers="Food, Eating out")
    add(board, "budget", "Food", limit=600)
    add(board, "budget", "Fun", limit=200)
    add(board, "money", "Pay day", flow="income", amount=5000, date="2030-03-01")
    add(board, "money", "Lunch", flow="expense", amount=150, category="Eating out", date=TODAY)
    add(board, "money", "Film", flow="expense", amount=180, category="Fun", date="2030-03-02")
    add(board, "money", "Old", flow="expense", amount=999, category="Fun", date="2030-02-27")
    add(board, "money", "Film again", flow="expense", amount=1, category="Fun", date="2030-02-26")


def test_the_budget_of_this_month(board):
    budgets(board)
    state = board.state("budget")
    assert (state["first"], state["last"], state["day"], state["days"]) == ("2030-03-01", "2030-03-31", 10, 31)
    assert (state["limit"], state["spent"], state["left"]) == (1200, 330, 870)  # Food is inside Kitchen
    assert (state["income"], state["expense"], state["today"]) == (5000, 330, 150)
    assert [r["name"] for r in state["rows"]] == ["Fun", "Kitchen", "Food"]
    assert state["categories"] == ["Fun", "Eating out", "Food"]
    no_ids(board, state, "budget", "money")


def test_spend_and_take_back(board):
    budgets(board)
    status, answer = board.press("budget", "spend", amount=450, category="Food")
    assert status == 200 and answer["note"] == "450 TL Food yazıldı."
    assert answer["state"]["today"] == 600 and answer["state"]["undo"]
    assert board.press("budget", "spend", amount=0.011, category="Fun")[1]["note"] == "0,01 TL Fun yazıldı."
    board.ok("budget", "undo")
    assert board.ok("budget", "undo")["today"] == 150
    assert board.n.wrote() == []


@pytest.mark.parametrize("amount,category", [
    (0, "Food"), (0.001, "Food"), (1000000.5, "Food"), (True, "Food"), ("5", "Food"), (float("inf"), "Food"),
    (5, "Kitchen"), (5, "nope"), (5, None)])
def test_spending_that_is_refused(board, amount, category):
    budgets(board)
    refused(board, "budget", "spend", amount=amount, category=category)
    assert len(Items(board.store).all("money")) == 5


def test_payments_late_ones_first_and_marked_paid(board):
    add(board, "money", "Far", flow="payment", amount=1000, date=on(31))
    add(board, "money", "Edge", flow="payment", amount=100.5, date=on(30), to="Card")
    add(board, "money", "Late", flow="payment", amount=20, date=on(-400))
    add(board, "money", "Not one", flow="expense", amount=7, date=on(1))
    state = board.state("pay")
    assert [(p["name"], p["days"], p["to"]) for p in state["pays"]] == [
        ("Late", -400, ""), ("Edge", 30, "Card"), ("Far", 31, "")]
    assert state["due"] == 120.5
    no_ids(board, state, "money")
    status, answer = board.press("pay", "paid", pay=state["pays"][0]["id"])
    assert status == 200 and answer["note"] == "Late ödendi olarak işaretlendi." and answer["state"]["due"] == 100.5
    assert records(board, "money")["Late"]["paid"] is True
    refused(board, "pay", "paid", pay=state["pays"][0]["id"])
    assert len(board.ok("pay", "undo")["pays"]) == 3 and "paid" not in records(board, "money")["Late"]
    for i in range(12):
        add(board, "money", f"P{i}", flow="payment", amount=1, date=on(1))
    assert len(board.state("pay")["pays"]) == 10


# ---------------------------------------------------------------- training

def test_the_week_of_training(board):
    add(board, "workout", "Legs", day="sun", program="Strength", minutes=40)
    add(board, "workout", "Walk", day="mon")
    add(board, "workout", "Walk", date="2030-03-04", done=True)  # Monday of this week
    state = board.state("train")
    assert (state["today"], state["weekday"], len(state["week"])) == (TODAY, 6, 7)
    assert state["week"][0] == {"day": 0, "name": "Walk", "program": "", "minutes": None, "done": True,
                                "note": "", "part": "", "moves": []}
    assert state["week"][1] == {"day": 1, "name": "", "program": "", "minutes": None, "done": False,
                                "note": "", "part": "", "moves": []}
    assert state["week"][6] == {"day": 6, "name": "Legs", "program": "Strength", "minutes": 40, "done": False,
                                "note": "", "part": "", "moves": []}
    no_ids(board, state, "workout")

    assert board.ok("train", "done")["week"][6]["done"]
    made = [r for r in Items(board.store).all("workout") if r.get("date") == TODAY]
    assert [(r["title"], r["program"], r["minutes"], r["done"]) for r in made] == [("Legs", "Strength", 40, True)]
    assert refused(board, "train", "done", 409) == "Bu gün zaten işaretli."
    refused(board, "train", "done", 409, ago=5)   # Tuesday is not in the routine
    refused(board, "train", "done", 409, ago=6)   # Monday is done
    refused(board, "train", "done", ago=7)
    assert not board.ok("train", "undo")["week"][6]["done"]


def test_training_only_of_this_week(board):
    add(board, "workout", "Walk", day="sat")
    board.time(11, 9)  # Monday
    refused(board, "train", "done", ago=2)


def test_a_day_shows_what_it_is_made_of(board):
    add(board, "exercise", "Row", program="Light", order=2, sets=2, reps="10-12", muscle="Back", note="Easy")
    add(board, "exercise", "Press", program="Light", order=1, sets=3, reps="8", first=40, second=42.5)
    add(board, "exercise", "Plank", muscle="Core")   # of no program: of no day
    add(board, "workout", "Machines", day="tue", program="Light", note="Stop when dizzy")
    add(board, "workout", "Light walk", day="wed", program="Walk")   # its program has no exercises, a name alone does not decide
    state = board.state("train")
    tue, wed = state["week"][1], state["week"][2]
    assert (tue["part"], tue["note"]) == ("Light", "Stop when dizzy")
    assert tue["moves"] == [
        {"name": "Press", "sets": 3, "reps": "8", "muscle": "", "note": "", "kilos": [40, 42.5]},
        {"name": "Row", "sets": 2, "reps": "10-12", "muscle": "Back", "note": "Easy", "kilos": []}]
    assert (wed["part"], wed["moves"]) == ("", [])
    no_ids(board, state, "workout", "exercise")


def test_two_programs_take_turns_over_the_weeks(board):
    for program in ("Strength B", "Strength A"):
        add(board, "exercise", f"Lift of {program[-1]}", program=program)
    for day in ("mon", "wed", "fri"):
        add(board, "workout", "Strength A / B", day=day)

    def parts():
        return [d["part"][-1:] for d in board.state("train")["week"]]
    assert parts() == ["A", "", "B", "", "A", "", ""]
    add(board, "workout", "Strength A / B", date="2030-03-04", done=True)   # this week: its days keep their parts
    assert parts() == ["A", "", "B", "", "A", "", ""]
    add(board, "workout", "Strength A / B", date="2030-02-27", done=True)   # one done before this week: B is next
    add(board, "workout", "Strength A / B", date="2030-02-25")              # written down, not done
    assert parts() == ["B", "", "A", "", "B", "", ""]


# ---------------------------------------------------------------- plans, health, memory

def test_plans_as_they_are_written(board):
    stops = "".join(f"\n## Stop {i} {'x' * 80}\n\ntext\n" for i in range(11))
    board.store.write("personal/plans/trip.md", f"# A trip\n\n- Area: Travel\n\n```\n## not a stop\n```\n{stops}")
    board.store.write("personal/plans/bare.md", "Just three words\n")
    bare, trip = board.state("plans")["plans"]
    assert (trip["name"], trip["area"], len(trip["stops"]), len(trip["stops"][0])) == ("A trip", "Travel", 9, 60)
    assert trip["id"] == handle_of("personal/plans/trip.md") and "personal" not in json.dumps([bare, trip])
    assert (bare["name"], bare["area"], bare["stops"], bare["size"]) == ("bare", "", [], 3)
    refused(board, "plans", "add")


def test_health_weights_and_the_rest(board):
    add(board, "health", "Kilo", type="Kilo", value=80, date=on(-2))
    add(board, "health", "Weight", type="weight", value=79, date=on(-1))
    add(board, "health", "Again", type="weight", value=78.5, date=on(-1))
    for i in range(8):
        add(board, "health", f"M{i}", type=f"measure {i}", value=i, unit="cm", date=on(-i))
    add(board, "health", "M0 older", type="measure 0", value=99, date=on(-50))
    state = board.state("health")
    assert state["weight"] == [{"date": on(-2), "value": 80}, {"date": on(-1), "value": 78.5}]
    assert len(state["others"]) == 6 and state["others"][0] == {"name": "measure 0", "value": 0, "unit": "cm",
                                                                "date": TODAY, "before": {"value": 99, "date": on(-50)}}
    no_ids(board, state, "health")

    status, answer = board.press("health", "weight", value=82.44)
    assert status == 200 and answer["note"] == "82,4 kg yazıldı."
    assert answer["state"]["weight"][-1] == {"date": TODAY, "value": 82.4}
    assert board.ok("health", "weight", value=81)["weight"][-1]["value"] == 81
    assert len(answer["state"]["weight"]) == len(board.state("health")["weight"]) == 3
    assert board.ok("health", "undo")["weight"][-1]["value"] == 82.4
    assert board.ok("health", "undo")["weight"][-1]["date"] == on(-1)


def test_sixty_weights_at_most(board):
    for i in range(65):
        add(board, "health", "Kilo", type="kilo", value=70 + i / 10, date=on(-64 + i))
    weight = board.state("health")["weight"]
    assert len(weight) == 60 and weight[-1]["date"] == TODAY


@pytest.mark.parametrize("value", [19.9, 400.1, True, "80", None, float("nan")])
def test_weights_that_are_refused(board, value):
    refused(board, "health", "weight", value=value)
    assert Items(board.store).all("health") == []


def test_memory_shows_what_the_mirror_would_copy(board):
    board.store.write("projects/garden/soil.md", "# Soil mix\n\ntext\n")
    board.store.write("projects/garden/water.md", "no heading\n")
    board.store.write("loose.md", "# Loose\n")
    board.store.write("projects/garden/key.md", "# Key\n\n" + "gh" + "p_" + "a1B2" * 7 + "\n")
    board.store.write("personal/plans/x.md", "# Not a note\n")
    state = board.state("memory")
    names = {n["name"]: n for n in state["notes"]}
    assert {"Soil mix", "water", "Loose"} <= set(names) and "Key" not in names and "Not a note" not in names
    assert (names["Soil mix"]["project"], names["Soil mix"]["kind"], names["Loose"]["project"]) == ("garden", "note", "")
    assert state["total"] == len(state["notes"]) and state["projects"] == [{"name": "garden", "count": 2}]
    assert ".md" not in json.dumps(state)
    board.store.write("projects/garden/new.md", "# New\n")  # a changed set of notes is read again at once
    assert board.state("memory")["total"] == state["total"] + 1
    for i in range(30):
        board.store.write(f"n{i}.md", f"# N{i}\n")
    assert len(board.state("memory")["notes"]) == 28
    refused(board, "memory", "add")


# ---------------------------------------------------------------- shopping

def thing(board, name, **cells):
    return board.n.add(board.ids["shopping"], **{"Name": name, "Category": "Market", **cells})


def test_shopping_list_add_take_undo(board):
    milk = thing(board, "Milk", Count=2)
    thing(board, "Due again", Taken=True, Day=on(-7), Repeat="haftalık")
    thing(board, "Not yet", Taken=True, Day=on(-6), Repeat="haftalık")
    thing(board, "Bought", Taken=True, Day=TODAY)
    thing(board, "Elsewhere", Category="Ev")
    state = board.state("market")
    assert [(i["name"], i["count"]) for i in state["items"]] == [("Milk", 2), ("Due again", 1)]
    assert [b["name"] for b in state["basket"]] == ["Bought"]
    no_ids(board, state)

    state = board.ok("market", "add", name=" Green   tea ")
    made = board.rows("shopping")[-1]
    assert (board.n.cell(made, "Name"), board.n.cell(made, "Category"), board.n.cell(made, "Count")) == \
        ("Green tea", "Market", 1)
    state = board.ok("market", "take", item=handle_of(milk["id"]))
    assert board.n.cell(milk, "Taken") is True and board.n.cell(milk, "Day") == TODAY
    assert [b["name"] for b in state["basket"]] == ["Milk", "Bought"]
    state = board.ok("market", "undo")
    milk = next(p for p in board.rows("shopping") if p["id"] == milk["id"])
    assert board.n.cell(milk, "Taken") is False and board.n.cell(milk, "Day") is None
    assert not board.ok("market", "undo")["undo"] and len(board.rows("shopping")) == 5


def test_a_repeated_item_keeps_its_old_day_after_undo(board):
    row = thing(board, "Eggs", Taken=True, Day=on(-9), Repeat="haftalık")
    board.ok("market", "take", item=handle_of(row["id"]))
    board.ok("market", "undo")
    [row] = board.rows("shopping")
    assert board.n.cell(row, "Taken") is True and board.n.cell(row, "Day") == on(-9)


@pytest.mark.parametrize("action,args", [
    ("add", {"name": ""}), ("add", {"name": "x" * 61}), ("add", {"name": "gh" + "p_" + "a1B2" * 7}),
    ("take", {"item": "nope"}), ("drop", {})])
def test_shopping_presses_that_are_refused(board, action, args):
    refused(board, "market", action, **args)
    assert board.n.wrote() == []


def test_an_item_from_a_template_keeps_its_name(board):
    board.config["market"]["template"] = "tmpl-1"
    board.save()
    board.ok("market", "add", name="Bread")
    assert board.n.cell(board.rows("shopping")[0], "Name") == "Bread"


# ---------------------------------------------------------------- series, films, podcasts

def show(board, name, **cells):
    return board.n.add(board.ids["shows"], **{"Name": name, "Status": "İzliyorum", "Kind": "Dizi", **cells})


def test_the_next_episode_the_next_season_and_the_end(board):
    row = show(board, "Harbour", Season=1, Episode=1, Seasons="2, 2", Minutes=40)
    ref = handle_of(row["id"])
    [s] = board.state("watch")["shows"]
    assert (s["counts"], s["left"], s["minutes"], s["kind"]) == ([2, 2], 3, 40, "Dizi")
    no_ids(board, board.state("watch"))
    notes = [board.press("watch", "next", show=ref)[1]["note"] for _ in range(4)]
    assert notes == ["S1 B2", "S2 B1", "S2 B2", "Harbour bitti."] and board.state("watch")["shows"] == []
    [row] = board.rows("shows")
    assert board.n.cell(row, "Status") == "İzledim" and board.n.cell(row, "Finished") == TODAY
    [s] = board.ok("watch", "undo")["shows"]
    assert (s["season"], s["episode"]) == (2, 2)
    [row] = board.rows("shows")
    assert board.n.cell(row, "Finished") is None


def test_a_film_and_a_series_of_unknown_length(board):
    film = show(board, "Ferry", Kind="Film")
    series = show(board, "Valley", Episode=3, Seasons="many")
    state = board.state("watch")
    assert [(s["counts"], s["left"]) for s in state["shows"]] == [([], None), ([], None)]
    assert board.press("watch", "next", show=handle_of(series["id"]))[1]["note"] == "S1 B4"
    assert board.press("watch", "next", show=handle_of(film["id"]))[1]["note"] == "Ferry bitti."
    refused(board, "watch", "next", show="nope")
    for i in range(8):
        show(board, f"S{i}")
    assert len(board.state("watch")["shows"]) == 6


def episode(board, name, status="Dinlenecek", **cells):
    return board.n.add(board.ids["episodes"], Name=name, Status=status, **cells)


def test_podcast_start_forward_heard(board):
    one = episode(board, "One", Minutes=50)
    ref = handle_of(one["id"])
    for i in range(6):
        episode(board, f"Q{i}")
    state = board.state("podcast")
    assert state["now"] == [] and len(state["queue"]) == 5 and state["queue"][0] == {"id": ref, "name": "One",
                                                                                   "minutes": 50}
    refused(board, "podcast", "forward", episode=ref, by=5)  # not started
    state = board.ok("podcast", "start", episode=ref)
    assert state["now"] == [{"id": ref, "name": "One", "minutes": 50, "minute": 0}]
    for by in (0, 121, 1.5, True):
        refused(board, "podcast", "forward", episode=ref, by=by)
    assert board.ok("podcast", "forward", episode=ref, by=30)["now"][0]["minute"] == 30
    assert board.ok("podcast", "forward", episode=ref, by=120)["now"][0]["minute"] == 50
    assert board.ok("podcast", "heard", episode=ref)["now"] == []
    row = next(p for p in board.rows("episodes") if p["id"] == one["id"])
    assert board.n.cell(row, "Status") == "Dinledim" and board.n.cell(row, "Finished") == TODAY
    assert board.ok("podcast", "undo")["now"][0]["minute"] == 50
    assert board.ok("podcast", "undo")["now"][0]["minute"] == 30
    no_ids(board, board.state("podcast"))


def test_a_show_has_its_cover_and_an_episode_that_of_its_podcast(board):
    one, two = "https://files.example.com/one.jpg?signed=1", "https://files.example.com/two.jpg?signed=2"
    show(board, "Harbour", Cover=[one])
    show(board, "Bare")
    assert [s.get("cover") for s in board.state("watch")["shows"]] == [one, None]
    podcast = board.n.add(board.ids["podcasts"], Name="Deep Sea", Cover=[two])
    episode(board, "First", "Dinliyorum", Podcast=[podcast["id"]])
    episode(board, "Alone", "Dinliyorum")
    assert [e.get("cover") for e in board.state("podcast")["now"]] == [two, None]
    looks = lambda: sum(m == "GET" and "/pages/" in p for m, p, _ in board.n.log)   # noqa: E731
    seen = looks()
    board.tick += 60
    assert board.state("podcast")["now"][0]["cover"] == two and looks() == seen   # the same picture is not asked for again
    board.tick += 600
    assert board.state("podcast")["now"][0]["cover"] == two and looks() == seen + 1


def test_a_podcast_list_that_is_not_shared_leaves_the_panel_as_it_was(board):
    episode(board, "First", "Dinliyorum", Podcast=["00000000-0000-0000-0000-0000000000ff"])
    [now] = board.state("podcast")["now"]
    assert now["name"] == "First" and "cover" not in now
    board.config["podcast"]["fields"]["podcast"] = "Gone"
    board.save()
    assert board.state("podcast")["now"][0]["name"] == "First"


# ---------------------------------------------------------------- the last seven days

def test_water_of_the_week_in_one_query_each(board):
    for back, ml in ((0, 100), (6, 600), (7, 700)):
        day = board.n.add(board.ids["days"], Date=on(-back), Goal=2000)
        board.n.add(board.ids["drinks"], Amount=ml, Kind="Water", Day=[day["id"]])
    since = len(board.n.log)
    state = board.state("water")
    assert [w["ml"] for w in state["week"]] == [600, 0, 0, 0, 0, 0, 100]
    assert state["week"][-1]["date"] == TODAY and state["total"] == 100 and len(state["drinks"]) == 1
    assert sum("query" in p for _, p, _ in board.n.log[since:]) == 2


def test_sleep_of_the_week_in_one_query(board):
    board.time(10, 20)
    for back, quality in ((0, "Good"), (6, "Bad"), (7, "Fair")):
        night = on(-back)
        after = on(1 - back)
        board.n.add(board.ids["nights"], Date=night, Bed=f"{night}T23:00:00+03:00", Wake=f"{after}T07:00:00+03:00",
                    Quality=quality)
    since = len(board.n.log)
    week = board.state("sleep")["week"]
    assert week[0] == {"date": on(-6), "minutes": 480, "quality": "Bad"}
    assert week[1] == {"date": on(-5), "minutes": None, "quality": None}
    assert week[-1] == {"date": TODAY, "minutes": 480, "quality": "Good"}
    assert sum("query" in p for _, p, _ in board.n.log[since:]) == 1


# ---------------------------------------------------------------- kept answers, locks, the door

def queries(board):
    return sum("query" in p for _, p, _ in board.n.log)


def test_a_notion_answer_is_kept_for_twenty_seconds(board):
    board.state("market")
    count = queries(board)
    thing(board, "Soap")
    assert board.state("market")["items"] == [] and queries(board) == count
    board.tick += panels.KEPT_FOR
    assert len(board.state("market")["items"]) == 1
    count = queries(board)
    assert len(board.ok("market", "add", name="Salt")["items"]) == 2  # a press reads anew
    count = queries(board)
    assert len(board.state("market")["items"]) == 2 and queries(board) == count


def test_a_local_panel_does_not_wait_for_notion(board):
    inside, go = threading.Event(), threading.Event()

    def slow(method, path, body):
        if "query" in path:
            inside.set()
            go.wait(20)

    board.n.faults.append(slow)
    held = threading.Thread(target=board.api.act, args=("market",))
    held.start()
    try:
        assert inside.wait(10)
        done = []

        def local():
            done.append(board.ok("wait", "add", name="Quick"))
            done.append(board.state("budget"))

        quick = threading.Thread(target=local)
        quick.start()
        quick.join(10)
        assert len(done) == 2 and held.is_alive()
    finally:
        go.set()
        held.join(20)


def test_local_panels_need_no_notion_token(board):
    board.files.token_file.unlink()
    assert board.api.act("wait")[0] == 200
    assert board.api.act("market")[0] == 404


@pytest.mark.parametrize("name", panels.HOME)
def test_a_panel_not_named_in_the_settings_is_off(board, name):
    del board.config[name]
    board.save()
    assert board.api.act(name)[0] == 404


def test_as_many_presses_as_the_page_needs(board):
    assert panels.PER_MINUTE == 240
    assert set(panels.LOCAL) < set(panels.PANELS)


# ---------------------------------------------------------------- undo and the mirror

@pytest.mark.parametrize("panel,kind,title,press", [
    ("budget", "money", "Fun", ("spend", {"amount": 5, "category": "Fun"})),
    ("wait", "task", "Later", ("add", {"name": "Later"}))])
def test_what_was_taken_back_does_not_come_back_from_notion(board, panel, kind, title, press):
    add(board, "budget", "Fun", limit=100)
    board.files.save_config({"page": board.n.root, "lists": ["tasks", "money"], "lang": "tr", "on": True})

    def sync():
        notion.Sync(board.store, board.n.client(), board.files, board.files.config()).run()

    board.ok(panel, press[0], **press[1])
    sync()
    [record] = Items(board.store).all(kind)
    pages = lambda: [p for p in board.n.pages.values() if not p["in_trash"] and record["id"] in json.dumps(p)]
    assert len(pages()) == 1
    state_file = board.files.state_file.read_text()

    board.n.faults.append(lambda m, p, b: (503, {}, {"code": "service_unavailable"}) if m == "PATCH" else None)
    refused(board, panel, "undo", 502)
    assert "removed" not in Items(board.store).all(kind)[0]
    board.n.faults.clear()
    board.ok(panel, "undo")
    assert board.files.state_file.read_text() == state_file and pages() == []
    for _ in range(2):
        sync()
    [record] = Items(board.store).all(kind)
    assert record["removed"] == TODAY
