"""The newer panels (council/panels_more.py) and what the older ones learned with them. All data is made up."""
import datetime as dt
import json
import threading

import pytest

from council import items, panels, panels_more
from council.items import Items
from council.panels import Panels, handle_of
from council.store import Store
from test_panels import Board
from test_panels_home import TODAY, add, no_ids, on, records, refused


@pytest.fixture
def board(tmp_path):
    return Board(tmp_path / "data", Store(tmp_path / "data"))


def named(rows, name):
    return next(r for r in rows if r["name"] == name)


# ---------------------------------------------------------------- the memory of the panels

def test_a_damaged_memory_is_put_aside_and_begun_again(board):
    kept = board.api.kept
    kept.path.write_text("{ not json", encoding="utf-8")
    assert kept.read() == {}
    with kept.change() as found:
        found["play"] = 5
    assert kept.read() == {"play": 5} and kept.path.with_suffix(".damaged").read_text(encoding="utf-8") == "{ not json"
    assert kept.path.stat().st_mode & 0o777 == 0o600


def test_nothing_is_written_when_nothing_changed(board):
    with board.api.kept.change():
        pass
    assert not board.api.kept.path.exists()


# ---------------------------------------------------------------- the exam

def answer(board, right=True):
    q = board.state("exam")["question"]
    return q, board.ok("exam", "answer", question=q["id"], choice=2 if right else 0)


def test_a_question_is_answered_and_the_reason_is_told(board):
    state = board.state("exam")
    assert (state["days"], state["goal"], state["done"], state["lesson"]) == (17, 20, 0, "a")
    assert state["answered"] is None and len(state["question"]["options"]) == 5
    assert "answer" not in state["question"] and "üç." not in json.dumps(state)   # the page does not know it beforehand
    assert board.state("exam")["question"] == state["question"]   # looking again does not change it
    q, state = answer(board)
    assert state["answered"] == {"choice": 2, "answer": 2, "why": "Çünkü üç."} and state["question"]["id"] == q["id"]
    assert (state["done"], state["right"], state["weak"]) == (1, 1, [])
    assert named(state["lessons"], "Bulut Bilgisi")["ready"] == pytest.approx(0.7 / 3, abs=0.001)
    assert refused(board, "exam", "answer", 409, question=q["id"], choice=1)   # once is enough
    state = board.ok("exam", "next")
    assert state["answered"] is None and state["question"]["id"] != q["id"]
    _, state = answer(board, right=False)
    assert (state["done"], state["right"]) == (2, 1) and state["weak"] == [state["question"]["topic"]]


def test_a_wrong_question_comes_back_after_three_days(board):
    q, _ = answer(board, right=False)
    for day in (11, 12):
        board.time(day, 9)
        board.ok("exam", "lesson", lesson="a")
        assert board.state("exam")["question"]["id"] != q["id"]
    board.time(13, 9)
    board.ok("exam", "lesson", lesson="a")
    assert board.state("exam")["question"]["id"] == q["id"]


def test_the_lessons_take_turns_and_the_last_day_mixes_them(board):
    for _ in range(5):
        answer(board)
        board.ok("exam", "next")
    board.time(11, 9)
    assert board.state("exam")["lesson"] == "b"
    board.time(26, 9)
    state = board.state("exam")
    assert (state["days"], state["lesson"]) == (1, "") and state["question"]
    board.time(28, 9)
    assert board.state("exam")["days"] == 0


def test_the_day_ends_and_ten_more_can_be_asked_for(board):
    board.config["exam"]["goal"] = 2
    board.save()
    for _ in range(2):
        answer(board)
        state = board.ok("exam", "next")
    assert state["question"] is None and state["done"] == state["goal"] == 2
    state = board.ok("exam", "more")
    assert state["goal"] == 12 and state["question"]


def test_an_exam_without_questions_is_off(board):
    (board.files.root / "panels.questions.json").unlink()
    status, answer_ = board.api.act("exam")
    assert status == 404 and answer_["code"] == "off"
    assert board.state("today")["items"] == []   # and the day does without it


