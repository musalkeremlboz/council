import pytest

from council.items import Items, parse, render
from council.store import Store, StoreError


@pytest.fixture
def items(tmp_path):
    return Items(Store(tmp_path / "d"))


def test_a_record_survives_the_note(items):
    made = items.add("task", "Call **the** `bank` · now", {"note": "one\ntwo\u2028three", "due": "2026-12-30", "waiting": "yes"})
    assert items.all("task") == [made] and made["note"] == "one\ntwo\nthree" and made["waiting"] is True
    items.update("task", made["id"], "", {"waiting": False, "status": "done"})
    assert "waiting" not in items.all("task")[0] and "## Closed" in items.store.read("personal/tasks.md").text


def test_lines_written_by_hand_are_kept(items):
    text = "# Tasks\n\nMy own words.\n\n- **A** · `aaaa1111`\n  - status: todo\n  - colour: red\n- **B** · `aaaa1111`\n"
    records, extra = parse("task", text)
    assert [r["title"] for r in records] == ["A", "B"] and records[0]["id"] != records[1]["id"]
    again = render("task", records, extra, "en")
    assert "My own words." in again and "colour: red" in again
    assert render("task", *parse("task", again), "en") == again


def test_values_are_checked(items):
    for fields in ({"due": "tomorrow"}, {"due": "2026-12-30 evening"}, {"due": "2026-13-01"}, {"status": "later"}, {"colour": "red"},
                   {"note": "password: hunter2hunter2"}):
        with pytest.raises(StoreError):
            items.add("task", "T", fields)
    with pytest.raises(StoreError):
        items.add("health", "Weight", {"value": "many"})
    with pytest.raises(StoreError):
        items.add("task", "  ", {})
    assert not items.store.exists("personal/tasks.md")


def test_money_and_health_by_month(items):
    items.add("money", "Rent", {"amount": "1200.50", "flow": "expense", "date": "2026-11-01", "category": "Home, rent"})
    items.add("money", "Pay", {"amount": 5000, "flow": "income", "date": "2026-12-01"})
    text = items.store.read("personal/money.md").text
    assert text.index("## 2026-12") < text.index("## 2026-11")
    assert items.list("money", "rent")["items"][0]["amount"] == 1200.5
    assert items.list("money")["items"][1]["category"] == "Home / rent"


def test_a_habit_keeps_its_days_and_works_out_the_rest(items):
    from council.items import settle, tick
    habit = {"id": "aaaa1111", "title": "Run"}
    for day in ("2026-12-20", "2026-12-22", "2026-12-23", "2026-12-24"):
        tick(habit, True, day)
    settle(habit, "2026-12-25")  # a Friday; today is still open, so the streak lives
    assert "today" not in habit and habit["streak"] == 3 and habit["week"] == "· # # # · · ·"
    tick(habit, True, "2026-12-25")
    settle(habit, "2026-12-25")
    assert habit["today"] is True and habit["streak"] == 4
    settle(habit, "2026-12-27")
    assert "today" not in habit and habit["streak"] == 0 and habit["week"] == "· # # # # · ·"
    settle(habit, "2026-12-28")
    assert habit["week"] == "· · · · · · ·"


def test_agents_tick_a_habit(items):
    made = items.add("habit", "Koşu", {})
    assert made["streak"] == 0 and "date" not in made
    assert items.update("habit", made["id"], "", {"today": True})["streak"] == 1
    assert items.all("habit")[0]["today"] is True
    assert "days" not in items.update("habit", made["id"], "", {"today": False})
    with pytest.raises(StoreError):
        items.add("habit", "koşu", {})
    with pytest.raises(StoreError):
        items.update("habit", made["id"], "", {"streak": 100})
    text = items.store.read("personal/habits.md").text
    assert render("habit", *parse("habit", text), "en") == text


# ---------- accounts, budgets, totals ----------

def on(monkeypatch, day):
    import datetime as dt
    monkeypatch.setattr("council.items.now_local", lambda: dt.datetime.fromisoformat(f"{day}T09:00:00+03:00"))


