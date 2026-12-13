import hashlib
import threading
import pytest
from council.board.rules import shown
from council.board.store import Board

S = "0a1b2c3d"


def digest(helper_id):
    return hashlib.sha256(helper_id.encode("utf-8")).hexdigest()[:16]


@pytest.fixture
def clock():
    return {"t": 1000.0}


@pytest.fixture
def board(tmp_path, clock):
    b = Board(tmp_path / "data", clock=lambda: clock["t"])
    yield b
    b.close()


def test_a_signal_without_a_paper_is_remembered_but_shows_nowhere(board):
    board.signal(S + "-long-tail", host="claude-code", family="claude", kind="read")
    assert board.live(S)["kind"] == "read" and board.open_papers() == []
    assert board.start(S, "halka", "konu")["family"] == "claude"  # the paper inherits what the session said


def test_a_signal_moves_the_paper(board, clock):
    board.start(S, "halka", "konu", kind="think")
    before = board.rev()
    clock["t"] = 1050.0
    board.signal(S, kind="write")
    p = board.open_paper(S)
    assert (p["kind"], p["touched"]) == ("write", 1050.0) and board.rev() == before + 1


def test_a_heartbeat_moves_the_clock_and_not_the_counter(board, clock):
    board.start(S, "halka", "konu", kind="write")
    before = board.rev()
    clock["t"] = 1020.0
    board.signal(S, kind="write")
    assert board.open_paper(S)["touched"] == 1020.0 and board.rev() == before


def test_waiting_ends_with_any_signal_but_stopped(board):
    board.start(S, "halka", "konu")
    board.ask(S, "Logoyu hangi dosyadan alayım?")
    board.signal(S, kind="stopped")
    assert board.open_paper(S)["state"] == "waiting"
    board.signal(S, kind="think")
    p = board.open_paper(S)
    assert (p["state"], p["question"]) == ("working", "")


def test_helpers_come_and_go(board, clock):
    board.start(S, "halka", "konu", family="claude")
    board.signal(S, kind="delegate", helper={"id": "h1", "family": "gemini", "state": "start"})
    board.signal(S, kind="delegate", helper={"id": "h1", "family": "gemini", "state": "start"})  # told twice
    clock["t"] = 1300.0
    board.signal(S, helper={"id": "h1", "state": "end"})
    assert board.open_paper(S)["helpers"] == [{"id": digest("h1"), "family": "gemini", "started": 1000.0, "ended": 1300.0}]
    board.finish(S, title="t", sentence="s")
    assert board.workers("halka") == {"claude": {"papers": 1, "helps": 0}, "gemini": {"papers": 0, "helps": 1}}


@pytest.mark.parametrize("kw", [{"kind": "dance"}, {"family": "robot"}, {"helper": "not a dict"}, {"helper": {"state": "start"}},
                                {"kind": None, "host": 7}])
def test_a_malformed_signal_never_raises(board, kw):
    board.start(S, "halka", "konu", kind="write", family="claude")
    board.signal(S, **kw)
    board.signal("", kind="read")
    p = board.open_paper(S)
    assert (p["kind"], p["family"], p["helpers"]) == ("write", "claude", [])


def test_signals_and_a_finish_at_the_same_time_lose_nothing(tmp_path):
    board = Board(tmp_path / "data")
    board.start(S, "halka", "konu", family="claude")
    before = board.rev()
    errors, going, names = [], threading.Event(), [f"Halka {i}" for i in range(20)]

    def signals():
        try:
            for i in range(100):
                board.signal(S, kind="write" if i % 2 else "read")
                going.set()
        except Exception as e:
            errors.append(e)

    def sheets():  # put_project lets every database error through, unlike signal
        try:
            for name in names:
                board.put_project("halka", name=name)
        except Exception as e:
            errors.append(e)

    threads = [threading.Thread(target=signals) for _ in range(4)]
    for t in threads:
        t.start()
    assert going.wait(5)
    board.ask(S, "Logoyu hangi dosyadan alayım?")
    writer = threading.Thread(target=sheets)
    writer.start()
    done = board.finish(S, title="İmza kondu", sentence="s")
    for t in [*threads, writer]:
        t.join()
    stored = board._db.execute("SELECT state, title FROM papers WHERE id = ?", (done["id"],)).fetchone()
    assert errors == [] and stored == ("done", "İmza kondu") and board.open_paper(S) is None
    assert board.project("halka")["name"] == names[-1] and board.rev() > before
    board.close()


def stored_rows(data):
    import sqlite3
    db = sqlite3.connect(data / "board.sqlite3")
    try:
        return repr(db.execute("SELECT * FROM live").fetchall() + db.execute("SELECT * FROM papers").fetchall())
    finally:
        db.close()


FREE = ("src/secret_payroll.py", "rm -rf customer-db")


