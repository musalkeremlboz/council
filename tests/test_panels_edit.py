"""Editing in the panels (council/panels_edit.py), and how soon a change made in the user's list is in a panel."""
import datetime as dt
import json
import threading
import time

import pytest

from council import notion, panels
from council.items import Items
from council.store import Store
from test_panels import Board
from test_panels_home import TODAY, add, no_ids, on, person, records, refused, thing


@pytest.fixture
def board(tmp_path):
    return Board(tmp_path / "data", Store(tmp_path / "data"))


@pytest.fixture
def both(board):
    """The panels and the rounds of the mirror over one Notion, as the service runs them."""
    board.files.save_config({"page": board.n.root, "lists": ["tasks", "money", "habits"], "lang": "tr", "on": True})
    board.worker = notion.Worker(board.store, client=board.n.client)
    board.worker.step()
    board.source = lambda name: board.files.state()["lists"][name]["source"]
    return board


def typed(board, name, title):
    """A row the user makes in their own list."""
    schema = board.n.sources[board.source(name)]["properties"]
    return board.n.add(board.source(name), **{next(n for n, p in schema.items() if p["type"] == "title"): title})


def names(board, panel="habit", key="habits"):
    return [x["name"] for x in board.state(panel)[key]]


def item(board, panel, name):
    return next(x for x in board.state(panel)["edit"] if x["name"] == name)


# ---------------------------------------------------------------- the list and the panel

def test_what_was_thrown_out_of_the_list_can_be_added_in_the_panel_at_once(both):
    """Added in the list, taken out there, added in the panel before the next round: it is not "already there"."""
    row = typed(both, "habits", "Guitar")
    both.worker.step()
    assert names(both) == ["Guitar"]
    row["in_trash"] = True
    both.ok("habit", "add", name="Guitar")
    assert names(both) == ["Guitar"]
    for _ in range(2):
        both.worker.step()
    assert names(both) == ["Guitar"] and len([p for p in both.n.live(both.source("habits"))]) == 1


def test_a_name_still_in_the_list_is_there_already(both):
    typed(both, "habits", "Guitar")
    both.worker.step()
    refused(both, "habit", "add", 409, name="guitar")
    both.n.faults.append(lambda m, p, b: (503, {}, {"code": "service_unavailable"}) if m == "GET" else None)
    refused(both, "habit", "add", 409, name="Guitar")   # Notion does not say: nothing is made twice
    assert names(both) == ["Guitar"]


def test_a_task_thrown_out_of_the_list_can_be_added_at_once(both):
    row = typed(both, "tasks", "Paint")
    both.worker.step()
    row["in_trash"] = True
    both.ok("wait", "add", name="Paint")
    assert names(both, "wait", "tasks") == ["Paint"]


def test_a_look_brings_the_list_to_the_panel_between_rounds(both):
    both.api.ask = both.worker.ask
    both.worker._read.clear()
    typed(both, "habits", "Guitar")
    status, answer = both.api.act("habit")
    assert status == 200 and answer["soon"] is True and answer["state"]["habits"] == []
    assert both.worker.asked
    at = len(both.n.log)
    both.worker.look()
    assert not both.worker.asked
    assert all("/pages" in p or both.source("habits") in p for _, p, *_ in both.n.log[at:])   # the other lists are left alone
    status, answer = both.api.act("habit")
    assert [h["name"] for h in answer["state"]["habits"]] == ["Guitar"] and "soon" not in answer


def test_a_press_is_in_the_list_with_the_next_look(both):
    both.api.ask = both.worker.ask
    both.ok("habit", "add", name="Guitar")
    assert both.worker.asked
    both.worker.look()
    assert len(both.n.live(both.source("habits"))) == 1


def test_a_look_is_not_asked_for_while_notion_does_not_answer(both):
    both.n.faults.append(lambda m, p, b: (503, {}, {"code": "service_unavailable"}))
    both.worker._read.clear()
    assert both.worker.ask(("habit",))
    both.worker.look()   # fails without a word
    both.worker.step()
    both.worker._read.clear()
    assert not both.worker.ask(("habit",)) and not both.worker.asked


def test_a_list_that_is_left_out_is_never_looked_at(both):
    both.files.save_config({**both.files.config(), "lists": ["tasks"]})
    both.worker._read.clear()
    assert not both.worker.ask(("habit",)) and both.worker.ask(("task",))


def test_a_row_taken_out_while_the_list_is_read_stays_out(both):
    """The round has read the list with the row still in it when the press comes: the press waits for the round."""
    both.ok("habit", "add", name="Guitar")
    both.worker.step()
    ref, press = item(both, "habit", "Guitar")["id"], []

    def meanwhile(method, path, body):
        if path.endswith("/query") or "/query?" in path:
            if not press:
                press.append(threading.Thread(target=lambda: both.ok("habit", "remove", item=ref)))
                press[0].start()
                time.sleep(0.2)

    both.n.faults.append(meanwhile)
    both.worker.ask(("habit",), True)
    both.worker.look()
    press[0].join(10)
    both.n.faults.clear()
    assert names(both) == [] and both.n.live(both.source("habits")) == []
    both.worker.step()
    assert names(both) == []