# ---------------------------------------------------------------- today

def test_today_gathers_what_is_left_and_ticks_it_where_it_belongs(board):
    add(board, "task", "Return the book", due=TODAY, next="Before six")
    add(board, "task", "Next week", due=on(7))
    add(board, "task", "Long gone", due=on(-40))
    add(board, "money", "Rent", flow="payment", amount=1200, date=on(-2))
    add(board, "money", "Later", flow="payment", amount=5, date=on(3))
    add(board, "workout", "Walk", day="sun", minutes=30)
    for name in ("Sport", "Guitar"):
        add(board, "habit", name)
    board.config["train"] = {"habit": "sport"}
    board.save()
    state = board.state("today")
    assert [(x["kind"], x["name"], x["note"]) for x in state["items"]] == [
        ("exam", "Bulut Bilgisi", "0 / 20 soru"), ("task", "Return the book", "Before six"),
        ("pay", "Rent", "1.200 TL, 2 gün geçti"), ("train", "Walk", "30 dakika"), ("habit", "Guitar", "")]
    no_ids(board, state, "task", "money", "workout", "habit")

    def press(name, action="done"):
        return named(board.ok("today", action, item=named(board.state("today")["items"], name)["id"])["items"], name)

    assert press("Return the book")["done"] and records(board, "task")["Return the book"]["status"] == "done"
    assert press("Rent")["done"] and records(board, "money")["Rent"]["paid"]
    assert press("Walk")["done"] and records(board, "workout")["Walk"]["done"]
    assert records(board, "habit")["Sport"]["days"] == TODAY   # the two go together
    assert press("Guitar")["done"] and records(board, "habit")["Guitar"]["days"] == TODAY
    assert not press("Guitar", "undone")["done"] and not records(board, "habit")["Guitar"].get("days")
    assert not press("Return the book", "undone")["done"] and records(board, "task")["Return the book"]["status"] == "todo"
    assert refused(board, "today", "done", item=named(board.state("today")["items"], "Rent")["id"])   # that one is taken back by undo


def test_one_undo_takes_back_all_a_press_did(board):
    add(board, "workout", "Walk", day="sun")
    add(board, "habit", "Sport")
    board.config["train"] = {"habit": "Sport"}
    board.save()
    status, answer_ = board.press("train", "done")
    assert status == 200 and answer_["note"] == "Walk ve Sport işaretlendi."
    board.ok("train", "undo")
    assert not records(board, "habit")["Sport"].get("days")
    assert not any(r.get("done") and not r.get("removed") for r in Items(board.store).all("workout"))
    assert not board.state("train")["undo"]


def test_a_task_waits_until_tomorrow(board):
    add(board, "task", "Paint", due=TODAY)
    ref = named(board.state("today")["items"], "Paint")["id"]
    assert not any(x["name"] == "Paint" for x in board.ok("today", "later", item=ref)["items"])
    board.time(11, 9)
    assert named(board.state("today")["items"], "Paint")["note"] == ""


# ---------------------------------------------------------------- what the older panels learned

@pytest.mark.parametrize("day,to,then", [(10, "tomorrow", 11), (10, "weekend", 16), (12, "weekend", 16), (15, "weekend", 16),
                                         (16, "weekend", 17)])   # 10 March 2030 is a Sunday
def test_what_waits_is_put_off(board, day, to, then):
    add(board, "task", "Choose a colour", waiting=True)
    board.time(day, 9)
    [task] = board.state("wait")["tasks"]
    assert board.ok("wait", "later", task=task["id"], to=to)["tasks"] == []
    board.time(then - 1, 23)
    assert board.state("wait")["tasks"] == [] or then - 1 == day
    board.time(then, 0)
    assert [t["name"] for t in board.state("wait")["tasks"]] == ["Choose a colour"]


def test_putting_off_is_taken_back_and_refused(board):
    add(board, "task", "Choose a colour", waiting=True)
    [task] = board.state("wait")["tasks"]
    assert refused(board, "wait", "later", task=task["id"], to="never") and refused(board, "wait", "later", task="x", to="weekend")
    board.ok("wait", "later", task=task["id"], to="weekend")
    assert board.ok("wait", "undo")["tasks"]


