"""Quick notes, a line to an agent, and the expense book (council/panels_talk.py, council/ledger.py). All of it is made up."""
import datetime as dt

import pytest

from council.items import Items
from council.ledger import read
from council.panels_talk import AN_HOUR
from council.store import Store
from test_panels import Board

BOOK = "projects/para/defter.md"


@pytest.fixture
def board(tmp_path):
    return Board(tmp_path / "data", Store(tmp_path / "data"))


def live(board, kind):
    return [r for r in Items(board.store).all(kind) if not r.get("removed")]


def money(board):
    return [(r["title"], r["amount"], r["date"], r.get("category")) for r in live(board, "money")]


# ---------------------------------------------------------------- quick notes

def notes(board):
    return [(board.n.cell(r, "Name"), r["markdown"]) for r in board.rows("notes")]


def test_a_note_is_a_page_in_notion_and_the_same_one_is_written_on(board):
    state = board.ok("note", "write", text="  The tap drips\n\n- [ ] Call the plumber\n- [ ] Buy a ring ")
    assert notes(board) == [("The tap drips", "- [ ] Call the plumber\n- [ ] Buy a ring")]
    [row] = board.rows("notes")
    assert row["icon"]["icon"] == {"name": "pencil", "color": "purple"}
    [note] = state["notes"]
    assert note["title"] == "The tap drips" and note["url"].startswith("https://") and note["id"] == state["wrote"]
    assert row["id"] not in str(state)
    again = board.ok("note", "write", note=state["wrote"], text="# The tap is quiet\nDone.")
    assert again["wrote"] == state["wrote"] and notes(board) == [("The tap is quiet", "Done.")]
    board.ok("note", "write", text="Second")
    assert [n["title"] for n in board.state("note")["notes"]] == ["Second", "The tap is quiet"]
    assert "wrote" not in board.state("note")


def test_a_note_that_was_changed_in_notion_is_left_as_it_is(board):
    first = board.ok("note", "write", text="Plan\nOne")
    [row] = board.rows("notes")
    row["markdown"] = "One, and what I added in Notion"
    second = board.ok("note", "write", note=first["wrote"], text="Plan\nTwo")
    assert second["wrote"] != first["wrote"]
    assert notes(board) == [("Plan", "One, and what I added in Notion"), ("Plan", "Two")]


def test_a_note_that_was_thrown_away_comes_back_as_a_new_one(board):
    first = board.ok("note", "write", text="Plan")
    board.rows("notes")[0]["in_trash"] = True
    assert board.ok("note", "write", note=first["wrote"], text="Plan B")["wrote"] != first["wrote"]
    assert notes(board) == [("Plan B", "")]


def test_the_same_press_twice_makes_one_note(board):
    one = board.press("note", "write", rid="the-same-press", text="Plan")
    two = board.press("note", "write", rid="the-same-press", text="Plan")
    assert one[1]["state"]["wrote"] == two[1]["state"]["wrote"] and len(notes(board)) == 1


def test_a_note_whose_answer_was_lost_is_found_again(board):
    lost = iter(["lost"])
    board.n.faults.append(lambda method, path, body: next(lost, None) if (method, path) == ("POST", "/v1/pages") else None)
    state = board.ok("note", "write", text="Plan\nOne")
    assert notes(board) == [("Plan", "One")] and state["wrote"] == state["notes"][0]["id"]


def test_a_window_that_got_no_answer_writes_on_in_the_same_note(board):
    board.ok("note", "write", text="Plan", draft="window-note-1")   # its answer never reached the window
    board.ok("note", "write", text="Plan\nOne", draft="window-note-1")
    board.ok("note", "write", text="Other", draft="window-note-2")
    assert notes(board) == [("Plan", "One"), ("Other", "")]


def test_a_long_first_line_stays_whole_in_the_note(board):
    board.ok("note", "write", text="word " * 60 + "\nEnd")
    [(title, text)] = notes(board)
    assert len(title) == 100 and text.startswith("word word") and text.endswith("End")


@pytest.mark.parametrize("text", ("", "   ", "x" * 20_001, None, "password: hunter2hunter2", "ntn_abcdefghijklmnopqrstuvwxyz0123456789ABCD"))
def test_an_empty_a_long_and_a_secret_note_are_refused(board, text):
    assert board.press("note", "write", text=text)[0] == 400 and notes(board) == []
    assert board.press("note", "add", text="Plan")[0] == 400


# ---------------------------------------------------------------- a line to an agent

def test_a_wish_goes_to_the_named_agent_and_its_answer_is_shown(board):
    state = board.ok("bring", "send", text="put the red book on the shelf")
    [(agent, message)] = board.door.sent
    assert agent == "Nara" and "«put the red book on the shelf»" in message and "projects/raf/tarif.md" in message
    assert state["busy"] and state["talk"][0]["status"] == "working" and "delivery" not in str(state) and "d1" not in str(state["talk"][0])
    board.door.answers["d1"] = {"status": "done", "answer": " It is there. "}
    board.api._looked.clear()
    state = board.state("bring")
    assert not state["busy"] and state["talk"][0]["answer"] == "It is there."
    assert board.ok("bring", "clear")["talk"] == []