def test_the_service_reads_the_list_of_a_panel_that_is_opened(tmp_path, monkeypatch):
    from starlette.testclient import TestClient
    from council.server import build

    monkeypatch.setenv("COUNCIL_TOKEN", "t0k")
    app, _ = build(str(tmp_path / "data"))
    b = Board(tmp_path / "data", Store(tmp_path / "data"))
    b.files.save_config({"page": b.n.root, "lists": ["habits"], "lang": "tr", "on": True})
    b.source = lambda name: b.files.state()["lists"][name]["source"]
    monkeypatch.setattr(panels, "Client", b.n.client)
    monkeypatch.setattr(notion.Worker, "__init__", lambda self, store, stop=None, client=None, _i=notion.Worker.__init__: _i(self, store, stop, b.n.client))
    monkeypatch.setattr(notion, "FRESH", 0.2)

    def asked(until):
        for _ in range(60):
            got = c.get("/api/panel/habit", headers={"Authorization": f"Panel {b.key}"}).json()
            if until(got):
                return got
            time.sleep(0.1)
        raise AssertionError(got)

    with TestClient(app, base_url="http://127.0.0.1:8765") as c:
        for _ in range(60):   # the first round makes the list
            if "habits" in b.files.state().get("lists", {}):
                break
            time.sleep(0.1)
        typed(b, "habits", "Guitar")
        began = time.monotonic()
        asked(lambda got: [h["name"] for h in got["state"]["habits"]] == ["Guitar"])
        assert time.monotonic() - began < 5   # and not with the next round, a minute later


# ---------------------------------------------------------------- COUNCIL's own records

def test_a_habit_is_renamed_taken_out_and_brought_back_with_its_days(both):
    both.ok("habit", "add", name="Gitar")
    both.ok("habit", "tick", habit=both.state("habit")["habits"][0]["id"], done=True)
    both.worker.step()
    both.ok("habit", "edit", item=item(both, "habit", "Gitar")["id"], name="Klasik  gitar")
    both.worker.step()
    [page] = both.n.live(both.source("habits"))
    assert "Klasik gitar" in json.dumps(page, ensure_ascii=False)
    state = both.ok("habit", "remove", item=item(both, "habit", "Klasik gitar")["id"])
    assert state["habits"] == [] and state["edit"] == [] and state["undo"] and page["in_trash"]
    both.worker.step()
    state = both.ok("habit", "undo")
    assert not page["in_trash"] and [(h["name"], h["total"]) for h in state["habits"]] == [("Klasik gitar", 1)]
    for _ in range(2):
        both.worker.step()
    assert names(both) == ["Klasik gitar"] and len(both.n.live(both.source("habits"))) == 1


def test_undo_goes_back_step_by_step(board):
    board.ok("habit", "add", name="Walk")
    board.ok("habit", "edit", item=item(board, "habit", "Walk")["id"], name="Run")
    assert names(board) == ["Run"]
    board.ok("habit", "undo")
    assert names(board) == ["Walk"]
    state = board.ok("habit", "undo")
    assert state["habits"] == [] and not state["undo"]


def test_a_habit_does_not_take_the_name_of_another(board):
    add(board, "habit", "Walk")
    add(board, "habit", "Run")
    ref = item(board, "habit", "Run")["id"]
    refused(board, "habit", "edit", 409, item=ref, name="walk")
    board.ok("habit", "edit", item=ref, name="RUN")   # its own, written otherwise
    refused(board, "habit", "edit", item=ref, name="x" * 41)
    assert names(board) == ["Walk", "RUN"]


def test_a_task_is_given_a_next_step_and_a_day(board):
    long = "Paint " + "x" * 120
    add(board, "task", long, waiting=True, next="Buy", due=on(3))
    state = board.state("wait")
    [row] = state["edit"]
    assert (row["name"], row["next"], row["date"]) == (long, "Buy", on(3)) and len(state["tasks"][0]["name"]) == 80
    no_ids(board, state, "task")
    board.ok("wait", "edit", item=row["id"], next="Sand the wall first", date=on(5))
    assert (records(board, "task")[long]["next"], records(board, "task")[long]["due"]) == ("Sand the wall first", on(5))
    board.ok("wait", "edit", item=row["id"], next="", date="")
    assert not {"next", "due"} & set(records(board, "task")[long])
    board.ok("wait", "undo")
    assert records(board, "task")[long]["due"] == on(5)