def test_a_birthday_waits_three_days_before(board):
    for name, born in (("Ada", "1996-03-13"), ("Bora", "1990-03-14")):
        board.n.add(board.ids["people"], Name=name, Birthday=born)
    assert board.state("wait")["tasks"] == []   # nobody has looked at the list of people yet
    board.state("people")
    state = board.state("wait")
    [wish] = state["tasks"]
    assert (wish["name"], wish["days"]) == ("Ada: doğum günü", 3) and state["edit"] == []
    assert board.ok("wait", "done", task=wish["id"])["tasks"] == []
    assert board.ok("wait", "undo")["tasks"] == [wish]
    board.time(14, 9)
    assert [t["name"] for t in board.state("wait")["tasks"]] == ["Bora: doğum günü"]


def test_a_job_nobody_touches_comes_first(board):
    add(board, "task", "Old", status="doing", due=on(90))
    add(board, "task", "New", status="doing", due=on(1))
    assert [(t["name"], t["still"]) for t in board.state("doing")["tasks"]] == [("New", 0), ("Old", 0)]
    board.time(17, 9)
    board.ok("doing", "edit", item=named(board.state("doing")["tasks"], "New")["id"], next="A step")
    assert [(t["name"], t["still"]) for t in board.state("doing")["tasks"]] == [("Old", 7), ("New", 0)]


def test_an_excused_day_does_not_break_the_run(board):
    add(board, "habit", "Walk")
    ref = board.state("habit")["habits"][0]["id"]
    for day in (4, 5, 7, 9):
        board.time(day, 9)
        board.ok("habit", "tick", habit=ref, done=True)
    board.time(10, 9)
    assert board.state("habit")["habits"][0]["streak"] == 1
    board.ok("habit", "excuse", habit=ref, ago=2)
    [h] = board.ok("habit", "excuse", habit=ref, ago=4)["habits"]
    assert (h["streak"], h["best"], h["total"], h["excuses"]) == (4, 4, 4, 0)   # they count for nothing themselves
    assert h["excused"] == [False, False, True, False, True, False, False]
    assert refused(board, "habit", "excuse", 409, habit=ref, ago=0)   # two a month
    [h] = board.ok("habit", "excuse", habit=ref, ago=2)["habits"]   # the same press takes it away
    assert (h["streak"], h["excuses"]) == (1, 1)
    [h] = board.ok("habit", "excuse", habit=ref, ago=1)["habits"]   # a day that was ticked becomes an excused one
    assert (h["total"], h["excuses"]) == (3, 0)
    board.time(31, 9)
    board.at = dt.datetime(2030, 4, 1, 9, tzinfo=board.at.tzinfo)
    assert board.state("habit")["habits"][0]["excuses"] == 2   # a new month


def test_agents_cannot_excuse_a_day(board):
    with pytest.raises(items.StoreError):
        add(board, "habit", "Walk", excused=TODAY)


def test_a_payment_that_comes_every_month(board):
    add(board, "money", "Ev gideri (Mart)", flow="payment", amount=900, date="2030-03-31", category="Ev", note="only this one")
    [pay] = board.state("pay")["pays"]
    assert pay["repeat"] is False
    assert board.ok("pay", "repeat", pay=pay["id"], on=True)["pays"][0]["repeat"]
    status, answer_ = board.press("pay", "paid", pay=pay["id"])
    assert status == 200 and answer_["note"] == "Ev gideri (Mart) ödendi, 30 Nisan için yenisi açıldı."
    [new] = answer_["state"]["pays"]
    assert (new["name"], new["date"], new["amount"], new["repeat"]) == ("Ev gideri (Nisan)", "2030-04-30", 900, True)
    assert "note" not in records(board, "money")["Ev gideri (Nisan)"]
    [back] = board.ok("pay", "undo")["pays"]
    assert back["name"] == "Ev gideri (Mart)"