@pytest.mark.parametrize("free", FREE)
def test_a_signal_stores_no_free_text(tmp_path, free):
    board = Board(tmp_path / "data")
    board.start(S, "halka", "konu", family="claude")
    board.signal(S, host=free, family=free, kind=free, helper={"id": free, "family": free, "state": "start"})
    board.signal(S, helper={"id": "h1", "family": "gemini", "state": free})
    board.signal(free, host="claude-code", kind="read")
    board.close()
    rows = stored_rows(tmp_path / "data")
    assert free not in rows and free[:8] not in rows


def test_a_helper_is_known_by_a_digest_of_its_id(board, clock):
    board.start(S, "halka", "konu")
    board.signal(S, helper={"id": "rm -rf customer-db", "family": "gemini", "state": "start"})
    clock["t"] = 1300.0
    board.signal(S, helper={"id": "rm -rf customer-db", "state": "end"})
    (one,) = board.open_paper(S)["helpers"]
    assert one["ended"] == 1300.0 and len(one["id"]) == 16 and one["id"] != "rm -rf customer-db"


@pytest.mark.parametrize("helper_id", ["", 7, None, "x" * 201])
def test_a_helper_without_a_usable_id_is_ignored(board, helper_id):
    board.start(S, "halka", "konu")
    board.signal(S, helper={"id": helper_id, "family": "gemini", "state": "start"})
    assert board.open_paper(S)["helpers"] == []


def test_a_paper_without_a_family_takes_the_first_one_a_signal_carries(board):
    board.start(S, "halka", "konu")
    before = board.rev()
    board.signal(S, host="claude-code", family="claude")
    board.signal(S, host="antigravity", family="gemini")
    p = board.open_paper(S)
    assert (p["family"], p["host"]) == ("claude", "claude-code") and board.rev() == before + 1


def test_a_signal_after_a_quiet_spell_raises_the_counter(board, clock):
    board.start(S, "halka", "konu", kind="write")
    before = board.rev()
    clock["t"] = 1500.0  # quiet for longer than QUIET_AFTER: the paper showed as stopped
    board.signal(S, kind="write")
    assert board.rev() == before + 1


def test_a_signal_on_a_closed_board_never_raises(tmp_path):
    board = Board(tmp_path / "data")
    board.close()
    board.signal(S, kind="read")


def test_a_helper_started_before_the_paper_is_put_on_it(board, clock):
    # The agent hands work to a helper first and opens its paper a moment later.
    board.signal(S, host="claude-code", family="claude", kind="delegate",
                 helper={"id": "h1", "family": "claude", "state": "start"})
    board.signal(S, kind="delegate", helper={"id": "h2", "family": "gemini", "state": "start"})
    clock["t"] = 1005.0
    board.signal(S, helper={"id": "h2", "state": "end"})  # one ended before the paper: it is not carried
    clock["t"] = 1010.0
    p = board.start(S, "halka", "konu")
    assert p["helpers"] == [{"id": digest("h1"), "family": "claude", "started": 1000.0, "ended": None}]
    assert board.open_paper(S)["helpers"] == p["helpers"]
    clock["t"] = 1300.0
    board.signal(S, helper={"id": "h1", "state": "end"})
    assert board.open_paper(S)["helpers"][0]["ended"] == 1300.0
    board.finish(S, title="t", sentence="s")
    assert board.workers("halka")["claude"] == {"papers": 1, "helps": 1}


def test_a_helper_is_carried_to_one_paper_only(board):
    board.signal(S, helper={"id": "h1", "family": "claude", "state": "start"})
    board.start(S, "halka", "konu")
    board.start(S, "halka", "yeni konu")  # the first paper is dropped; the helper was told once, to it
    assert board.open_paper(S)["helpers"] == []
    board.signal("ffffffff", helper={"id": "h1", "family": "claude", "state": "start"})
    assert board.start("eeeeeeee", "halka", "başka oturum")["helpers"] == []  # never another session's


def test_a_stop_while_a_helper_runs_keeps_the_job_working(board, clock):
    board.start(S, "halka", "konu", family="claude")
    board.signal(S, kind="delegate", helper={"id": "h1", "family": "claude", "state": "start"})
    clock["t"] = 1020.0
    board.signal(S, kind="stopped")  # the agent's turn ends; the helper goes on
    before = board.rev()
    clock["t"] = 1100.0
    board.signal(S)  # the helper's heartbeat
    p = board.open_paper(S)
    assert (p["kind"], p["touched"], shown(p, 1100.0)) == ("stopped", 1100.0, "working")
    assert board.rev() == before  # only the clock moved
    clock["t"] = 1200.0
    board.signal(S, helper={"id": "h1", "state": "end"})
    p = board.open_paper(S)
    assert shown(p, 1200.0) == "stopped" and board.rev() == before + 1