def test_a_task_that_is_taken_out_is_called_off_and_comes_back_as_it_was(both):
    add(both, "task", "Paint", status="doing")
    both.worker.step()
    both.ok("doing", "remove", item=item(both, "doing", "Paint")["id"])
    assert (records(both, "task")["Paint"]["status"], records(both, "task")["Paint"]["removed"]) == ("cancelled", TODAY)
    both.worker.step()
    both.ok("doing", "undo")
    both.worker.step()
    back = records(both, "task")["Paint"]
    assert back["status"] == "doing" and "removed" not in back and len(both.n.live(both.source("tasks"))) == 1


def test_dates_are_added_moved_and_never_left_without_a_day(board):
    refused(board, "dates", "add", name="Concert")
    state = board.ok("dates", "add", name="Concert", date=on(9), note="Bring the tickets")
    assert [(d["name"], d["days"], d["note"]) for d in state["dates"]] == [("Concert", 9, "Bring the tickets")]
    ref = state["edit"][0]["id"]
    assert board.ok("dates", "edit", item=ref, date=on(20))["dates"][0]["days"] == 20
    refused(board, "dates", "edit", item=ref, date="")
    assert board.ok("dates", "remove", item=ref)["dates"] == []
    assert len(board.ok("dates", "undo")["dates"]) == 1


def test_a_payment_is_added_and_its_amount_changed(board):
    refused(board, "pay", "add", name="Internet", date=on(4))
    state = board.ok("pay", "add", name="Internet", amount=450, date=on(4))
    assert [(p["name"], p["amount"], p["days"]) for p in state["pays"]] == [("Internet", 450, 4)]
    assert records(board, "money")["Internet"].get("paid") is None
    assert board.ok("pay", "edit", item=state["edit"][0]["id"], amount=475.5)["pays"][0]["amount"] == 475.5
    assert board.ok("pay", "remove", item=state["edit"][0]["id"])["pays"] == []


@pytest.mark.parametrize("args", [
    {"date": "2030-02-31"}, {"date": "tomorrow"}, {"date": 20300311}, {"date": "20300311"}, {"next": "x" * 301},
    {"next": 5}, {"next": "gh" + "p_" + "a1B2" * 7}, {"name": ""}, {"name": "x" * 201}, {"name": "gh" + "p_" + "a1B2" * 7}])
def test_edits_that_are_refused(board, args):
    add(board, "task", "Paint", waiting=True)
    before = records(board, "task")
    refused(board, "wait", "edit", item=item(board, "wait", "Paint")["id"], **args)
    assert records(board, "task") == before


def test_only_a_row_the_panel_shows_can_be_changed(board):
    add(board, "task", "Mine", waiting=True)
    add(board, "task", "Under way", status="doing")
    other = item(board, "doing", "Under way")["id"]
    for action in ("edit", "remove"):
        refused(board, "wait", action, item=other, name="Taken")
        refused(board, "wait", action, name="Taken")
    assert set(records(board, "task")) == {"Mine", "Under way"}


def test_nothing_changed_writes_nothing(board):
    add(board, "task", "Paint", waiting=True)
    state = board.ok("wait", "edit", item=item(board, "wait", "Paint")["id"], name="Paint")
    assert not state["undo"]


# ---------------------------------------------------------------- rows of the user's Notion lists

def test_a_birthday_is_written_for_somebody_and_a_new_one_added(board):
    row = person(board, "Ada", "1990-03-20")
    bare = board.n.add(board.ids["people"], Name="Bora")
    state = board.state("people")
    assert [p["name"] for p in state["people"]] == ["Ada"]
    assert [(p["name"], p["date"]) for p in state["edit"]] == [("Ada", "1990-03-20"), ("Bora", "")]
    no_ids(board, state)
    state = board.ok("people", "edit", item=state["edit"][1]["id"], date="1904-03-12")
    assert [(p["name"], p["days"], p["age"]) for p in state["people"]] == [("Bora", 2, None), ("Ada", 10, 40)]
    state = board.ok("people", "add", name="Cem", date="2001-04-01")
    assert [p["name"] for p in state["people"]] == ["Bora", "Ada", "Cem"]
    board.ok("people", "undo")
    board.ok("people", "undo")
    assert board.n.cell(bare, "Birthday") is None
    refused(board, "people", "add", name="Deniz")
    state = board.ok("people", "remove", item=next(p["id"] for p in state["edit"] if p["name"] == "Ada"))
    assert row["in_trash"] and state["people"] == []
    board.ok("people", "undo")
    assert not row["in_trash"]


def test_a_shopping_item_is_renamed_counted_and_taken_out(board):
    row = thing(board, "Milk")
    ref = item(board, "market", "Milk")["id"]
    state = board.ok("market", "edit", item=ref, name="Oat milk", count=3)
    assert [(i["name"], i["count"]) for i in state["items"]] == [("Oat milk", 3)]
    refused(board, "market", "edit", item=ref, count=0)
    assert board.ok("market", "remove", item=ref)["items"] == [] and row["in_trash"]
    board.ok("market", "undo")
    state = board.ok("market", "undo")
    assert [(i["name"], i["count"]) for i in state["items"]] == [("Milk", 1)]