def test_next_months_payment_that_is_there_already_is_not_made_twice(board):
    add(board, "money", "Rent (March)", flow="payment", amount=900, date=on(1), repeat=True)
    add(board, "money", "Rent (April)", flow="payment", amount=950, date=on(31))
    first = named(board.state("pay")["pays"], "Rent (March)")
    [april] = board.ok("pay", "paid", pay=first["id"])["pays"]
    assert (april["amount"], april["repeat"]) == (950, True)


def test_a_payment_paid_once_opens_nothing(board):
    add(board, "money", "Dentist", flow="payment", amount=50, date=TODAY)
    [pay] = board.state("pay")["pays"]
    assert board.ok("pay", "paid", pay=pay["id"])["pays"] == []


def test_the_last_things_money_went_to_are_put_right(board):
    add(board, "budget", "Food", limit=500)
    add(board, "budget", "Fun", limit=100)
    for i in range(7):
        add(board, "money", f"Meal {i}", flow="expense", amount=10 + i, category="Food", date=on(-i))
    add(board, "money", "Salary", flow="income", amount=1000, date=TODAY)
    state = board.ok("budget", "spend", amount=30, category="Food")
    last = state["recent"]
    assert len(last) == 5 and {x["name"] for x in last[:2]} == {"Food", "Meal 0"} and "Salary" not in str(last)
    no_ids(board, state, "money")
    food = named(last, "Food")
    state = board.ok("budget", "fix", item=food["id"], amount=12.5, category="Fun")
    assert (named(state["recent"], "Fun")["amount"], named(state["rows"], "Fun")["spent"]) == (12.5, 12.5)
    assert named(board.ok("budget", "undo")["recent"], "Food")["amount"] == 30
    assert "Meal 0" not in [x["name"] for x in board.ok("budget", "drop", item=named(last, "Meal 0")["id"])["recent"]]
    assert refused(board, "budget", "fix", item=handle_of(records(board, "money")["Meal 6"]["id"]), amount=1)   # no longer shown
    assert refused(board, "budget", "fix", item=food["id"], amount=0)


def test_a_day_of_the_calendar(board):
    state = board.ok("month", "add", name="Dentist", date=on(4))
    assert {"date": on(4), "name": "Dentist", "kind": "task"} in state["events"]
    assert records(board, "task")["Dentist"]["due"] == on(4)
    assert board.ok("month", "off", date=on(5), on=True)["off"] == [on(5)]
    assert board.ok("month", "off", date=on(5), on=False)["off"] == []
    assert board.ok("month", "undo")["off"] == [on(5)]
    assert refused(board, "month", "add", name="x", date="soon") and refused(board, "month", "add", name="", date=on(1))


def test_the_steps_of_a_date(board):
    add(board, "task", "Concert", due=on(20))
    ref = board.state("dates")["dates"][0]["id"]
    for text in ("Ticket", "Way there"):
        board.ok("dates", "plan", item=ref, text=text)
    [date] = board.ok("dates", "step", item=ref, step=0)["dates"]
    assert date["steps"] == [{"text": "Ticket", "done": True}, {"text": "Way there", "done": False}]
    assert records(board, "task")["Concert"]["steps"] == "[x] Ticket\n[ ] Way there"
    assert [s["text"] for s in board.ok("dates", "unplan", item=ref, step=0)["dates"][0]["steps"]] == ["Way there"]
    assert refused(board, "dates", "step", item=ref, step=5) and refused(board, "dates", "plan", item=ref, text="x" * 61)


def test_the_amount_that_is_drunk_most_gets_a_button(board):
    for _ in range(3):
        assert board.state("water")["amounts"] == [200, 330, 500]
        board.ok("water", "add", ml=250, kind="water")
    assert board.state("water")["amounts"] == [250, 330, 500]
    for _ in range(4):
        for ml in (200, 330, 500):
            board.ok("water", "add", ml=ml, kind="water")
    assert board.state("water")["amounts"] == [200, 330, 500]   # the usual ones are used more