def test_a_question_is_asked_about_a_waiting_task(board):
    Items(board.store).add("task", "Choose a colour", {"waiting": True, "next": "Look at two walls", "area": "Home"})
    Items(board.store).add("task", "Not mine", {})
    state = board.state("ask")
    assert [t["name"] for t in state["tasks"]] == ["Choose a colour"]
    state = board.ok("ask", "send", text="how do I do this?", task=state["tasks"][0]["id"])
    message = board.door.sent[0][1]
    assert "Choose a colour" in message and "Look at two walls" in message and state["talk"][0]["about"] == "Choose a colour"
    assert board.press("ask", "send", text="and this?", task="nobody")[0] == 400


def test_an_agent_that_cannot_be_reached_is_told(board):
    board.door.names = []
    assert board.state("bring")["ready"] is False
    status, answer = board.press("bring", "send", text="hello there")
    assert status == 409 and "Nara" in answer["error"] and board.door.sent == []
    board.api._agents, board.door.down = None, True
    assert board.press("bring", "send", text="hello there")[0] == 409


def test_a_box_sends_only_so_many_and_waits_for_the_answers(board):
    for i in range(3):
        board.ok("bring", "send", text=f"wish {i}")
    assert board.press("bring", "send", text="wish 4")[0] == 409
    for i in range(3, AN_HOUR):
        board.door.answers |= {f"d{k}": {"status": "done", "answer": "ok"} for k in range(1, i + 1)}
        board.api._looked.clear()
        board.state("bring")
        board.ok("bring", "send", text=f"wish {i}")
    board.door.answers |= {f"d{k}": {"status": "done", "answer": "ok"} for k in range(1, 20)}
    board.api._looked.clear()
    board.state("bring")
    assert board.press("bring", "send", text="one more")[0] == 429 and len(board.door.sent) == AN_HOUR
    board.time(10, 13, 1)
    board.ok("bring", "send", text="one more")


def test_a_secret_is_not_sent_and_an_answer_that_never_came_is_given_up(board):
    assert board.press("bring", "send", text="ntn_abcdefghijklmnopqrstuvwxyz0123456789ABCD")[0] == 400
    board.ok("bring", "send", text="a wish")
    board.time(10, 14)
    board.door.down, board.api._agents = True, None
    board.api._looked.clear()
    [line] = board.state("bring")["talk"]
    assert line["status"] == "failed" and board.door.sent[0][0] == "Nara"


# ---------------------------------------------------------------- the expense book

def lines(*rows):
    return "# Defter\n\n" + "".join(f"- {r}\n" for r in rows)


def write(board, *rows):
    old = board.store.read(BOOK).sha if board.store.exists(BOOK) else None
    board.store.write(BOOK, lines(*rows), **({"expected_sha": old} if old else {}))


@pytest.fixture
def book(board):
    board.config["budget"] = {"ledger": BOOK}
    board.save()
    write(board, "09.03 10:00 · 50 TL · market · ekmek")
    board.api.book_in()   # what is there when it begins is known already
    return board


def test_the_lines_of_a_note_are_read():
    today = dt.date(2030, 1, 5)
    got = read(lines("04.01 18:05 · 1.295,50 TL · market · süt ve ekmek (söylendi)", "30.12 · 40 TL · yol · dolmuş", "99.01 · 5 TL · x · y",
                     "no line", "04.01 18:05 · 10 TL · market · süt ve ekmek (söylendi)"), today)
    assert [(x["date"], x["amount"], x["category"], x["title"]) for x in got] == [
        ("2030-01-04", 1295.5, "market", "Süt ve ekmek"), ("2029-12-30", 40, "yol", "Dolmuş"), ("2030-01-04", 10, "market", "Süt ve ekmek")]
    assert len({x["key"] for x in got}) == 3


def test_a_new_line_becomes_one_expense_after_a_while(book):
    assert money(book) == []
    write(book, "10.03 12:00 · 120 TL · market · peynir", "09.03 10:00 · 50 TL · market · ekmek")
    book.api.book_in()
    assert money(book) == []   # whoever wrote it may write the record too
    book.time(10, 12, 4)
    book.api.book_in(), book.api.book_in()
    assert money(book) == [("Peynir", 120, "2030-03-10", "Market")]


def test_a_line_that_was_also_recorded_is_not_counted_twice(book):
    write(book, "10.03 12:00 · 120 TL · market · peynir", "10.03 12:01 · 120 TL · market · zeytin")
    book.api.book_in()
    Items(book.store).add("money", "Cheese", {"flow": "expense", "amount": 120, "date": "2030-03-10", "category": "Market"})
    book.time(10, 12, 4)
    book.api.book_in()
    assert sorted(m[0] for m in money(book)) == ["Cheese", "Zeytin"]


def test_a_corrected_line_corrects_its_expense_and_a_dropped_one_stays_away(book):
    write(book, "10.03 12:00 · 120 TL · market · peynir")
    book.api.book_in()
    book.time(10, 12, 4)
    book.api.book_in()
    write(book, "10.03 12:00 · 90 TL · market · peynir (düzeltildi)")
    book.api.book_in()
    assert money(book) == [("Peynir", 90, "2030-03-10", "Market")]
    with Items(book.store).change("money", "test") as found:
        found[0]["removed"] = "2030-03-10"
    write(book, "10.03 12:00 · 80 TL · market · peynir (düzeltildi)")
    book.api.book_in()
    assert money(book) == []


def test_without_a_named_book_nothing_happens(board):
    write(board, "10.03 12:00 · 120 TL · market · peynir")
    board.api.book_in()
    board.time(10, 12, 9)
    board.api.book_in()
    assert money(board) == [] and not (board.files.root / "panels.ledger.json").exists()