def test_a_balance_follows_the_money(items, monkeypatch):
    on(monkeypatch, "2026-12-20")
    bank = items.add("account", "Bank", {"type": "Current", "balance": 1000})
    items.add("account", "Card", {"balance": -400, "limit": 1000, "checked": "2026-12-10"})
    assert bank["checked"] == "2026-12-20" and bank["now"] == 1000 and "free" not in bank
    items.add("money", "Before", {"amount": 50, "flow": "expense", "account": "Bank", "date": "2026-12-20"})
    on(monkeypatch, "2026-12-22")
    items.add("money", "Lunch", {"amount": 99.9, "account": "card"})  # an amount alone is spending
    items.add("money", "Pay", {"amount": 500, "flow": "income", "account": "Bank"})
    due = items.add("money", "Card debt", {"amount": 300, "flow": "payment", "account": "Bank", "to": "Card"})
    now = {r["title"]: r for r in items.list("account")["items"]}
    assert now["Bank"]["now"] == 1500 and now["Card"]["now"] == -499.9 and now["Card"]["free"] == 500.1
    items.update("money", due["id"], "", {"paid": True})
    now = {r["title"]: r for r in items.list("account")["items"]}
    assert now["Bank"]["now"] == 1200 and now["Card"]["now"] == -199.9
    assert items.update("account", bank["id"], "", {"balance": 900})["now"] == 900  # what the bank says goes first
    with pytest.raises(StoreError):
        items.update("account", bank["id"], "", {"now": 5})
    with pytest.raises(StoreError):
        items.add("account", "bank", {})


def test_a_budget_counts_its_own_month(items, monkeypatch):
    from council.items import period
    assert period(15, "2026-12-25") == ("2026-12-15", "2027-01-14") and period(15, "2027-01-14")[0] == "2026-12-15"
    assert period(None, "2026-02-03") == ("2026-02-01", "2026-02-28") and period(31, "2026-03-01")[0] == "2026-02-28"
    on(monkeypatch, "2026-12-25")
    items.add("budget", "Allowance", {"limit": 1000, "start": 15, "covers": "food, travel"})
    items.add("budget", "Food", {"limit": 400, "start": 15})
    for day, category, amount in (("2026-12-14", "Food", 70), ("2026-12-15", "Food", 300), ("2026-12-20", "travel", 150),
                                  ("2026-12-28", "Food", 999), ("2026-12-20", "Rent", 800)):
        items.add("money", category, {"amount": amount, "flow": "expense", "date": day, "category": category})
    rows = {r["title"]: r for r in items.list("budget")["items"]}
    assert rows["Allowance"]["spent"] == 450 and rows["Allowance"]["left"] == 550
    assert rows["Food"]["left"] == 100 and rows["Food"]["bar"] == "########-- 75%"
    items.add("money", "Pay", {"amount": 5000, "flow": "income"})
    items.add("money", "Loan", {"amount": 200, "flow": "payment", "date": "2027-01-10"})
    items.add("account", "Bank", {"balance": 700, "checked": "2026-12-25"})
    items.add("account", "Card", {"balance": -200})
    totals = {r["title"]: r for r in items.list("total")["items"]}
    assert {t: r.get("amount") for t, r in totals.items()} == {
        "Income": 5000, "Spending": 1250, "Left in the budget": 550, "Owned": 700, "Owed": 200, "Net": 500,
        "Waiting to be paid": 200}
    assert totals["Spending"]["note"] == "15.12 - 14.01"
    with pytest.raises(StoreError):
        items.add("total", "Mine", {})


# ---------- training ----------

def test_an_exercise_keeps_its_course(items, monkeypatch):
    on(monkeypatch, "2027-02-05")
    made = items.add("exercise", "Leg press", {"program": "A", "reps": "10-12", "first": 40})
    for day, kilos in (("2027-02-05", 42.5), ("2027-02-10", 42.5), ("2027-02-12", 45), ("2027-02-15", 40)):
        on(monkeypatch, day)
        made = items.update("exercise", made["id"], "", {"first": kilos, "second": 30})
    assert made["best"] == 45 and made["course"] == "42.5 > 45 > 40"
    assert made["log"] == "2027-02-05:42.5 2027-02-12:45 2027-02-15:40"
    text = items.store.read("personal/exercises.md").text
    assert render("exercise", *parse("exercise", text), "en") == text


def test_a_ticked_day_of_the_routine_is_written_down(items, monkeypatch):
    on(monkeypatch, "2027-02-05")
    routine = items.add("workout", "Strength A", {"day": "fri", "minutes": 50})
    assert "date" not in routine
    assert "done" not in items.update("workout", routine["id"], "", {"done": True})
    items.update("workout", routine["id"], "", {"done": True})  # twice on one day is still one
    log, = [r for r in items.all("workout") if r.get("date")]
    assert (log["title"], log["date"], log["done"], log["minutes"]) == ("Strength A", "2027-02-05", True, 50)
    with pytest.raises(StoreError):
        items.add("workout", "Walk", {"day": "someday"})