def test_what_goes_with_short_nights(board):
    def night(back, minutes, *factors):
        day = dt.date(2030, 3, 9) - dt.timedelta(back)
        bed = dt.datetime(day.year, day.month, day.day, 23, 0, tzinfo=board.at.tzinfo)
        board.n.add(board.ids["nights"], Name=str(day), Date=str(day), Bed=bed.isoformat(),
                    Wake=(bed + dt.timedelta(minutes=minutes)).isoformat(), Factors=list(factors))
    for i in range(13):
        night(i, *((400, "Screen") if i % 3 == 0 else (470,)))
    assert board.state("sleep")["why"] == []   # too few nights to say so
    night(13, 460, "Walk")
    board.tick += 30
    assert board.state("sleep")["why"] == [{"name": "Screen", "minutes": -69}]


def test_hours_of_play_in_a_week(board):
    game = board.n.add(board.ids["games"], Name="Fener", Status="Playing")
    for date, hours in ((on(0), 2), (on(-6), 3), (on(-7), 9)):
        board.n.add(board.ids["sessions"], Name="x", Game=[game["id"]], Date=date, Hours=hours)
    state = board.state("game")
    assert (state["today"], state["week"], state["limit"]) == (2, 5, None)
    assert board.ok("game", "limit", hours=8)["limit"] == 8
    assert board.ok("game", "undo")["limit"] is None and board.ok("game", "limit", hours=0)["limit"] is None


def test_when_a_book_ends_and_what_is_kept_of_it(board):
    page = board.n.add(board.ids["books"], Name="Glass", Status="Reading", Page=10, Pages=100)
    [book] = board.state("book")["books"]
    assert book["end"] is None
    board.time(13, 9)
    [book] = board.ok("book", "page", book=book["id"], page=40)["books"]
    assert book["end"] == "2030-03-19"   # ten pages a day, sixty to go
    status, answer_ = board.press("book", "quote", book=book["id"], text="  It was   made of light. ")
    assert status == 200 and answer_["state"]["undo"]
    [quote] = board.n.blocks[page["id"]]
    assert quote["quote"]["rich_text"][0]["text"]["content"] == "It was made of light."
    board.ok("book", "undo")
    assert quote["in_trash"] is True
    assert refused(board, "book", "quote", book=book["id"], text="ab")


def test_shopping_again_and_the_receipt(board):
    for name in ("Milk", "Tea"):
        board.n.add(board.ids["shopping"], Name=name, Category="Market", Taken=True, Day=on(-3), Count=1)
    state = board.state("market")
    assert state["often"] == ["Milk", "Tea"]
    state = board.ok("market", "add", name="tea")
    assert [i["name"] for i in state["items"]] == ["Tea"] and state["often"] == ["Milk"]
    assert len(board.rows("shopping")) == 2   # the old row came back, no second one was made
    state = board.ok("market", "receipt", amount=340.5)
    bill = records(board, "money")["Market"]
    assert (bill["amount"], bill["category"], bill["flow"], bill["date"]) == (340.5, "Market", "expense", TODAY)
    board.ok("market", "undo")
    assert records(board, "money")["Market"]["removed"]


def test_a_plan_is_read_in_the_panel(board):
    board.store.write("personal/plans/garden.md", "# Garden\n- Area: Home\n\n## Soil\nDig **deep**.\n- [x] a spade\n### Then\nSee [this](https://x.example).\n\n## Seeds\n",
                      None, "test")
    [plan] = board.state("plans")["plans"]
    assert plan["stops"] == ["Soil", "Seeds"] and plan["texts"] == ["Dig deep.\n• a spade\nThen\nSee this.", ""]


def test_results_of_a_laboratory_side_by_side(board):
    add(board, "health", "Ferritin", type="Ferritin", value=20, unit="ng/mL", date=on(-60))
    [x] = board.ok("health", "lab", name="ferritin", value=35)["others"]
    assert x == {"name": "Ferritin", "value": 35, "unit": "ng/mL", "date": TODAY, "before": {"value": 20, "date": on(-60)}}
    assert board.ok("health", "lab", name="Ferritin", value=36)["others"][0]["value"] == 36   # the same day: put right
    assert len([r for r in Items(board.store).all("health")]) == 2
    assert refused(board, "health", "lab", name="Kilo", value=70) and refused(board, "health", "lab", name="x", value="many")


def test_the_memory_answers_a_question(board):
    board.store.write("projects/garden/project.md", "# Garden\n\n## Soil\nThe **clay** needs sand.\n", None, "test")
    board.store.write("personal/plans/x.md", "# Private clay\n", None, "test")
    assert "hits" not in board.state("memory")
    state = board.ok("memory", "search", query="Clay sand")
    assert state["query"] == "Clay sand"
    assert state["hits"] == [{"name": "Garden", "project": "garden", "text": "The clay needs sand."}]
    assert "hits" not in board.state("memory")   # the next look is a plain one
    assert board.ok("memory", "search", query="nowhere")["hits"] == [] and refused(board, "memory", "search", query="x")


# ---------------------------------------------------------------- the timer, the morning, the journal

def test_the_timer_ticks_the_habit(board):
    for name in ("Meditasyon", "Guitar"):
        add(board, "habit", name)
    state = board.state("timer")
    assert [(h["name"], h["breath"]) for h in state["habits"]] == [("Meditasyon", True), ("Guitar", False)] and not state["running"]
    ref = state["habits"][0]["id"]
    state = board.ok("timer", "start", habit=ref, minutes=10)
    assert state["running"] == {"id": ref, "name": "Meditasyon", "minutes": 10, "left": 600}
    assert refused(board, "timer", "start", 409, habit=ref, minutes=5)
    board.at += dt.timedelta(seconds=90)
    assert board.state("timer")["running"]["left"] == 510
    board.at += dt.timedelta(minutes=9)
    assert board.state("timer")["running"]["left"] == 0
    state = board.ok("timer", "finish")
    assert (state["running"], state["today"], state["habits"][0]["done"]) == (None, 10, True)
    assert records(board, "habit")["Meditasyon"]["days"] == TODAY
    assert refused(board, "timer", "finish", 409) and refused(board, "timer", "start", habit=ref, minutes=7)
    board.ok("timer", "start", habit=ref, minutes=25)
    assert board.ok("timer", "stop")["today"] == 10
    board.ok("timer", "start", habit=ref, minutes=25)
    board.at += dt.timedelta(hours=13)
    assert board.state("timer")["running"] is None   # forgotten


def test_the_names_of_the_timer_can_be_chosen(board):
    add(board, "habit", "Guitar")
    board.config["timer"] = {"names": ["Guitar", "Lesson"]}
    board.save()
    ref = board.state("timer")["habits"][1]["id"]
    board.ok("timer", "start", habit=ref, minutes=5)
    board.at += dt.timedelta(minutes=5)
    status, answer_ = board.press("timer", "finish")
    assert status == 200 and answer_["note"] == "5 dakika yazıldı."   # no habit of that name


def test_the_morning_is_a_health_record(board):
    state = board.state("morning")
    assert state["level"] is None and not any(s["on"] for s in state["signs"]) and len(state["week"]) == 7
    assert {s["name"] for s in state["signs"] if s["stop"]} == {"Çarpıntı", "Bayılma", "Bilinç bulanıklığı", "Göğüs ağrısı", "Durmayan kusma"}
    state = board.ok("morning", "level", value=1)
    assert (state["level"], state["week"][-1]["level"]) == (1, 1)
    board.ok("morning", "sign", value="Baş dönmesi")
    state = board.ok("morning", "sign", value="Çarpıntı")
    assert [s["name"] for s in state["signs"] if s["on"]] == ["Baş dönmesi", "Çarpıntı"]
    [r] = Items(board.store).all("health")
    assert (r["type"], r["value"], r["note"], r["date"]) == ("Sabah", 4, "Baş dönmesi, Çarpıntı", TODAY)
    assert board.state("health")["others"] == []   # it is no measure
    assert board.ok("morning", "level", value=1)["level"] is None   # the same press again
    state = board.ok("morning", "sign", value="Çarpıntı")
    assert [s["name"] for s in state["signs"] if s["on"]] == ["Baş dönmesi"]
    assert refused(board, "morning", "sign", value="Tired") and refused(board, "morning", "level", value=5)


def test_a_sentence_a_day(board):
    for date, text, kind in (("2029-03-10", "Last year.", "Günlük"), (on(-1), "Yesterday.", "Günlük"), (on(-1), "A dream.", "Rüya"),
                             (on(-30), "Long ago.", "Günlük"), (on(2), "Not yet.", "Günlük")):
        board.n.add(board.ids["journal"], Name=text, Date=date, Kind=kind)
    state = board.state("diary")
    assert state["today"] == "" and [x["text"] for x in state["old"]] == ["Yesterday.", "Last year."]
    assert state["old"][1]["label"] == "Geçen yıl bugün"
    assert board.ok("diary", "write", text=" It   snowed. ")["today"] == "It snowed."
    assert board.ok("diary", "write", text="It snowed a lot.")["today"] == "It snowed a lot."
    [row] = [r for r in board.rows("journal") if board.n.cell(r, "Date") == TODAY]
    assert board.n.cell(row, "Kind") == "Günlük"
    assert board.ok("diary", "undo")["today"] == "It snowed." and board.ok("diary", "undo")["today"] == ""
    assert refused(board, "diary", "write", text="") and refused(board, "diary", "write", text="x" * 201)


# ---------------------------------------------------------------- the week, the debts

def test_the_week_beside_the_one_before(board):
    for back, ml in ((0, 700), (6, 700), (7, 2100)):
        day = board.n.add(board.ids["days"], Name="d", Date=on(-back))
        board.n.add(board.ids["drinks"], Name="x", Amount=ml, Day=[day["id"]], Kind="Water")
    add(board, "habit", "Walk")
    ref = board.state("habit")["habits"][0]["id"]
    board.ok("habit", "tick", habit=ref, done=True)
    add(board, "money", "Meal", flow="expense", amount=1234.4, date=on(-1))
    add(board, "money", "Meal before", flow="expense", amount=80, date=on(-8))
    answer(board)
    state = board.state("week")
    assert (state["from"], state["to"]) == (on(-6), TODAY)
    assert [(r["name"], r["text"], r["old"]) for r in state["rows"]] == [
        ("Su", "200 ml", "300 ml"), ("Alışkanlık", "1 / 7", "0 / 7"), ("Harcama", "1.234 TL", "80 TL"),
        ("Sınav", "1 soru", "0 soru")]


def test_debts_and_what_is_behind(board):
    add(board, "account", "Card", type="Card", balance=-3000, checked=on(-1), limit=5000)
    add(board, "account", "Loan", balance=-900, checked=on(-1))
    add(board, "account", "Savings", balance=400, checked=on(-1))
    add(board, "money", "Card, least", flow="payment", amount=500, to="Card", date=on(4))
    add(board, "money", "Loan part", flow="payment", amount=100, date=on(9))
    board.config["debt"] = {"first": {"Loan": 1800}, "pays": {"Loan": "loan part"}}
    board.save()
    state = board.state("debt")
    no_ids(board, state, "account", "money")
    assert (state["total"], state["gone"]) == (3900, 0)
    assert [(d["name"], d["left"], d["first"], d["next"], d["days"]) for d in state["debts"]] == [
        ("Loan", 900, 1800, 100, 9), ("Card", 3000, 3000, 500, 4)]
    board.at += dt.timedelta(30)
    with Items(board.store).change("account", "test") as rows:
        for r in rows:
            if r["title"] == "Card":
                r["balance"], r["checked"] = -1000, on(29)
            if r["title"] == "Loan":
                r["balance"], r["checked"] = 0, on(29)
    state = board.state("debt")
    assert (state["total"], state["gone"]) == (1000, 2900)
    assert [(d["name"], d["left"], d["first"]) for d in state["debts"]] == [("Card", 1000, 3000), ("Loan", 0, 1800)]


# ---------------------------------------------------------------- what is asked of somebody else

SKY = {"current": {"time": "2030-03-10T12:00", "temperature_2m": 11.6, "weather_code": 2},
       "hourly": {"time": [f"2030-03-10T{h:02d}:00" for h in range(24)], "temperature_2m": [5 + (h if h < 15 else 29 - h) for h in range(24)],
                  "precipitation_probability": [0] * 14 + [90, 0] + [0] * 8, "wind_speed_10m": [4] * 24},
       "daily": {"temperature_2m_max": [19.2], "temperature_2m_min": [4.6], "sunrise": ["2030-03-10T07:20"], "sunset": ["2030-03-10T19:05"]}}


def test_the_weather_and_the_hour_to_walk(board):
    board.outside["open-meteo"] = SKY
    board.state("weather")
    assert board.state("weather") == {"now": 12, "code": 2, "high": 19, "low": 5, "walk": "12:00"}
    assert len(board.asked) == 1 and "latitude=1.5" in board.asked[0]   # kept for half an hour
    board.tick += 1900
    board.time(10, 13)
    board.outside["open-meteo"] = {**SKY, "current": {**SKY["current"], "time": "2030-03-10T14:00"}}
    board.state("weather")
    assert board.state("weather")["walk"] == "17:00"   # not in the rain at two, and before the sun goes


def test_no_weather_is_no_error(board):
    board.api.errand = Panels.errand.__get__(board.api)
    board.api._outside = lambda address: (_ for _ in ()).throw(OSError("away"))
    assert board.state("weather") == {}
    board.api._errands["weather"].join(5)
    assert board.state("weather") == {}


def test_the_next_episode_is_asked_for_only_when_the_owner_wants_it(board):
    board.n.add(board.ids["shows"], Name="Kuzey", Status="İzliyorum", Kind="Dizi", Seasons="8", Season=1, Episode=2)
    board.n.add(board.ids["shows"], Name="Vapur", Status="İzliyorum", Kind="Film")
    assert all(s["next"] is None for s in board.state("watch")["shows"]) and board.asked == []
    board.config["watch"]["air"] = True
    board.save()
    board.outside["singlesearch"] = {"name": "Kuzey", "_embedded": {"nextepisode": {"airdate": on(5), "season": 1, "number": 6}}}
    board.state("watch")
    board.tick += 30
    kuzey, vapur = sorted(board.state("watch")["shows"], key=lambda s: s["name"])
    assert kuzey["next"] == {"date": on(5), "season": 1, "episode": 6} and vapur["next"] is None
    assert len(board.asked) == 1   # once a day, and never for a film
    assert {"date": on(5), "name": "Kuzey S1 B6", "kind": "show"} in board.state("month")["events"]


def test_another_series_of_a_like_name_says_nothing(board):
    board.n.add(board.ids["shows"], Name="Kuzey", Status="İzliyorum", Kind="Dizi")
    board.config["watch"]["air"] = True
    board.save()
    board.outside["singlesearch"] = {"name": "Kuzey Güney", "_embedded": {"nextepisode": {"airdate": on(5), "season": 1, "number": 6}}}
    board.state("watch")
    board.tick += 30
    assert board.state("watch")["shows"][0]["next"] is None


# ---------------------------------------------------------------- none of it waits for Notion

def test_the_new_local_panels_do_not_wait_for_notion(board):
    done, board.outside["open-meteo"] = [], SKY
    with board.api._lock:
        thread = threading.Thread(target=lambda: done.extend(board.api.act(n)[0] for n in ("exam", "today", "timer", "morning", "debt", "weather")))
        thread.start()
        thread.join(10)
    assert done == [200] * 6


def test_the_month_after():
    after = panels_more.month_after
    assert after(dt.date(2030, 1, 31)) == dt.date(2030, 2, 28) and after(dt.date(2030, 12, 15)) == dt.date(2031, 1, 15)
    title = panels_more.next_title
    assert title("Kira (Ocak)", dt.date(2030, 1, 5), dt.date(2030, 2, 5)) == "Kira (Şubat)"
    assert title("Maya'nın dersi", dt.date(2030, 5, 5), dt.date(2030, 6, 5)) == "Maya'nın dersi"
    assert set(panels.HOME) < set(panels.PANELS)
